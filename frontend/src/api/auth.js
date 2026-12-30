const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export async function login(username, password) {
  const response = await fetch(`${API_BASE}/accounts/login/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Login failed.");
  }
  return data;
}

export async function logout(token) {
  await fetch(`${API_BASE}/accounts/logout/`, {
    method: "POST",
    headers: { Authorization: `Token ${token}` },
  });
}

export async function getMe(token) {
  const response = await fetch(`${API_BASE}/accounts/me/`, {
    headers: { Authorization: `Token ${token}` },
  });
  if (!response.ok) {
    throw new Error("Session expired.");
  }
  return response.json();
}
