from flask import Flask, render_template, request, redirect, url_for, session, make_response, jsonify, send_file, send_from_directory
import sqlite3
import os
import datetime
import base64
import io
import csv
from flask import Flask, render_template, request, redirect, url_for, session, make_response, jsonify, send_file, flash, get_flashed_messages
from functools import wraps
from werkzeug.security import check_password_hash, generate_password_hash
import csv
from fpdf import FPDF
# import openpyxl # For reports later

app = Flask(__name__)
app.secret_key = 'super_secret_key_change_this_later'

# Firebase environment detection
IS_FIREBASE = os.environ.get('FUNCTION_NAME') or os.environ.get('K_SERVICE')
basedir = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(basedir, 'hrms.db') if not IS_FIREBASE else '/tmp/hrms.db'
UPLOADS_FOLDER = os.path.join(basedir, 'uploads') if not IS_FIREBASE else '/tmp/uploads'

def init_db():
    if not os.path.exists(DATABASE):
        conn = sqlite3.connect(DATABASE, timeout=20)
        conn.execute("PRAGMA journal_mode=WAL;")
        with open('schema.sql') as f:
            conn.executescript(f.read())
        
        # Seed Admin if not exists
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            from werkzeug.security import generate_password_hash
            cur.execute("INSERT INTO users (username, password, role, name, status) VALUES (?, ?, ?, ?, ?)",
                        ('admin', generate_password_hash('admin123'), 'Admin', 'Super Admin', 'Active'))
            user_id = cur.lastrowid
            cur.execute("INSERT INTO leave_balances (user_id) VALUES (?)", (user_id,))
        
        conn.commit()
        conn.close()
        print("Database initialized and admin seeded.")

try:
    if IS_FIREBASE:
        # On Firebase, we might need to copy the seed DB from the source to /tmp
        # if it doesn't exist, or just initialize it.
        # For now, we initialize it if it doesn't exist in /tmp
        if not os.path.exists(DATABASE):
            init_db()
    else:
        init_db()
except Exception as e:
    print(f"Warning: could not initialize database: {e}")

def get_db():
    if os.environ.get('CLOUDFLARE_WORKER'):
        # Cloudflare D1 access via the 'DB' binding
        from js import process
        return process.env.DB
    
    conn = sqlite3.connect(DATABASE, timeout=20)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.row_factory = sqlite3.Row
    return conn

def login_required(role=None):
    def wrapper(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if role and session.get('role') != role:
                return "Access Denied", 403
            return f(*args, **kwargs)
        return decorated_function
    return wrapper

@app.route('/')
def index():
    if 'user_id' in session:
        if session['role'] == 'Admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('user_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        with get_db() as conn:
            user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['name']
            
            if user['role'] == 'Admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            return render_template('login.html', error="Invalid credentials")
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- Admin Routes ---
@app.route('/admin')
@login_required(role='Admin')
def admin_dashboard():
    with get_db() as conn:
        # Metrics
        total_users = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'User'").fetchone()[0]
        today = datetime.date.today().strftime('%Y-%m-%d')
        present_today = conn.execute("SELECT COUNT(*) FROM attendance WHERE date = ? AND status='Present'", (today,)).fetchone()[0]
        leaves_today = conn.execute("SELECT COUNT(*) FROM leaves WHERE ? BETWEEN start_date AND end_date AND status='Approved'", (today,)).fetchone()[0]
        pending_leaves = conn.execute("SELECT COUNT(*) FROM leaves WHERE status = 'Pending'").fetchone()[0]
    
    return render_template('admin/dashboard.html', 
                           total_users=total_users, 
                           present_today=present_today, 
                           leaves_today=leaves_today,
                           pending_leaves=pending_leaves)

@app.route('/admin/users', methods=['GET', 'POST'])
@login_required(role='Admin')
def manage_users():
    with get_db() as conn:
        if request.method == 'POST':
            # Add User Logic
            try:
                hashed_pw = generate_password_hash(request.form['password'])
                conn.execute('INSERT INTO users (username, password, role, name, designation, email, contact, building, joining_date, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                             (request.form['username'], hashed_pw, request.form['role'], request.form['name'], request.form['designation'], request.form['email'], request.form['contact'], request.form['building'], request.form['joining_date'], 'Active'))
                new_user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
                conn.execute('INSERT INTO leave_balances (user_id) VALUES (?)', (new_user_id,))
                conn.commit()
            except sqlite3.IntegrityError:
                return "Username already exists", 400
            return redirect(url_for('manage_users'))
            
        users = conn.execute('SELECT * FROM users').fetchall()
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/<int:user_id>/reset_password', methods=['POST'])
@login_required(role='Admin')
def reset_password(user_id):
    print(f"DEBUG: Resetting password for user_id: {user_id}")
    with get_db() as conn:
        # Default password: welcome123
        hashed_pw = generate_password_hash('welcome123')
        print(f"DEBUG: New hash: {hashed_pw}")
        conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed_pw, user_id))
        conn.commit()
    flash('Password successfully reset to "welcome123"', 'success')
    return redirect(url_for('manage_users'))

