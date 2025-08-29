const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export function setToken(tok) {
  localStorage.setItem("token", tok);
}
export function getToken() {
  return localStorage.getItem("token");
}

async function req(path, { method = "GET", body, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth && getToken()) headers["Authorization"] = `Bearer ${getToken()}`;
  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.json();
}

export const api = {
  login: (email, password) =>
    req("/auth/login", {
      method: "POST",
      body: { email, password },
      auth: false,
    }),
  createJob: (payload) => req("/api/notify", { method: "POST", body: payload }),
  listJobs: () => req("/api/jobs"),
};
