document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    const fingerprintForm = document.getElementById('fingerprintForm');

    // Live Validation
    function validateForm(form) {
        const username = form.querySelector('input[name="username"]');
        const password = form.querySelector('input[name="password"]');
        let valid = true;

        if (username.value.trim().length < 3) {
            username.style.border = "2px solid red";
            valid = false;
        } else {
            username.style.border = "2px solid green";
        }

        if (password.value.trim().length < 6) {
            password.style.border = "2px solid red";
            valid = false;
        } else {
            password.style.border = "2px solid green";
        }

        return valid;
    }

    if (loginForm) {
        loginForm.addEventListener('submit', (e) => {
            if (!validateForm(loginForm)) e.preventDefault();
        });
    }

    if (registerForm) {
        registerForm.addEventListener('submit', (e) => {
            if (!validateForm(registerForm)) e.preventDefault();
        });
    }

    // Loader
    if (fingerprintForm) {
        fingerprintForm.addEventListener('submit', () => {
            document.getElementById('loadingOverlay').style.display = 'block';
        });
    }

    // Fingerprint Preview
    const fileInput = document.getElementById('fingerprintInput');
    const preview = document.getElementById('fingerprintPreview');
    if (fileInput) {
        fileInput.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    preview.src = e.target.result;
                    preview.style.display = 'block';
                }
                reader.readAsDataURL(file);
            }
        });
    }
});

// Help Modal Functions
function openHelp() {
    document.getElementById('helpModal').style.display = 'block';
}
function closeHelp() {
    document.getElementById('helpModal').style.display = 'none';
}