@app.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required(role='Admin')
def edit_user(user_id):
    with get_db() as conn:
        if request.method == 'POST':
            conn.execute('UPDATE users SET username=?, name=?, designation=?, role=?, email=?, contact=?, building=?, joining_date=?, status=? WHERE id=?',
                         (request.form['username'], request.form['name'], request.form['designation'], request.form['role'], request.form['email'], request.form['contact'], request.form['building'], request.form['joining_date'], request.form['status'], user_id))
            conn.commit()
            flash('User updated successfully', 'success')
            return redirect(url_for('manage_users'))
            
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    return render_template('admin/edit_user.html', user=user)

@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required(role='Admin')
def delete_user(user_id):
    try:
        with get_db() as conn:
            conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
            conn.commit()
            flash('User deleted successfully', 'success')
    except Exception as e:
        flash(f'Error deleting user: {str(e)}', 'error')
    return redirect(url_for('manage_users'))

@app.route('/admin/leaves')
@login_required(role='Admin')
def manage_leaves():
    with get_db() as conn:
        # Filter by user if selected
        selected_user_id = request.args.get('user_id')
        
        # Pending Leaves (Actionable)
        pending_leaves = conn.execute('''
            SELECT leaves.*, users.name as user_name 
            FROM leaves 
            JOIN users ON leaves.user_id = users.id 
            WHERE leaves.status = "Pending"
        ''').fetchall()
        
        # Leave History (All other statuses)
        history_query = '''
            SELECT leaves.*, users.name as user_name 
            FROM leaves 
            JOIN users ON leaves.user_id = users.id 
            WHERE leaves.status != "Pending"
        '''
        params = []
        
        if selected_user_id:
            history_query += ' AND leaves.user_id = ?'
            params.append(selected_user_id)
            
        history_query += ' ORDER BY start_date DESC'
        
        history_leaves = conn.execute(history_query, params).fetchall()
        
        # Users for Dropdown
        users = conn.execute("SELECT id, name FROM users WHERE role = 'User' ORDER BY name").fetchall()
    
    return render_template('admin/leaves.html', 
                           pending_leaves=pending_leaves,
                           history_leaves=history_leaves,
                           users=users,
                           selected_user_id=int(selected_user_id) if selected_user_id else None)

@app.route('/admin/leaves/<int:leave_id>/action', methods=['POST'])
@login_required(role='Admin')
def approve_leave(leave_id):
    action = request.form['action'] # approve or reject
    status = 'Approved' if action == 'approve' else 'Rejected'
    
    with get_db() as conn:
        if status == 'Approved':
            # Deduct Balance
            leave = conn.execute('SELECT * FROM leaves WHERE id = ?', (leave_id,)).fetchone()
            l_type = leave['type']
            days = leave['days_count']
            user_id = leave['user_id']
            
            col_map = {'CL': 'cl', 'PL': 'pl', 'SL': 'sl', 'Paid': 'paid', 'Comp Off': 'comp_off'}
            col_name = col_map.get(l_type)
            
            if col_name:
                conn.execute(f'UPDATE leave_balances SET {col_name} = {col_name} - ? WHERE user_id = ?', (days, user_id))

        conn.execute('UPDATE leaves SET status = ? WHERE id = ?', (status, leave_id))
        conn.commit()
    
    # Needs to send email here (mocking it for now)
    
    return redirect(url_for('manage_leaves'))

