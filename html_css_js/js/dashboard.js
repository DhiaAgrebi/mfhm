
async function fetch_user_info() {
    const user_info_div = document.getElementById("user_info");
    const user_email_p = document.getElementById("user_email");

    user_email_p.textContent = "Loading...";

    try {
        const response = await fetch("/protected/user_info", {
            method: "GET",
            cache: "no-store",
            credentials: "same-origin",
        });

        if (!response.ok) {
            user_email_p.textContent = "Not authorized";
            return;
        }

        const user_info = await response.json();
        user_email_p.textContent = user_info["email"];

    } catch (error) {
        console.error("fetch_user_info failed:", error);
        user_email_p.textContent = "Failed to load user info";
    }
}

fetch_user_info();
