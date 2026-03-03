// Firebase configuration
const firebaseConfig = {
  apiKey: "AIzaSyDziiIHskFGdB9Bta11PfKTUimRDTtnZKA",
  authDomain: "studio-7888034640-fcbf3.firebaseapp.com",
  projectId: "studio-7888034640-fcbf3",
  storageBucket: "studio-7888034640-fcbf3.firebasestorage.app",
  messagingSenderId: "847485435656",
  appId: "1:847485435656:web:b523c5cf8f78bd8839f6bd"
};

// Initialize Firebase (Compat SDK)
firebase.initializeApp(firebaseConfig);

// Initialize services
const auth = firebase.auth();
const db = firebase.firestore();
const storage = firebase.storage();