@app.route('/admin/holidays', methods=['GET', 'POST'])
@login_required(role='Admin')
def manage_holidays():
    with get_db() as conn:
        if request.method == 'POST':
            conn.execute('INSERT INTO holidays (date, name) VALUES (?, ?)',
                         (request.form['date'], request.form['name']))
            conn.commit()
            return redirect(url_for('manage_holidays'))
            
        holidays = conn.execute('SELECT * FROM holidays ORDER BY date').fetchall()
    return render_template('admin/holidays.html', holidays=holidays)



@app.route('/admin/leaves/save', methods=['POST'])
@login_required(role='Admin')
def save_leave():
    leave_id = request.form.get('id')
    user_id = request.form.get('user_id')
    l_type = request.form.get('type')
    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')
    d_type = request.form.get('duration_type', 'Full')
    reason = request.form.get('reason')
    status = request.form.get('status', 'Approved')
    
    # Calculate days
    d1 = datetime.datetime.strptime(start_date, "%Y-%m-%d")
    d2 = datetime.datetime.strptime(end_date, "%Y-%m-%d")
    days = (d2 - d1).days + 1
    if d_type == 'Half': days = 0.5 * days
    
    with get_db() as conn:
        if leave_id:
            # If editing, we might need to adjust balances if status changed or days changed
            # For simplicity in this manual override, we assume the admin knows what they're doing.
            # But let's at least update the record.
            conn.execute('''
                UPDATE leaves 
                SET user_id=?, type=?, start_date=?, end_date=?, duration_type=?, days_count=?, reason=?, status=? 
                WHERE id=?
            ''', (user_id, l_type, start_date, end_date, d_type, days, reason, status, leave_id))
            flash('Leave record updated', 'success')
        else:
            conn.execute('''
                INSERT INTO leaves (user_id, type, start_date, end_date, duration_type, days_count, reason, status) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, l_type, start_date, end_date, d_type, days, reason, status))
            
            # If manually added as Approved, deduct balance
            if status == 'Approved':
                col_map = {'CL': 'cl', 'PL': 'pl', 'SL': 'sl', 'Paid': 'paid', 'Comp Off': 'comp_off'}
                col_name = col_map.get(l_type)
                if col_name:
                    conn.execute(f'UPDATE leave_balances SET {col_name} = {col_name} - ? WHERE user_id = ?', (days, user_id))
            
            flash('Leave record added', 'success')
        conn.commit()
    return redirect(url_for('manage_leaves'))

@app.route('/admin/leaves/delete/<int:leave_id>', methods=['POST'])
@login_required(role='Admin')
def delete_leave(leave_id):
    with get_db() as conn:
        # If was approved, should we give back the balance? 
        # Usually yes if deleting, but admin might want to preserve it.
        # User said "modify", so delete is a strong action.
        leave = conn.execute('SELECT * FROM leaves WHERE id = ?', (leave_id,)).fetchone()
        if leave and leave['status'] == 'Approved':
            l_type = leave['type']
            days = leave['days_count']
            user_id = leave['user_id']
            col_map = {'CL': 'cl', 'PL': 'pl', 'SL': 'sl', 'Paid': 'paid', 'Comp Off': 'comp_off'}
            col_name = col_map.get(l_type)
            if col_name:
                conn.execute(f'UPDATE leave_balances SET {col_name} = {col_name} + ? WHERE user_id = ?', (days, user_id))
        
        conn.execute('DELETE FROM leaves WHERE id = ?', (leave_id,))
        conn.commit()
        flash('Leave record deleted', 'info')
    return redirect(url_for('manage_leaves'))

@app.route('/admin/reports', methods=['GET', 'POST'])
@login_required(role='Admin')
def admin_reports():
    
    with get_db() as conn:
        users = conn.execute("SELECT id, name FROM users WHERE role = 'User' ORDER BY name").fetchall()
        
        selected_user_id = request.form.get('user_id') or request.args.get('user_id')
        report_type = request.form.get('report_type') or request.args.get('report_type', 'Monthly')
        selected_date = request.form.get('date') or request.args.get('date', datetime.date.today().strftime('%Y-%m-%d'))
        selected_month = request.form.get('month') or request.args.get('month', datetime.date.today().strftime('%Y-%m'))
        selected_week = request.form.get('week') or request.args.get('week') # YYYY-Wnn
        
        report_data = []
        query = '''
            SELECT attendance.*, users.name 
            FROM attendance 
            JOIN users ON attendance.user_id = users.id 
            WHERE attendance.date NOT IN (SELECT date FROM holidays)
        '''
        params = []
        
        if selected_user_id:
            query += ' AND attendance.user_id = ?'
            params.append(selected_user_id)
            
        if report_type == 'Daily':
            query += ' AND attendance.date = ?'
            params.append(selected_date)
        elif report_type == 'Weekly' and selected_week:
            # selected_week format is usually '2026-W07'
            year, week = selected_week.split('-W')
            # SQLite doesn't have a direct 'week' function that matches ISO week easily in all versions, 
            # but we can filter by date range
            d = f"{year}-W{week}"
            r = datetime.datetime.strptime(d + '-1', "%G-W%V-%u")
            start_date = r.strftime('%Y-%m-%d')
            end_date = (r + datetime.timedelta(days=6)).strftime('%Y-%m-%d')
            query += ' AND attendance.date BETWEEN ? AND ?'
            params.extend([start_date, end_date])
        elif report_type == 'Monthly':
            query += " AND strftime('%Y-%m', attendance.date) = ?"
            params.append(selected_month)
            
        query += ' ORDER BY attendance.date, users.name'
        report_data = conn.execute(query, params).fetchall()
        
        if request.method == 'POST' and request.form.get('export'):
            export_format = request.form.get('export')
            
            if export_format == 'excel':
                si = io.StringIO()
                cw = csv.writer(si)
                cw.writerow(['Date', 'Name', 'Punch In', 'Punch Out', 'Duration', 'Status'])
                for row in report_data:
                    cw.writerow([row['date'], row['name'], row['punch_in_time'], row['punch_out_time'], row['duration'], row['status']])
                
                output = make_response(si.getvalue())
                output.headers["Content-Disposition"] = f"attachment; filename=report_{report_type}_{datetime.datetime.now().strftime('%Y%m%d')}.csv"
                output.headers["Content-type"] = "text/csv"
                return output
                
            elif export_format == 'pdf':
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("helvetica", 'B', 16)
                pdf.cell(190, 10, txt="Attendance Report", ln=True, align='C')
                pdf.set_font("helvetica", size=12)
                pdf.cell(190, 10, txt=f"Type: {report_type} | Filter: {'Specific User' if selected_user_id else 'All Users'}", ln=True, align='C')
                pdf.ln(10)
                
                # Table Header
                pdf.set_font("helvetica", 'B', 10)
                pdf.cell(30, 10, "Date", 1)
                pdf.cell(40, 10, "Name", 1)
                pdf.cell(30, 10, "In", 1)
                pdf.cell(30, 10, "Out", 1)
                pdf.cell(30, 10, "Duration", 1)
                pdf.cell(30, 10, "Status", 1)
                pdf.ln()
                
                pdf.set_font("helvetica", size=10)
                for row in report_data:
                    pdf.cell(30, 10, str(row['date']), 1)
                    pdf.cell(40, 10, str(row['name']), 1)
                    pdf.cell(30, 10, str(row['punch_in_time']), 1)
                    pdf.cell(30, 10, str(row['punch_out_time']), 1)
                    pdf.cell(30, 10, str(row['duration']), 1)
                    pdf.cell(30, 10, str(row['status']), 1)
                    pdf.ln()
                    
                response = make_response(bytes(pdf.output()))
                response.headers["Content-Type"] = "application/pdf"
                response.headers["Content-Disposition"] = f"attachment; filename=report_{report_type}_{datetime.datetime.now().strftime('%Y%m%d')}.pdf"
                return response

    return render_template('admin/reports.html', 
                           report_data=report_data, 
                           users=users,
                           selected_user_id=int(selected_user_id) if selected_user_id else None,
                           report_type=report_type,
                           selected_date=selected_date,
                           selected_month=selected_month,
                           selected_week=selected_week)

@app.route('/admin/expenses', methods=['GET', 'POST'])
@login_required(role='Admin')
def manage_expenses():
    with get_db() as conn:
        if request.method == 'POST':
            expense_id = request.form.get('id')
            action = request.form.get('action')
            admin_comment = request.form.get('admin_comment')
            status = 'Approved' if action == 'approve' else 'Rejected'
            
            conn.execute('UPDATE expenses SET status = ?, admin_comment = ? WHERE id = ?',
                         (status, admin_comment, expense_id))
            conn.commit()
            flash(f'Expense {status.lower()} successfully', 'success')
            return redirect(url_for('manage_expenses'))

        expenses = conn.execute('''
            SELECT expenses.*, users.name as user_name 
            FROM expenses 
            JOIN users ON expenses.user_id = users.id 
            ORDER BY created_at DESC
        ''').fetchall()
    return render_template('admin/expenses.html', expenses=expenses)

@app.route('/admin/attendance')
@login_required(role='Admin')
def admin_attendance():
    with get_db() as conn:
        selected_user_id = request.args.get('user_id')
        
        query = '''
            SELECT attendance.*, users.name 
            FROM attendance 
            JOIN users ON attendance.user_id = users.id 
            WHERE 1=1
        '''
        params = []
        
        if selected_user_id:
            query += ' AND attendance.user_id = ?'
            params.append(selected_user_id)
        else:
            # Default to last 7 days if no user filter
            seven_days_ago = (datetime.date.today() - datetime.timedelta(days=7)).strftime('%Y-%m-%d')
            query += ' AND attendance.date >= ?'
            params.append(seven_days_ago)
            
        query += ' ORDER BY attendance.date DESC, users.name'
        
        attendance_records = conn.execute(query, params).fetchall()
        
        # Users for Dropdown
        users = conn.execute("SELECT id, name FROM users WHERE role = 'User' ORDER BY name").fetchall()
    
    return render_template('admin/attendance.html', 
                           attendance_records=attendance_records,
                           users=users,
                           selected_user_id=int(selected_user_id) if selected_user_id else None)

@app.route('/admin/attendance/save', methods=['POST'])
@login_required(role='Admin')
def save_attendance():
    record_id = request.form.get('id')
    user_id = request.form.get('user_id')
    date = request.form.get('date')
    punch_in = request.form.get('punch_in')
    punch_out = request.form.get('punch_out')
    status = request.form.get('status', 'Present')
    
    # Calculate duration
    duration = 0
    if punch_in and punch_out:
        try:
            format = '%H:%M:%S' if ':' in punch_in and punch_in.count(':') == 2 else '%H:%M'
            in_t = datetime.datetime.strptime(punch_in, format)
            out_t = datetime.datetime.strptime(punch_out, format)
            if out_t > in_t:
                duration = (out_t - in_t).total_seconds() / 3600
        except:
             pass
    
    with get_db() as conn:
        if record_id:
            conn.execute('''
                UPDATE attendance 
                SET user_id = ?, date = ?, punch_in_time = ?, punch_out_time = ?, duration = ?, status = ? 
                WHERE id = ?
            ''', (user_id, date, punch_in, punch_out, duration, status, record_id))
            flash('Attendance record updated', 'success')
        else:
            try:
                conn.execute('''
                    INSERT INTO attendance (user_id, date, punch_in_time, punch_out_time, duration, status) 
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (user_id, date, punch_in, punch_out, duration, status))
                flash('Attendance record added', 'success')
            except sqlite3.IntegrityError:
                flash('Record already exists for this user and date', 'error')
        conn.commit()
    return redirect(url_for('admin_attendance'))

