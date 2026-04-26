/**
 * Popup Script — InstituteMail Mediator Extension
 * Handles: login/logout, dashboard stats, email list, manual analysis, email detail modal
 */

// ─── DOM References ────────────────────────────────────────────────────────

const loginScreen = document.getElementById("login-screen");
const mainScreen = document.getElementById("main-screen");
const loginForm = document.getElementById("login-form");
const emailInput = document.getElementById("email-input");
const passwordInput = document.getElementById("password-input");
const loginError = document.getElementById("login-error");
const loginBtn = document.getElementById("login-btn");
const loginBtnText = document.getElementById("login-btn-text");
const loginSpinner = document.getElementById("login-spinner");
const logoutBtn = document.getElementById("logout-btn");
const userRoleDisplay = document.getElementById("user-role-display");

// Dashboard
const statTotal = document.getElementById("stat-total");
const statPending = document.getElementById("stat-pending");
const statForwarded = document.getElementById("stat-forwarded");
const statScore = document.getElementById("stat-score");
const intentChart = document.getElementById("intent-chart");
const recentActivity = document.getElementById("recent-activity");
const refreshBtn = document.getElementById("refresh-dashboard-btn");

// Emails
const emailList = document.getElementById("email-list");
const filterIntent = document.getElementById("filter-intent");
const filterStatus = document.getElementById("filter-status");

// Analyze
const manualSubject = document.getElementById("manual-subject");
const manualSender = document.getElementById("manual-sender");
const manualBody = document.getElementById("manual-body");
const manualAnalyzeBtn = document.getElementById("manual-analyze-btn");
const manualResult = document.getElementById("manual-result");

// Modal
const emailModal = document.getElementById("email-modal");
const modalClose = document.getElementById("modal-close");
const modalSubject = document.getElementById("modal-subject");
const modalContent = document.getElementById("modal-content");

// ─── Helpers ───────────────────────────────────────────────────────────────

function msg(type, payload) {
    return chrome.runtime.sendMessage({ type, payload });
}

function timeAgo(dateStr) {
    if (!dateStr) return "";
    const diff = (Date.now() - new Date(dateStr)) / 1000;
    if (diff < 60) return "just now";
    if (diff < 3600) return Math.floor(diff / 60) + "m ago";
    if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
    return Math.floor(diff / 86400) + "d ago";
}

function showError(el, text) {
    el.textContent = text;
    el.classList.remove("hidden");
}

function hideError(el) {
    el.classList.add("hidden");
}

// Intent colors for chart bars
const INTENT_COLORS = {
    "Urgent": "#ef4444",
    "Action Required": "#f97316",
    "Approval Required": "#eab308",
    "Compliance": "#a855f7",
    "Financial": "#3b82f6",
    "Informational": "#22c55e",
    "Unknown": "#475569",
};

const INTENT_ICONS = {
    "Urgent": "🚨", "Action Required": "⚡", "Approval Required": "✅",
    "Compliance": "📋", "Financial": "💰", "Informational": "ℹ️", "Unknown": "❓"
};

const ACTION_ICONS = {
    "Email Analyzed": "🔍",
    "Routing Approved": "✅",
    "Email Forwarded": "📤",
    "Routing Rejected": "❌",
    "User Login": "🔐",
    "User Created": "👤",
    "Hierarchy Updated": "🏛️",
};

// ─── Auth ──────────────────────────────────────────────────────────────────

async function checkAuth() {
    const res = await msg("GET_AUTH_STATUS");
    if (res?.isAuthenticated) {
        showMainScreen(res.user);
        loadDashboard();
    } else {
        showLoginScreen();
    }
}

function showLoginScreen() {
    loginScreen.classList.remove("hidden");
    mainScreen.classList.add("hidden");
}

function showMainScreen(user) {
    loginScreen.classList.add("hidden");
    mainScreen.classList.remove("hidden");
    if (user) {
        userRoleDisplay.textContent = `${user.role || "Mediator"} • ${user.name || ""}`;
    }
}

loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideError(loginError);
    loginBtnText.textContent = "Signing in...";
    loginSpinner.classList.remove("hidden");
    loginBtn.disabled = true;

    const res = await msg("LOGIN", {
        email: emailInput.value.trim(),
        password: passwordInput.value,
    });

    loginBtnText.textContent = "Sign In";
    loginSpinner.classList.add("hidden");
    loginBtn.disabled = false;

    if (res?.success) {
        showMainScreen(res.user);
        loadDashboard();
    } else {
        showError(loginError, res?.error || "Login failed. Check credentials.");
    }
});

