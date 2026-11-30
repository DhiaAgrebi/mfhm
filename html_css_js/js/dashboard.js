async function fetch_user_info() {
    const user_info_paragraph = document.getElementById("user_info");
    if (!user_info_paragraph) {
        return;
    }

    try {
        const response = await fetch("/protected/user_info", {
            method: "GET",
            cache: "no-store"
        });

        if (!response.ok) {
            user_info_paragraph.innerText = "Not authorized";
            return;
        }

        const user_info = await response.json();
        user_info_paragraph.innerText = JSON.stringify(user_info);
    } catch (error) {
        user_info_paragraph.innerText = "Failed to load user info";
    }
}

fetch_user_info();
