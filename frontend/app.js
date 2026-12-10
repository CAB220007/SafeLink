const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");


// Registrierung (Demo)

if (registerForm) {

    registerForm.addEventListener("submit", function(event) {

        event.preventDefault();

        const name = document.getElementById("name").value;
        const email = document.getElementById("email").value;
        const password = document.getElementById("password").value;

        const confirmPassword =
            document.getElementById("confirmPassword").value;

        const message = document.getElementById("message");

        if (password !== confirmPassword) {

            message.textContent =
                "Die Passwörter stimmen nicht überein.";

            return;
        }

        // Nur Demo-Profildaten speichern, keine Passwörter.

        const user = {
            name: name,
            email: email
        };

        localStorage.setItem(
            "safelinkUser",
            JSON.stringify(user)
        );

        alert("Demo-Registrierung erfolgreich!");

        window.location.href = "index.html";

    });

}


// Login (Demo)

if (loginForm) {

    loginForm.addEventListener("submit", function(event) {

        event.preventDefault();

        const email = document.getElementById("email").value;

        const user = JSON.parse(
            localStorage.getItem("safelinkUser")
        );

        const message = document.getElementById("message");

        if (user && user.email === email) {

            window.location.href = "map.html";

        } else {

            message.textContent =
                "Kein registriertes Demo-Konto gefunden.";

        }

    });

}