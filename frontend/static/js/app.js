
async function checkBackend() {

    try {

        const data = await apiRequest("/health");

        console.log("Backend status:", data);

    } catch (error) {

        console.error(error);

    }
}
