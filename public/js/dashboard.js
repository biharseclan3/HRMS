auth.onAuthStateChanged(async (user) => {
    if (!user) return; // auth-guard.js handles redirection

    // Fetch user details from Firestore
    const userDoc = await db.collection('users').doc(user.uid).get();
    if (!userDoc.exists) {
        console.error('User data not found in Firestore');
        return;
    }

    const userData = userDoc.data();
    document.getElementById('user-name').innerText = userData.name || user.email;
    document.getElementById('user-role').innerText = userData.role;
    document.getElementById('welcome-msg').innerText = `Welcome, ${userData.name || 'User'}`;

    // Setup Sidebar based on role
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
    } else {
        navHtml = `
            <li><a href="dashboard.html"><i class="fas fa-home"></i> Dashboard</a></li>
            <li><a href="punch.html"><i class="fas fa-id-card"></i> My Attendance</a></li>
            <li><a href="apply-leave.html"><i class="fas fa-envelope-open-text"></i> Apply Leave</a></li>
            <li><a href="expenses.html"><i class="fas fa-wallet"></i> My Expenses</a></li>
            <li><a href="#" id="logout-btn"><i class="fas fa-sign-out-alt"></i> Logout</a></li>
        `;
        document.getElementById('balances-card').style.display = 'block';
        fetchBalances(user.uid);
    }
    nav.innerHTML = navHtml;

    document.getElementById('logout-btn').addEventListener('click', (e) => {
        e.preventDefault();
        auth.signOut();
    });

    fetchAttendance(user.uid);
});

async function fetchBalances(uid) {
    const balanceDoc = await db.collection('leave_balances').doc(uid).get();
    const container = document.getElementById('balance-container');
    if (balanceDoc.exists) {
        const data = balanceDoc.data();
        container.innerHTML = `
            <div class="balance-item"><strong>${data.cl || 0}</strong> CL</div>
            <div class="balance-item"><strong>${data.pl || 0}</strong> PL</div>
            <div class="balance-item"><strong>${data.sl || 0}</strong> SL</div>
            <div class="balance-item"><strong>${data.paid || 0}</strong> Paid</div>
            <div class="balance-item"><strong>${data.comp_off || 0}</strong> Comp Off</div>
        `;
    }
}

async function fetchAttendance(uid) {
    const snapshot = await db.collection('attendance')
        .where('user_id', '==', uid)
        .orderBy('date', 'desc')
        .limit(7)
        .get();
    
    const body = document.getElementById('attendance-body');
    if (snapshot.empty) {
        body.innerHTML = '<tr><td colspan="5" style="text-align: center;">No recent records</td></tr>';
        return;
    }

    let html = '';
    snapshot.forEach(doc => {
        const data = doc.data();
        html += `
            <tr>
                <td>${data.date}</td>
                <td>${data.punch_in_time || '-'}</td>
                <td>${data.punch_out_time || '-'}</td>
                <td>${data.duration || '0'}</td>
                <td>${data.status}</td>
            </tr>
        `;
    });
    body.innerHTML = html;
}
