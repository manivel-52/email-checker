const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

function authHeaders(token) {
  return { Authorization: `Token ${token}` };
}

export async function getLists(token) {
  const response = await fetch(`${API_BASE}/lists/`, {
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error("Failed to load lists.");
  }
  return response.json();
}

export async function submitEmails(token, { text, file, name }) {
  const formData = new FormData();
  if (file) {
    formData.append("file", file);
  } else {
    formData.append("text", text);
  }
  if (name.trim()) formData.append("name", name.trim());

  const response = await fetch(`${API_BASE}/lists/`, {
    method: "POST",
    headers: authHeaders(token),
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Failed to submit emails.");
  }
  return data;
}

export async function getProgress(token, listId) {
  const response = await fetch(`${API_BASE}/lists/${listId}/progress/`, {
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error("Failed to load progress.");
  }
  return response.json();
}

export async function getResults(token, listId, { status = "", page = 1 } = {}) {
  const params = new URLSearchParams({ page: String(page) });
  if (status) params.set("status", status);

  const response = await fetch(`${API_BASE}/lists/${listId}/results/?${params}`, {
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error("Failed to load results.");
  }
  return response.json();
}

function slugify(value) {
  return String(value || "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export async function downloadCsv(token, listId, status = "", listName = "") {
  const params = status ? `?status=${encodeURIComponent(status)}` : "";
  const response = await fetch(`${API_BASE}/lists/${listId}/download/${params}`, {
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error("Failed to download CSV.");
  }

  const baseName = slugify(listName) || `list-${listId}`;
  const filename = status ? `${baseName}-${status}.csv` : `${baseName}.csv`;

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