@app.route('/admin/attendance/delete/<int:record_id>', methods=['POST'])
@login_required(role='Admin')
def delete_attendance(record_id):
    with get_db() as conn:
        conn.execute('DELETE FROM attendance WHERE id = ?', (record_id,))
        conn.commit()
        flash('Attendance record deleted', 'info')
    return redirect(url_for('admin_attendance'))

# --- User Routes ---
@app.route('/user')
@login_required(role='User')
def user_dashboard():
    with get_db() as conn:
        # Fetch Balances for Dashboard
        balances = conn.execute('SELECT * FROM leave_balances WHERE user_id = ?', (session['user_id'],)).fetchone()
        
        # Fetch Recent Attendance (Last 7 Days)
        recent_attendance = conn.execute('SELECT * FROM attendance WHERE user_id = ? ORDER BY date DESC LIMIT 7', (session['user_id'],)).fetchall()
    
    return render_template('user/dashboard.html', 
                           balances=balances,
                           recent_attendance=recent_attendance)

@app.route('/user/attendance')
@login_required(role='User')
def my_attendance():
    with get_db() as conn:
        today = datetime.date.today().strftime('%Y-%m-%d')
        attendance = conn.execute('SELECT * FROM attendance WHERE user_id = ? AND date = ?', (session['user_id'], today)).fetchone()
        
        punch_in_time = attendance['punch_in_time'] if attendance else None
        punch_out_time = attendance['punch_out_time'] if attendance else None
        duration = attendance['duration'] if attendance else None
        today_status = attendance['status'] if attendance else None
    
    return render_template('user/attendance.html', 
                           punch_in_time=punch_in_time, 
                           punch_out_time=punch_out_time, 
                           duration=duration,
                           today_status=today_status)

