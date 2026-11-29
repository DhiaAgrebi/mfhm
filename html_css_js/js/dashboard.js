async function fetch_user_info () {
    const response = await fetch("/protected/dashboard_info", {
        method: "GET",
        cache: "no-store"
});
        const user_info = await response.json();} catch (error) {}}

        
