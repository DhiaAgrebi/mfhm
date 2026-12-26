
async function fetch_user_info() {
    const user_info_div = document.getElementById("user_info");
    const user_email_p = document.getElementById("user_email_p");
    const user_account_created_at_p = document.getElementById("user_account_created_at_p")
    const debugging = document.getElementById("debug_p")
    user_email_p.textContent = "Loading...";

    try {
        const response = await fetch("/protected/get_user_info", {
            method: "GET",
            cache: "no-store",
            credentials: "same-origin",
        });

        if (!response.ok) {
            user_email_p.textContent = "Not authorized";
            window.location.href = "/html/login.html";
            return;
        }

        const user_info = await response.json();
        user_email_p.textContent = user_info["user_email"];
        const date = new Date(user_info["user_account_created_at"])
        const readable = new Intl.DateTimeFormat(undefined, {
				dateStyle: "medium", // e.g., "Nov 23, 2026"
				timeStyle: "short",  // e.g., "4:33 PM" (depending on local timezone)
				}).format(date);
        user_account_created_at_p.textContent = readable;

    } catch (error) {
        console.error("fetch_user_info failed:", error);
        user_email_p.textContent = "Failed to load user info";
    }
}

const sign_out_button = document.getElementById("sign_out_button");
if (sign_out_button) {
    sign_out_button.addEventListener("click", async () => {
        try {
            await fetch("/logout", { method: "POST", credentials: "same-origin" });
        } finally {
            window.location.href = "/html/login.html";
        }
    });
}

fetch_user_info();