logoutBtn.addEventListener("click", async () => {
    await msg("LOGOUT");
    emailInput.value = "";
    passwordInput.value = "";
    showLoginScreen();
});

// ─── Tab Navigation ────────────────────────────────────────────────────────

document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-content").forEach(c => c.classList.add("hidden"));

        btn.classList.add("active");
        const tabId = "tab-" + btn.dataset.tab;
        document.getElementById(tabId).classList.remove("hidden");

        if (btn.dataset.tab === "emails") loadEmails();
    });
});

// ─── Dashboard ─────────────────────────────────────────────────────────────

async function loadDashboard() {
    const res = await msg("GET_DASHBOARD_STATS");
    if (!res?.success) {
        statTotal.textContent = "—";
        return;
    }
    const stats = res.stats;

    // Stats
    statTotal.textContent = stats.total_emails ?? 0;
    statPending.textContent = stats.pending_routing ?? 0;
    statForwarded.textContent = stats.forwarded_today ?? 0;
    statScore.textContent = (stats.avg_cc_score ?? 0) + "%";

    // Intent Chart
    const intents = stats.intent_breakdown || {};
    const maxCount = Math.max(1, ...Object.values(intents));
    intentChart.innerHTML = "";

    Object.entries(intents).forEach(([intent, count]) => {
        const pct = Math.round((count / maxCount) * 100);
        const color = INTENT_COLORS[intent] || "#6366f1";
        const icon = INTENT_ICONS[intent] || "📧";
        intentChart.innerHTML += `
      <div class="intent-bar-row">
        <div class="intent-bar-label">${icon} ${intent}</div>
        <div class="intent-bar-track">
          <div class="intent-bar-fill" style="width:${pct}%;background:${color};"></div>
        </div>
        <div class="intent-bar-count">${count}</div>
      </div>`;
    });

    if (Object.keys(intents).length === 0) {
        intentChart.innerHTML = `<div class="loading-text">No data yet</div>`;
    }

    // Recent Activity
    recentActivity.innerHTML = "";
    const activities = stats.recent_activity || [];
    if (activities.length === 0) {
        recentActivity.innerHTML = `<div class="loading-text">No recent activity</div>`;
    } else {
        activities.slice(0, 6).forEach((act) => {
            const icon = ACTION_ICONS[act.action] || "📌";
            recentActivity.innerHTML += `
        <div class="activity-item">
          <div class="activity-dot">${icon}</div>
          <div>
            <div class="activity-text">${act.action}</div>
            <div class="activity-time">${timeAgo(act.timestamp)}</div>
          </div>
        </div>`;
        });
    }
}

refreshBtn.addEventListener("click", loadDashboard);

// ─── Email List ─────────────────────────────────────────────────────────────

async function loadEmails() {
    emailList.innerHTML = `<div class="loading-text">Loading...</div>`;

    const params = {};
    if (filterIntent.value) params.intent = filterIntent.value;
    if (filterStatus.value) params.status = filterStatus.value;

    const res = await msg("LIST_EMAILS", params);

    if (!res?.success) {
        emailList.innerHTML = `<div class="loading-text" style="color:#fca5a5;">Failed to load emails.</div>`;
        return;
    }

    const emails = res.emails || [];
    emailList.innerHTML = "";

    if (emails.length === 0) {
        emailList.innerHTML = `<div class="loading-text">No emails found.</div>`;
        return;
    }

    emails.forEach((email) => {
        const statusClass = {
            Pending: "badge-pending", Approved: "badge-approved",
            Forwarded: "badge-forwarded", Rejected: "badge-rejected"
        }[email.routing_status] || "badge-pending";

        const item = document.createElement("div");
        item.className = "email-item";
        item.innerHTML = `
      <div class="email-subject">${escapeHtml(email.subject)}</div>
      <div class="email-meta">
        <div class="email-sender">${escapeHtml(email.sender_email)}</div>
        <div class="email-badges">
          <span class="badge badge-intent">${email.intent || "?"}</span>
          <span class="badge ${statusClass}">${email.routing_status || "Pending"}</span>
        </div>
      </div>`;
        item.addEventListener("click", () => openEmailModal(email));
        emailList.appendChild(item);
    });
}

filterIntent.addEventListener("change", loadEmails);
filterStatus.addEventListener("change", loadEmails);

