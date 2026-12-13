
async function searchCandidates() {

    const query = document.getElementById("ai-query").value;
    const results = document.getElementById("ai-results");

    if (!query.trim()) {
        results.innerText = "Enter a search query.";
        return;
    }

    results.innerText = "Searching candidates...";

    try {

        const data = await apiRequest(
            "/rag/search",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    query: query
                })
            }
        );

        results.innerText = JSON.stringify(data, null, 2);

    } catch (error) {

        results.innerText = "Search failed: " + error.message;

    }
}
