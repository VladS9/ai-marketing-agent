const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
}

export function setToken(token) {
  localStorage.setItem("token", token);
}

export function clearToken() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
}

export function getUser() {
  if (typeof window === "undefined") return null;
  const u = localStorage.getItem("user");
  return u ? JSON.parse(u) : null;
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { "Content-Type": "application/json", ...options.headers };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (res.status === 401) {
    clearToken();
    if (typeof window !== "undefined") window.location.href = "/login";
    throw new Error("Neautentificat");
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Eroare server" }));
    throw new Error(err.detail || "Eroare");
  }
  return res.json();
}

export const api = {
  login: async (email, password) => {
    const res = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Login eșuat");
    }
    return res.json();
  },
  me: () => request("/auth/me"),
  stats: () => request("/api/stats"),
  properties: () => request("/api/properties"),
  addProperty: (data) => request("/api/properties", { method: "POST", body: JSON.stringify(data) }),
  leads: (status) => request(`/api/leads${status ? `?status_filter=${status}` : ""}`),
  pendingMessages: () => request("/api/messages/pending"),
  sentMessages: () => request("/api/messages/sent"),
  waLink: (id, text) =>
    request(`/api/messages/${id}/wa-link`, { method: "POST", body: JSON.stringify({ message_text: text }) }),
  markSent: (id) =>
    request(`/api/messages/${id}/mark-sent`, { method: "POST" }),
  markPosted: (id, text) =>
    request(`/api/messages/${id}/mark-posted`, { method: "POST", body: JSON.stringify({ message_text: text }) }),
  addLead: (data) => request("/api/leads", { method: "POST", body: JSON.stringify(data) }),
  importLeadsCSV: (leads, legalBasisConfirmed) =>
    request("/api/leads/import-csv", { method: "POST", body: JSON.stringify({ leads, legal_basis_confirmed: legalBasisConfirmed }) }),
  fbComment: (postText, propertyId) =>
    request("/api/tools/fb-comment", { method: "POST", body: JSON.stringify({ post_text: postText, property_id: propertyId }) }),
  deleteMessage: (id) => request(`/api/messages/${id}`, { method: "DELETE" }),
  importFromLink: (url) => request("/api/properties/import-link", { method: "POST", body: JSON.stringify({ url }) }),
  importFromCSV: (properties) => request("/api/properties/import-csv", { method: "POST", body: JSON.stringify({ properties }) }),
  campaigns: () => request("/api/campaigns"),
  launchCampaign: (propertyId, maxLeads = 5) =>
    request("/api/campaigns/launch", { method: "POST", body: JSON.stringify({ property_id: propertyId, max_leads: maxLeads }) }),
  notifications: () => request("/api/notifications"),
};
