async function fetch_user_info () {
    const response = await fetch("/protected/user_info", {
        method: "GET",
        cache: "no-store"
});
        const user_info = await response.json();} catch (error) {}
        const user_info_paragraph = document.getElementById("user_info")
        user_info_paragraph.innerText = user_info
}

fetch_user_info()