// ─── Email Modal ────────────────────────────────────────────────────────────

async function openEmailModal(email) {
    modalSubject.textContent = email.subject;
    emailModal.classList.remove("hidden");

    // Get full analysis
    const res = await msg("GET_EMAIL_ANALYSIS", { id: email.id });
    const analysis = res?.success ? res.analysis : email;

    const scoreColor = (analysis.cc_completeness_score || 0) >= 80 ? "#22c55e" :
        (analysis.cc_completeness_score || 0) >= 50 ? "#eab308" : "#ef4444";

    const routingHtml = (analysis.routing_suggestions || []).slice(0, 5).map(s => `
    <div class="routing-item">
      <div>👤</div>
      <div>
        <div class="routing-role">${s.name || s.role} <span style="font-size:10px;color:#64748b;">(${s.role})</span></div>
        <div class="routing-reason">${s.reason}</div>
      </div>
    </div>`).join("") || `<div class="loading-text">No suggestions</div>`;

    const missingHtml = (analysis.missing_recipients || []).map(m =>
        `<div style="color:#fca5a5;font-size:11px;padding:2px 0;">⚠️ ${m.name || m.email} (${m.role})</div>`
    ).join("") || `<div style="color:#4ade80;font-size:11px;">✓ All required stakeholders included</div>`;

    modalContent.innerHTML = `
    <div class="result-field">
      <div class="result-label">From</div>
      <div class="result-value">${escapeHtml(analysis.sender_name || "")} &lt;${escapeHtml(analysis.sender_email)}&gt; ${analysis.sender_role ? `<span style="color:#818cf8;">[${analysis.sender_role}]</span>` : ""}</div>
    </div>

    <div style="display:flex;gap:8px;margin-bottom:12px;">
      <span style="background:rgba(99,102,241,0.2);color:#a5b4fc;border:1px solid rgba(99,102,241,0.3);padding:3px 10px;border-radius:99px;font-size:10px;font-weight:600;">${INTENT_ICONS[analysis.intent] || "📧"} ${analysis.intent}</span>
      <span style="background:rgba(168,85,247,0.15);color:#c084fc;border:1px solid rgba(168,85,247,0.2);padding:3px 10px;border-radius:99px;font-size:10px;font-weight:600;">${analysis.priority} Priority</span>
      <span style="background:rgba(255,255,255,0.05);color:#94a3b8;border:1px solid rgba(255,255,255,0.1);padding:3px 10px;border-radius:99px;font-size:10px;">${analysis.routing_status}</span>
    </div>

    <div class="result-field">
      <div class="result-label">AI Summary</div>
      <div class="result-value" style="background:rgba(99,102,241,0.05);padding:8px;border-radius:7px;border-left:2px solid #6366f1;">${escapeHtml(analysis.ai_summary || "—")}</div>
    </div>

    ${(analysis.extracted_actions || []).length > 0 ? `
    <div class="result-field">
      <div class="result-label">Action Items</div>
      <ul style="padding-left:16px;color:#cbd5e1;font-size:11px;line-height:1.8;">
        ${analysis.extracted_actions.map(a => `<li>${escapeHtml(a)}</li>`).join("")}
      </ul>
    </div>` : ""}

    ${(analysis.extracted_deadlines || []).length > 0 ? `
    <div class="result-field">
      <div class="result-label">Deadlines</div>
      <div style="display:flex;flex-wrap:wrap;gap:4px;">
        ${analysis.extracted_deadlines.map(d => `<span style="background:rgba(239,68,68,0.1);color:#fca5a5;border:1px solid rgba(239,68,68,0.2);padding:2px 8px;border-radius:99px;font-size:10px;">📅 ${escapeHtml(d)}</span>`).join("")}
      </div>
    </div>` : ""}

    <div class="result-field">
      <div class="result-label">CC Completeness — ${analysis.cc_completeness_score || 0}%</div>
      <div class="score-bar-track"><div class="score-bar-fill" style="width:${analysis.cc_completeness_score || 0}%;background:${scoreColor};"></div></div>
      <div style="margin-top:6px;">${missingHtml}</div>
    </div>

    <div class="result-field">
      <div class="result-label">Routing Suggestions</div>
      ${routingHtml}
    </div>

    ${analysis.routing_status === "Pending" ? `
    <div style="display:flex;gap:8px;margin-top:4px;">
      <button id="modal-approve-btn" data-id="${analysis.email_log_id}" class="btn-primary" style="font-size:11px;padding:8px;">✅ Approve & Forward</button>
    </div>
    <div id="modal-status" style="font-size:11px;text-align:center;margin-top:6px;color:#94a3b8;"></div>` :
            `<div style="text-align:center;font-size:11px;color:#4ade80;padding:8px;">✅ Status: ${analysis.routing_status}</div>`}
  `;

    // Approve button
    const approveBtn = document.getElementById("modal-approve-btn");
    if (approveBtn) {
        approveBtn.addEventListener("click", async () => {
            const statusEl = document.getElementById("modal-status");
            approveBtn.disabled = true;
            approveBtn.textContent = "Processing...";

            const approveRes = await msg("APPROVE_ROUTING", {
                email_id: analysis.email_log_id,
                approved_routing: analysis.routing_suggestions || [],
            });

            if (!approveRes?.success) {
                statusEl.style.color = "#fca5a5";
                statusEl.textContent = "❌ " + (approveRes?.error || "Failed");
                approveBtn.disabled = false;
                approveBtn.textContent = "✅ Approve & Forward";
                return;
            }

            const fwdRes = await msg("FORWARD_EMAIL", { email_id: analysis.email_log_id });
            if (fwdRes?.success) {
                statusEl.style.color = "#4ade80";
                statusEl.textContent = "✅ Email forwarded successfully!";
                approveBtn.textContent = "✅ Forwarded";
                loadEmails();
            } else {
                statusEl.style.color = "#fca5a5";
                statusEl.textContent = "❌ " + (fwdRes?.error || "Forward failed");
                approveBtn.disabled = false;
                approveBtn.textContent = "✅ Approve & Forward";
            }
        });
    }
}