@app.route('/user/leaves', methods=['GET', 'POST'])
@login_required(role='User')
def user_leaves():
    with get_db() as conn:
        user_id = session['user_id']
        
        if request.method == 'POST':
            try:
                leave_type = request.form['type']
                start_date = request.form['start_date']
                end_date = request.form['end_date']
                duration_type = request.form.get('duration_type') # Full / Half
                reason = request.form['reason']
                
                # Calculate Days
                d1 = datetime.datetime.strptime(start_date, "%Y-%m-%d")
                d2 = datetime.datetime.strptime(end_date, "%Y-%m-%d")
                days_count = (d2 - d1).days + 1
                
                if days_count <= 0:
                    flash('End date must be after start date', 'error')
                    return redirect(url_for('user_leaves'))
                
                if duration_type == 'Half':
                    days_count = 0.5 * days_count # Should usually be 0.5 for single day half leave

                # Check Balance
                balance_row = conn.execute('SELECT * FROM leave_balances WHERE user_id = ?', (user_id,)).fetchone()
                current_balance = 0
                if leave_type == 'CL': current_balance = balance_row['cl']
                elif leave_type == 'PL': current_balance = balance_row['pl']
                elif leave_type == 'SL': current_balance = balance_row['sl']
                elif leave_type == 'Paid': current_balance = balance_row['paid']
                elif leave_type == 'Comp Off': current_balance = balance_row['comp_off']
                
                if days_count > current_balance:
                    flash(f'Insufficient Balance! You have {current_balance} {leave_type} remaining.', 'error')
                else:
                    conn.execute('INSERT INTO leaves (user_id, type, start_date, end_date, duration_type, days_count, reason) VALUES (?, ?, ?, ?, ?, ?, ?)',
                                 (user_id, leave_type, start_date, end_date, duration_type, days_count, reason))
                    conn.commit()
                    flash('Leave Applied Successfully', 'success')
                    
            except Exception as e:
                conn.rollback()
                flash(f'Error applying leave: {str(e)}', 'error')
                print(f"Error in user_leaves: {e}") # Log to console
                
            return redirect(url_for('user_leaves'))
            
        leaves = conn.execute('SELECT * FROM leaves WHERE user_id = ? ORDER BY start_date DESC', (user_id,)).fetchall()
        balances = conn.execute('SELECT * FROM leave_balances WHERE user_id = ?', (user_id,)).fetchone()
        # Init balances if not exist (migration fallback)
        if not balances:
             conn.execute('INSERT INTO leave_balances (user_id) VALUES (?)', (user_id,))
             conn.commit()
             balances = conn.execute('SELECT * FROM leave_balances WHERE user_id = ?', (user_id,)).fetchone()

    return render_template('user/leaves.html', leaves=leaves, balances=balances)

