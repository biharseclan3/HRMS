let currentUser = null;
const video = document.getElementById('video');
const canvas = document.getElementById('canvas');

auth.onAuthStateChanged(async (user) => {
    if (!user) return; // auth-guard.js handles redirection
    currentUser = user;
    initCamera();
    checkTodayStatus();
    
    document.getElementById('logout-btn').addEventListener('click', () => auth.signOut());
});

async function initCamera() {
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true });
            video.srcObject = stream;
        } catch (err) {
            console.error("Camera access denied", err);
        }
    }
}

async function checkTodayStatus() {
    const today = new Date().toISOString().split('T')[0];
    const statusText = document.getElementById('status-text');
    const controls = document.getElementById('punch-controls');
    
    const docId = `${currentUser.uid}_${today}`;
    const doc = await db.collection('attendance').doc(docId).get();
    
    if (!doc.exists) {
        statusText.innerText = 'Not Marked';
        statusText.style.color = 'var(--google-red)';
        controls.innerHTML = `<button onclick="captureAndPunch('in')" class="btn btn-primary">Punch In</button>`;
    } else {
        const data = doc.data();
        if (!data.punch_out_time) {
            statusText.innerText = 'Punched In';
            statusText.style.color = 'var(--google-blue)';
            controls.innerHTML = `
                <p>Punched In at: ${data.punch_in_time}</p>
                <button onclick="captureAndPunch('out')" class="btn btn-danger">Punch Out</button>
            `;
        } else {
            statusText.innerText = 'Completed';
            statusText.style.color = 'var(--google-green)';
            controls.innerHTML = `
                <p>Punched In: ${data.punch_in_time}</p>
                <p>Punched Out: ${data.punch_out_time}</p>
                <p>Duration: ${data.duration} hours</p>
                <div class="alert alert-success" style="display:block">Attendance Completed for Today</div>
            `;
        }
    }
}

async function captureAndPunch(type) {
    const context = canvas.getContext('2d');
    canvas.width = 320;
    canvas.height = 240;
    context.drawImage(video, 0, 0, 320, 240);
    const imageData = canvas.toDataURL('image/png');
    
    const msg = document.getElementById('message');
    msg.style.display = 'none';
    
    const today = new Date().toISOString().split('T')[0];
    const time = new Date().toLocaleTimeString('en-GB');
    const docId = `${currentUser.uid}_${today}`;

    try {
        // Upload image to Firebase Storage
        const blob = await (await fetch(imageData)).blob();
        const storageRef = storage.ref(`attendance/${currentUser.uid}/${today}_${type}.png`);
        await storageRef.put(blob);
        const imageUrl = await storageRef.getDownloadURL();

        if (type === 'in') {
            await db.collection('attendance').doc(docId).set({
                user_id: currentUser.uid,
                date: today,
                punch_in_time: time,
                punch_in_image: imageUrl,
                status: 'Present'
            });
        } else {
            const doc = await db.collection('attendance').doc(docId).get();
            const startStr = `${today} ${doc.data().punch_in_time}`;
            const start = new Date(startStr);
            const end = new Date();
            const duration = ((end - start) / (1000 * 60 * 60)).toFixed(2);

            await db.collection('attendance').doc(docId).update({
                punch_out_time: time,
                punch_out_image: imageUrl,
                duration: duration
            });
        }
        
        msg.innerText = `Punch ${type} successful!`;
        msg.className = 'alert alert-success';
        msg.style.display = 'block';
        setTimeout(() => checkTodayStatus(), 2000);
        
    } catch (err) {
        msg.innerText = 'Error: ' + err.message;
        msg.className = 'alert alert-error';
        msg.style.display = 'block';
    }
}
