
const API_BASE_URL = "/api/v1";

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(
        `${API_BASE_URL}${endpoint}`,
        options
    );

    const contentType = response.headers.get("content-type") || "";

    let responseData;

    if (contentType.includes("application/json")) {
        responseData = await response.json();
    } else {
        responseData = await response.text();
    }

    if (!response.ok) {
        const detail =
            typeof responseData === "object"
                ? responseData.detail || JSON.stringify(responseData)
                : responseData;

        throw new Error(`HTTP ${response.status}: ${detail}`);
    }

    return responseData;
}