@app.route('/user/expenses', methods=['GET', 'POST'])
@login_required(role='User')
def user_expenses():
    with get_db() as conn:
        user_id = session['user_id']
        if request.method == 'POST':
            date = request.form['date']
            category = request.form['category']
            amount = request.form['amount']
            description = request.form['description']
            
            # Handle receipt image upload
            receipt_image = None
            if 'receipt' in request.files:
                file = request.files['receipt']
                if file and file.filename:
                    if not os.path.exists(UPLOADS_FOLDER):
                        os.makedirs(UPLOADS_FOLDER)
                    filename = f"expense_{user_id}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.png"
                    filepath = os.path.join(UPLOADS_FOLDER, filename)
                    file.save(filepath)
                    receipt_image = filename

            conn.execute('INSERT INTO expenses (user_id, date, category, amount, description, receipt_image) VALUES (?, ?, ?, ?, ?, ?)',
                         (user_id, date, category, amount, description, receipt_image))
            conn.commit()
            flash('Expense claim submitted successfully', 'success')
            return redirect(url_for('user_expenses'))

        expenses = conn.execute('SELECT * FROM expenses WHERE user_id = ? ORDER BY date DESC', (user_id,)).fetchall()
    return render_template('user/expenses.html', expenses=expenses)

@app.route('/punch', methods=['POST'])
@login_required(role='User')
def punch():
    data = request.get_json()
    punch_type = data.get('type')
    image_data = data.get('image') # Base64 string
    
    if not image_data:
        return jsonify({'success': False, 'error': 'No image captured'})
    
    # Save Image
    user_id = session['user_id']
    today = datetime.date.today().strftime('%Y-%m-%d')
    timestamp = datetime.datetime.now().strftime('%H:%M:%S')
    
    # Create uploads dir if not exists
    if not os.path.exists(UPLOADS_FOLDER):
        os.makedirs(UPLOADS_FOLDER)
        
    filename = os.path.join(UPLOADS_FOLDER, f"{user_id}_{today}_{punch_type}.png")
    
    try:
        # Remove header of base64 string
        img_str = image_data.split(',')[1]
        with open(filename, "wb") as fh:
            fh.write(base64.b64decode(img_str))
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})
        
    try:
        with get_db() as conn:
            if punch_type == 'in':
                # Check if already punched in
                existing = conn.execute('SELECT * FROM attendance WHERE user_id = ? AND date = ?', (user_id, today)).fetchone()
                if existing:
                    return jsonify({'success': False, 'error': 'Already punched in today'})
                    
                conn.execute('INSERT INTO attendance (user_id, date, punch_in_time, punch_in_image, status) VALUES (?, ?, ?, ?, ?)',
                             (user_id, today, timestamp, filename, 'Present'))
                             
            elif punch_type == 'out':
                # Update punch out
                existing = conn.execute('SELECT * FROM attendance WHERE user_id = ? AND date = ?', (user_id, today)).fetchone()
                if not existing:
                     return jsonify({'success': False, 'error': 'Must punch in first'})
                     
                # Calculate duration
                start_dt = datetime.datetime.strptime(f"{today} {existing['punch_in_time']}", '%Y-%m-%d %H:%M:%S')
                end_dt = datetime.datetime.now()
                duration = (end_dt - start_dt).total_seconds() / 3600 # hours
                duration_str = "{:.2f}".format(duration)

                status = 'Present'
                warning = None
                # Logic for working hours check: 8 hours 30 mins = 8.5 hours
                if duration < 8.5:
                     warning = f"You have only completed {duration_str} hours. Standard working hours are 08:30. Are you sure you want to punch out?"
                
                appreciation = None
                if duration >= 9.0:
                     appreciation = "Great work today! You've put in extra effort."
                     
                conn.execute('UPDATE attendance SET punch_out_time = ?, punch_out_image = ?, duration = ?, status = ? WHERE id = ?',
                             (timestamp, filename, duration_str, status, existing['id']))
                conn.commit()
                return jsonify({'success': True, 'warning': warning, 'appreciation': appreciation})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/uploads/<path:filename>')
@login_required()
def uploaded_file(filename):
    return send_from_directory(UPLOADS_FOLDER, filename)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