modalClose.addEventListener("click", () => emailModal.classList.add("hidden"));
emailModal.addEventListener("click", (e) => {
    if (e.target === emailModal) emailModal.classList.add("hidden");
});

// ─── Manual Analysis ────────────────────────────────────────────────────────

manualAnalyzeBtn.addEventListener("click", async () => {
    if (!manualSubject.value || !manualSender.value || !manualBody.value) {
        alert("Please fill in Subject, Sender Email, and Body.");
        return;
    }

    manualAnalyzeBtn.textContent = "🤖 Analyzing...";
    manualAnalyzeBtn.disabled = true;
    manualResult.classList.add("hidden");

    const res = await msg("ANALYZE_EMAIL", {
        subject: manualSubject.value.trim(),
        sender_email: manualSender.value.trim(),
        sender_name: "",
        recipients_to: [],
        recipients_cc: [],
        recipients_bcc: [],
        body: manualBody.value.trim(),
    });

    manualAnalyzeBtn.textContent = "🤖 Analyze Email";
    manualAnalyzeBtn.disabled = false;

    if (!res?.success) {
        manualResult.innerHTML = `<div style="color:#fca5a5;">❌ ${res?.error || "Analysis failed"}</div>`;
        manualResult.classList.remove("hidden");
        return;
    }

    const a = res.analysis;
    manualResult.classList.remove("hidden");
    manualResult.innerHTML = `
    <div class="result-field">
      <div class="result-label">Intent & Priority</div>
      <div class="result-value">
        <span style="color:#a5b4fc;font-weight:600;">${INTENT_ICONS[a.intent] || "📧"} ${a.intent}</span>
        &nbsp;·&nbsp;
        <span style="color:#c084fc;">${a.priority}</span>
      </div>
    </div>
    <div class="result-field">
      <div class="result-label">Summary</div>
      <div class="result-value">${escapeHtml(a.ai_summary || "—")}</div>
    </div>
    ${(a.detected_departments || []).length > 0 ? `
    <div class="result-field">
      <div class="result-label">Departments</div>
      <div class="result-value">${a.detected_departments.join(", ")}</div>
    </div>` : ""}
    <div class="result-field">
      <div class="result-label">CC Score</div>
      <div class="result-value">${a.cc_completeness_score}%</div>
    </div>
    <div class="result-field">
      <div class="result-label">Routing Suggestions</div>
      <div class="result-value">${(a.routing_suggestions || []).map(s => `${s.role}`).join(", ") || "—"}</div>
    </div>`;
});

// ─── Utilities ──────────────────────────────────────────────────────────────

function escapeHtml(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// ─── Init ───────────────────────────────────────────────────────────────────

checkAuth();
