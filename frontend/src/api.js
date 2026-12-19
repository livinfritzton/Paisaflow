const BASE_URL =
    import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function api(path, method = "GET", body) {
    const response = await fetch(`${BASE_URL}${path}`, {
        method,
        headers: {
            "Content-Type": "application/json"
        },
        ...(body !== undefined && {
            body: JSON.stringify(body)
        })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : "Request failed"
        );
    }

    return data;
}