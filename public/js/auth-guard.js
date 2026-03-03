// Ultimate Auth Guard - Resolves Redirect Loops
(function() {
    const style = document.createElement('style');
    style.id = 'auth-guard-style';
    style.innerHTML = 'html { visibility: hidden !important; background: white; }';
    document.head.appendChild(style);

    function getCleanPath() {
        let p = window.location.pathname.toLowerCase().replace(/\/$/, "");
        if (p === "" || p === "/") return "/";
        if (p.endsWith('.html')) p = p.substring(0, p.length - 5);
        return p;
    }

    const currentPath = getCleanPath();
    const isLoginPage = (currentPath === "/" || currentPath === "/index");

    console.log("Auth Guard Check:", { currentPath, isLoginPage });

    auth.onAuthStateChanged((user) => {
        console.log("Auth State:", { hasUser: !!user });

        if (user) {
            if (isLoginPage) {
                console.log("Authenticated -> Redirecting to Dashboard");
                window.location.replace("/dashboard.html");
            } else {
                console.log("Authenticated -> Viewing Private Page");
                document.getElementById('auth-guard-style').remove();
            }
        } else {
            // Delay before redirecting to allow persistence to load
            setTimeout(() => {
                const stillNoUser = !auth.currentUser;
                if (stillNoUser && !isLoginPage) {
                    console.log("Still no user -> Redirecting to Login");
                    window.location.replace("/index.html");
                } else if (isLoginPage) {
                    console.log("No user -> Viewing Login Page");
                    const s = document.getElementById('auth-guard-style');
                    if (s) s.remove();
                }
            }, 500); // 500ms should be enough for persistence check
        }
    });

    // Safety timeout
    setTimeout(() => {
        const s = document.getElementById('auth-guard-style');
        if (s) {
            console.warn("Auth check timeout");
            s.remove();
        }
    }, 3000);
})();
