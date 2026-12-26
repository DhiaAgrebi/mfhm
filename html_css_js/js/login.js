const loginForm = document.getElementById("login_form");
const serverResponseElement = document.getElementById("server_response"); // make sure this exists in your HTML

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const response = await fetch(loginForm.action, {   // uses the form's action attribute
      method: loginForm.method || "POST",               // uses the form's method attribute
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({
        user_email: document.getElementById("login_form_email_input").value,
        user_password: document.getElementById("login_form_password_input").value,
      }),
    });

    const rawText = await response.text();
    let data = null;
    try {
      data = JSON.parse(rawText);
    } catch {
      serverResponseElement.innerText = rawText;
      return;
    }

    if (response.ok && data.status === "ok") {
      window.location.replace(data.redirect || "/html/dashboard.html");
      return;
    }

    serverResponseElement.innerText = data.message || rawText;
  } catch (err) {
    serverResponseElement.innerText = err.message;
  }
});
