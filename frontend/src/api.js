const BASE_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export function getWorkspaceToken() {
  let token = localStorage.getItem("paisaflow_workspace");

  if (!token) {
    const bytes = crypto.getRandomValues(new Uint8Array(32));

    token = Array.from(bytes)
      .map(byte => byte.toString(16).padStart(2, "0"))
      .join("");

    localStorage.setItem("paisaflow_workspace", token);
  }

  return token;
}

export async function api(path, method = "GET", body) {
  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      "X-Workspace-Token": getWorkspaceToken()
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