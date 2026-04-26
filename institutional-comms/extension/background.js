/**
 * Background Service Worker — InstituteMail Mediator
 * Handles: auth token management, API communication, messaging with content/popup scripts
 */

const API_BASE = "http://localhost:8000";

// ─── Storage Helpers ──────────────────────────────────────────────────────────

async function getAuthToken() {
  return new Promise((resolve) => {
    chrome.storage.local.get(["auth_token"], (result) => {
      resolve(result.auth_token || null);
    });
  });
}

async function setAuthToken(token) {
  return new Promise((resolve) => {
    chrome.storage.local.set({ auth_token: token }, resolve);
  });
}

async function clearAuth() {
  return new Promise((resolve) => {
    chrome.storage.local.remove(["auth_token", "user_profile"], resolve);
  });
}

async function getUserProfile() {
  return new Promise((resolve) => {
    chrome.storage.local.get(["user_profile"], (result) => {
      resolve(result.user_profile || null);
    });
  });
}

// ─── API Helpers ──────────────────────────────────────────────────────────────

async function apiRequest(endpoint, method = "GET", body = null) {
  const token = await getAuthToken();
  const headers = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const options = { method, headers };
  if (body) options.body = JSON.stringify(body);

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, options);
    if (response.status === 401) {
      await clearAuth();
      return { error: "Unauthorized. Please log in again.", status: 401 };
    }
    const data = await response.json();
    return { data, status: response.status, ok: response.ok };
  } catch (err) {
    console.error("[Background] API error:", err);
    return { error: `Cannot reach server: ${err.message}`, status: 0 };
  }
}

// ─── Message Handler ──────────────────────────────────────────────────────────

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  handleMessage(message, sender)
    .then(sendResponse)
    .catch((err) => sendResponse({ error: err.message }));
  return true; // Keep channel open for async response
});

async function handleMessage(message, sender) {
  const { type, payload } = message;

  switch (type) {
    // ── Auth ──────────────────────────────────────────────────────────────
    case "LOGIN": {
      const result = await apiRequest("/auth/login", "POST", payload);
      if (result.ok && result.data?.access_token) {
        await setAuthToken(result.data.access_token);
        await chrome.storage.local.set({ user_profile: result.data.user });
        return { success: true, user: result.data.user };
      }
      return { success: false, error: result.data?.detail || "Login failed" };
    }

    case "LOGOUT": {
      await clearAuth();
      return { success: true };
    }

    case "GET_AUTH_STATUS": {
      const token = await getAuthToken();
      const user = await getUserProfile();
      return { isAuthenticated: !!token, user };
    }

    // ── Email Analysis ────────────────────────────────────────────────────
    case "ANALYZE_EMAIL": {
      const result = await apiRequest("/emails/analyze", "POST", payload);
      if (result.ok) return { success: true, analysis: result.data };
      return { success: false, error: result.data?.detail || result.error };
    }

    case "LIST_EMAILS": {
      const qs = new URLSearchParams(payload || {}).toString();
      const result = await apiRequest(`/emails/?${qs}`);
      if (result.ok) return { success: true, emails: result.data };
      return { success: false, error: result.error };
    }

    case "GET_EMAIL_ANALYSIS": {
      const result = await apiRequest(`/emails/${payload.id}`);
      if (result.ok) return { success: true, analysis: result.data };
      return { success: false, error: result.error };
    }

    case "APPROVE_ROUTING": {
      const result = await apiRequest(`/emails/${payload.email_id}/approve`, "POST", {
        approved_routing: payload.approved_routing,
        notes: payload.notes,
      });
      if (result.ok) return { success: true };
      return { success: false, error: result.data?.detail || result.error };
    }

    case "FORWARD_EMAIL": {
      const result = await apiRequest(`/emails/${payload.email_id}/forward`, "POST");
      if (result.ok) return { success: true, data: result.data };
      return { success: false, error: result.data?.detail || result.error };
    }

    // ── Dashboard ─────────────────────────────────────────────────────────
    case "GET_DASHBOARD_STATS": {
      const result = await apiRequest("/dashboard/stats");
      if (result.ok) return { success: true, stats: result.data };
      return { success: false, error: result.error };
    }

    // ── Hierarchy ─────────────────────────────────────────────────────────
    case "LIST_USERS": {
      const result = await apiRequest("/hierarchy/users");
      if (result.ok) return { success: true, users: result.data };
      return { success: false, error: result.error };
    }

    default:
      return { error: `Unknown message type: ${type}` };
  }
}

// ─── Extension Install / Update ───────────────────────────────────────────────

chrome.runtime.onInstalled.addListener((details) => {
  if (details.reason === "install") {
    console.log("[InstituteMail] Extension installed. Opening popup...");
  }
});

console.log("[InstituteMail] Background service worker started.");
