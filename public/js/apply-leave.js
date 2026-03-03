let currentUser = null;

auth.onAuthStateChanged(async (user) => {
    if (!user) return; // auth-guard.js handles redirection
    currentUser = user;
    fetchBalances();
    fetchLeaveHistory();
    
    document.getElementById('logout-btn').addEventListener('click', () => auth.signOut());
});

async function fetchBalances() {
    const doc = await db.collection('leave_balances').doc(currentUser.uid).get();
    if (doc.exists) {
        const data = doc.data();
        document.getElementById('bl-cl').innerText = data.cl || 0;
        document.getElementById('bl-pl').innerText = data.pl || 0;
        document.getElementById('bl-sl').innerText = data.sl || 0;
        document.getElementById('bl-paid').innerText = data.paid || 0;
        document.getElementById('bl-comp').innerText = data.comp_off || 0;
    }
}

async function fetchLeaveHistory() {
    const snapshot = await db.collection('leaves')
        .where('user_id', '==', currentUser.uid)
        .orderBy('created_at', 'desc')
        .get();
        
    const body = document.getElementById('leave-history-body');
    if (snapshot.empty) {
        body.innerHTML = '<tr><td colspan="5" style="text-align:center;">No history found.</td></tr>';
        return;
    }
    
    let html = '';
    snapshot.forEach(doc => {
        const data = doc.data();
        const statusClass = `status-${data.status.toLowerCase()}`;
        html += `
            <tr>
                <td>${data.type}</td>
                <td>${data.start_date}</td>
                <td>${data.end_date}</td>
                <td>${data.days_count}</td>
                <td class="status-badge ${statusClass}">${data.status}</td>
            </tr>
        `;
    });
    body.innerHTML = html;
}

document.getElementById('leave-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const type = document.getElementById('leave-type').value;
    const startDate = document.getElementById('start-date').value;
    const endDate = document.getElementById('end-date').value;
    const reason = document.getElementById('leave-reason').value;
    
    const start = new Date(startDate);
    const end = new Date(endDate);
    const days = ((end - start) / (1000 * 60 * 60 * 24)) + 1;
    
    if (days <= 0) {
        alert("End date must be after start date");
        return;
    }

    try {
        await db.collection('leaves').add({
            user_id: currentUser.uid,
            type: type,
            start_date: startDate,
            end_date: endDate,
            days_count: days,
            reason: reason,
            status: 'Pending',
            created_at: firebase.firestore.FieldValue.serverTimestamp()
        });
        
        alert("Leave application submitted!");
        location.reload();
    } catch (err) {
        alert("Error: " + err.message);
    }
});
