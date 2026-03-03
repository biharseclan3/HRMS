auth.onAuthStateChanged(async (user) => {
    if (!user) return;

    const userDoc = await db.collection('users').doc(user.uid).get();
    const userData = userDoc.data();
    document.getElementById('user-name').innerText = userData.name || user.email;
    document.getElementById('user-role').innerText = userData.role;

    // Sidebar
    const nav = document.getElementById('sidebar-nav');
    let navHtml = '';
    if (userData.role === 'Admin') {
        navHtml = `
            <li><a href="dashboard.html"><i class="fas fa-chart-pie"></i> Dashboard</a></li>
            <li><a href="users.html"><i class="fas fa-users"></i> User Management</a></li>
            <li><a href="attendance.html"><i class="fas fa-calendar-check"></i> Attendance</a></li>
            <li><a href="leaves.html"><i class="fas fa-file-contract"></i> Leave Approvals</a></li>
            <li><a href="expenses.html"><i class="fas fa-receipt"></i> Expenses</a></li>
            <li><a href="#" id="logout-btn"><i class="fas fa-sign-out-alt"></i> Logout</a></li>
        `;
        document.getElementById('admin-expense-section').style.display = 'block';
        fetchAdminExpenses();
    } else {
        navHtml = `
            <li><a href="dashboard.html"><i class="fas fa-home"></i> Dashboard</a></li>
            <li><a href="punch.html"><i class="fas fa-id-card"></i> My Attendance</a></li>
            <li><a href="apply-leave.html"><i class="fas fa-envelope-open-text"></i> Apply Leave</a></li>
            <li><a href="expenses.html"><i class="fas fa-wallet"></i> My Expenses</a></li>
            <li><a href="#" id="logout-btn"><i class="fas fa-sign-out-alt"></i> Logout</a></li>
        `;
        document.getElementById('user-expense-section').style.display = 'block';
        document.getElementById('expense-date').value = new Date().toISOString().split('T')[0];
        fetchUserExpenses(user.uid);
    }
    nav.innerHTML = navHtml;

    document.getElementById('logout-btn').addEventListener('click', (e) => {
        e.preventDefault();
        auth.signOut();
    });

    // Form Handling
    if (document.getElementById('expense-form')) {
        document.getElementById('expense-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const claim = {
                user_id: user.uid,
                user_name: userData.name,
                date: document.getElementById('expense-date').value,
                category: document.getElementById('expense-category').value,
                amount: parseFloat(document.getElementById('expense-amount').value),
                description: document.getElementById('expense-description').value,
                status: 'Pending',
                created_at: firebase.firestore.FieldValue.serverTimestamp()
            };

            await db.collection('expenses').add(claim);
            alert('Claim submitted successfully');
            document.getElementById('expense-form').reset();
            document.getElementById('expense-date').value = new Date().toISOString().split('T')[0];
            fetchUserExpenses(user.uid);
        });
    }
});

async function fetchUserExpenses(uid) {
    const snapshot = await db.collection('expenses')
        .where('user_id', '==', uid)
        .orderBy('date', 'desc')
        .get();
    
    const body = document.getElementById('user-expenses-body');
    let html = '';
    if (snapshot.empty) {
        html = '<tr><td colspan="5" style="text-align: center;">No claims found</td></tr>';
    } else {
        snapshot.forEach(doc => {
            const data = doc.data();
            html += `
                <tr>
                    <td>${data.date}</td>
                    <td>${data.category}</td>
                    <td>${data.amount}</td>
                    <td><span class="badge badge-${data.status.toLowerCase()}">${data.status}</span></td>
                    <td>${data.admin_comment || '-'}</td>
                </tr>
            `;
        });
    }
    body.innerHTML = html;
}

async function fetchAdminExpenses() {
    const snapshot = await db.collection('expenses')
        .orderBy('created_at', 'desc')
        .get();
    
    const body = document.getElementById('admin-expenses-body');
    let html = '';
    if (snapshot.empty) {
        html = '<tr><td colspan="7" style="text-align: center;">No claims found</td></tr>';
    } else {
        snapshot.forEach(doc => {
            const data = doc.data();
            const id = doc.id;
            html += `
                <tr>
                    <td>${data.user_name}</td>
                    <td>${data.date}</td>
                    <td>${data.category}</td>
                    <td>${data.amount}</td>
                    <td>${data.description || '-'}</td>
                    <td><span class="badge badge-${data.status.toLowerCase()}">${data.status}</span></td>
                    <td>
                        ${data.status === 'Pending' ? `
                            <div class="admin-action-container">
                                <input type="text" id="comment-${id}" placeholder="Comment" class="form-control" style="width:100px;">
                                <button onclick="updateExpenseStatus('${id}', 'Approved')" class="btn btn-primary" style="padding: 5px 10px; background-color: #34a853;">Approve</button>
                                <button onclick="updateExpenseStatus('${id}', 'Rejected')" class="btn btn-primary" style="padding: 5px 10px; background-color: #ea4335;">Reject</button>
                            </div>
                        ` : (data.admin_comment || '-')}
                    </td>
                </tr>
            `;
        });
    }
    body.innerHTML = html;
}

async function updateExpenseStatus(id, status) {
    const comment = document.getElementById(`comment-${id}`).value;
    await db.collection('expenses').doc(id).update({
        status: status,
        admin_comment: comment
    });
    alert(`Expense ${status.toLowerCase()} successfully`);
    fetchAdminExpenses();
}
