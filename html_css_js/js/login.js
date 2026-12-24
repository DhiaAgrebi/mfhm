const serverResponseElement = document.getElementById("server_response");
const loginSubmitButton = document.getElementById("login_form_submit_button");

loginSubmitButton.addEventListener("click", async (event) => {
  event.preventDefault();
  try {
    const response = await fetch("/login", {
      method: "POST",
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
