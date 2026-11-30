async function fetch_user_info() {
    const user_info_paragraph = document.getElementById("user_info");
    if (!user_info_paragraph) return;

    user_info_paragraph.textContent = "Loading...";

    try {
        const response = await fetch("/protected/user_info", {
            method: "GET",
            cache: "no-store",
            credentials: "same-origin",
        });

        if (!response.ok) {
            user_info_paragraph.textContent = "Not authorized";
            return;
        }

        const user_info = await response.json();
        user_info_paragraph.textContent = JSON.stringify(user_info);
    } catch (error) {
        console.error("fetch_user_info failed:", error);
        user_info_paragraph.textContent = "Failed to load user info";
    }
}

// Call at the end of the script
fetch_user_info();