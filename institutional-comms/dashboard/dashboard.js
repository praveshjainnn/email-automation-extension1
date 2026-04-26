/**
 * dashboard.js — Mediator Web Dashboard
 * Handles auth, navigation, stats, email table, analysis, hierarchy, audit trail.
 */

const API = "http://localhost:8000";
let authToken = localStorage.getItem("im_token") || null;
let currentUser = JSON.parse(localStorage.getItem("im_user") || "null");
let currentAnalysisId = null;
let intentChartInst = null, priorityChartInst = null, deptChartInst = null;

// ─── API Helper ───────────────────────────────────────────────────────────────
async function api(endpoint, method = "GET", body = null) {
    const headers = { "Content-Type": "application/json" };
    if (authToken) headers["Authorization"] = `Bearer ${authToken}`;
    const opts = { method, headers };
    if (body) opts.body = JSON.stringify(body);
    try {
        const r = await fetch(API + endpoint, opts);
        if (r.status === 401) { doLogout(); return null; }
        return r.ok ? await r.json() : null;
    } catch { return null; }
}

// ─── Auth ─────────────────────────────────────────────────────────────────────
document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("lf-btn");
    const errEl = document.getElementById("login-err");
    const spinner = document.getElementById("lf-spinner");
    document.getElementById("lf-btn-text").textContent = "Signing in...";
    spinner.classList.remove("hidden");
    btn.disabled = true;
    errEl.classList.add("hidden");

    const res = await api("/auth/login", "POST", {
        email: document.getElementById("lf-email").value,
        password: document.getElementById("lf-password").value,
    });

    spinner.classList.add("hidden");
    btn.disabled = false;
    document.getElementById("lf-btn-text").textContent = "Sign In to Dashboard";

    if (res?.access_token) {
        authToken = res.access_token;
        currentUser = res.user;
        localStorage.setItem("im_token", authToken);
        localStorage.setItem("im_user", JSON.stringify(currentUser));
        initApp();
    } else {
        errEl.textContent = "Invalid credentials. Try mediator@institution.edu / mediator123";
        errEl.classList.remove("hidden");
    }
});

function doLogout() {
    localStorage.removeItem("im_token");
    localStorage.removeItem("im_user");
    authToken = null; currentUser = null;
    document.getElementById("app").classList.add("hidden");
    document.getElementById("login-overlay").classList.remove("hidden");
}

document.getElementById("sb-logout").addEventListener("click", doLogout);

// ─── Init ─────────────────────────────────────────────────────────────────────
function initApp() {
    document.getElementById("login-overlay").classList.add("hidden");
    document.getElementById("app").classList.remove("hidden");
    if (currentUser) {
        document.getElementById("sb-uname").textContent = currentUser.name || "Mediator";
        document.getElementById("sb-urole").textContent = currentUser.role || "";
        document.getElementById("sb-avatar").textContent = (currentUser.name || "M")[0].toUpperCase();
        document.getElementById("user-role-display").textContent = currentUser.role;
    }
    checkServerStatus();
    loadDashboard();
    setInterval(checkServerStatus, 15000);
}

async function checkServerStatus() {
    const dot = document.querySelector(".status-dot");
    const txt = document.getElementById("status-text");
    const res = await fetch(API + "/health").catch(() => null);
    if (res?.ok) { dot.classList.remove("red"); txt.textContent = "API Connected"; }
    else { dot.classList.add("red"); txt.textContent = "API Offline"; }
}

// ─── Navigation ───────────────────────────────────────────────────────────────
const PAGE_META = {
    dashboard: { title: "Dashboard", sub: "Overview of communication health" },
    emails: { title: "Email Log", sub: "All analyzed institutional emails" },
    analyze: { title: "Analyze Email", sub: "AI-powered email analysis pipeline" },
    hierarchy: { title: "Hierarchy Management", sub: "Users, roles and routing rules" },
    audit: { title: "Audit Trail", sub: "Immutable log of all system actions" },
};

document.querySelectorAll(".sb-link").forEach(link => {
    link.addEventListener("click", (e) => {
        e.preventDefault();
        const page = link.dataset.page;
        document.querySelectorAll(".sb-link").forEach(l => l.classList.remove("active"));
        document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
        link.classList.add("active");
        document.getElementById("page-" + page).classList.add("active");
        const meta = PAGE_META[page] || {};
        document.getElementById("page-title").textContent = meta.title || page;
        document.getElementById("page-sub").textContent = meta.sub || "";
        if (page === "emails") loadEmails();
        if (page === "hierarchy") loadHierarchy();
        if (page === "audit") loadAudit();
    });
});

document.getElementById("sidebar-toggle").addEventListener("click", () => {
    document.getElementById("sidebar").style.width =
        document.getElementById("sidebar").style.width === "0px" ? "" : "0px";
});

// ─── Dashboard ────────────────────────────────────────────────────────────────

const INTENT_COLORS = {
    "Urgent": "#ef4444", "Action Required": "#f97316", "Approval Required": "#eab308",
    "Compliance": "#a855f7", "Financial": "#3b82f6", "Informational": "#22c55e", "Unknown": "#475569"
};
const INTENT_ICONS = {
    "Urgent": "🚨", "Action Required": "⚡", "Approval Required": "✅",
    "Compliance": "📋", "Financial": "💰", "Informational": "ℹ️", "Unknown": "❓"
};
const ACT_ICONS = {
    "Email Analyzed": "🔍", "Routing Approved": "✅", "Email Forwarded": "📤",
    "Routing Rejected": "❌", "User Login": "🔐", "User Created": "👤", "Hierarchy Updated": "🏛️"
};

async function loadDashboard() {
    const stats = await api("/dashboard/stats");
    if (!stats) return;

    document.getElementById("d-total").textContent = stats.total_emails ?? 0;
    document.getElementById("d-pending").textContent = stats.pending_routing ?? 0;
    document.getElementById("d-forwarded").textContent = stats.forwarded_today ?? 0;
    document.getElementById("d-cc-score").textContent = (stats.avg_cc_score ?? 0) + "%";
    document.getElementById("sb-pending-count").textContent = stats.pending_routing ?? 0;

    buildIntentChart(stats.intent_breakdown || {});
    buildPriorityChart(stats.priority_breakdown || {});
    buildDeptChart(stats.department_breakdown || {});
    buildActivityFeed(stats.recent_activity || []);
}

document.getElementById("refresh-dashboard").addEventListener("click", loadDashboard);

function buildIntentChart(data) {
    const ctx = document.getElementById("intent-chart").getContext("2d");
    if (intentChartInst) intentChartInst.destroy();
    const labels = Object.keys(data), vals = Object.values(data);
    intentChartInst = new Chart(ctx, {
        type: "doughnut",
        data: {
            labels,
            datasets: [{ data: vals, backgroundColor: labels.map(l => INTENT_COLORS[l] || "#6366f1"), borderWidth: 2, borderColor: "#0f1a2e" }]
        },
        options: { plugins: { legend: { position: "bottom", labels: { color: "#94a3b8", font: { size: 10 }, boxWidth: 12, padding: 8 } } }, cutout: "65%" }
    });
}

function buildPriorityChart(data) {
    const ctx = document.getElementById("priority-chart").getContext("2d");
    if (priorityChartInst) priorityChartInst.destroy();
    const colors = { Critical: "#ef4444", High: "#f97316", Medium: "#eab308", Low: "#22c55e" };
    const labels = Object.keys(data), vals = Object.values(data);
    priorityChartInst = new Chart(ctx, {
        type: "doughnut",
        data: {
            labels,
            datasets: [{ data: vals, backgroundColor: labels.map(l => colors[l] || "#6366f1"), borderWidth: 2, borderColor: "#0f1a2e" }]
        },
        options: { plugins: { legend: { position: "bottom", labels: { color: "#94a3b8", font: { size: 10 }, boxWidth: 12, padding: 8 } } }, cutout: "65%" }
    });
}

function buildDeptChart(data) {
    const ctx = document.getElementById("dept-chart").getContext("2d");
    if (deptChartInst) deptChartInst.destroy();
    const labels = Object.keys(data).slice(0, 10), vals = labels.map(k => data[k]);
    deptChartInst = new Chart(ctx, {
        type: "bar",
        data: {
            labels,
            datasets: [{ label: "Emails", data: vals, backgroundColor: "rgba(99,102,241,0.7)", border: "rgba(99,102,241,1)", borderRadius: 5 }]
        },
        options: {
            indexAxis: "y",
            plugins: { legend: { display: false } },
            scales: {
                x: { ticks: { color: "#64748b", font: { size: 10 } }, grid: { color: "rgba(255,255,255,0.04)" } },
                y: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { display: false } }
            }
        }
    });
}

function buildActivityFeed(activities) {
    const feed = document.getElementById("activity-feed");
    if (!activities.length) { feed.innerHTML = `<div style="text-align:center;padding:24px;color:#475569;">No activity yet</div>`; return; }
    feed.innerHTML = activities.map(a => `
    <div class="act-row">
      <div class="act-icon">${ACT_ICONS[a.action] || "📌"}</div>
      <div>
        <div class="act-action">${a.action}</div>
        <div class="act-detail">${a.details ? JSON.stringify(a.details).replace(/[{}"]/g, "").slice(0, 80) : ""}</div>
      </div>
      <div class="act-time">${timeAgo(a.timestamp)}</div>
    </div>`).join("");
}

// ─── Emails ───────────────────────────────────────────────────────────────────

async function loadEmails() {
    const intent = document.getElementById("em-intent").value;
    const status = document.getElementById("em-status").value;
    const priority = document.getElementById("em-priority").value;
    let qs = `?limit=50`;
    if (intent) qs += `&intent=${encodeURIComponent(intent)}`;
    if (status) qs += `&status=${encodeURIComponent(status)}`;
    if (priority) qs += `&priority=${encodeURIComponent(priority)}`;

    const data = await api("/emails/" + qs);
    renderEmailTable(data || []);
}

function renderEmailTable(emails) {
    const tbody = document.getElementById("email-tbody");
    const empty = document.getElementById("email-empty");
    if (!emails.length) { tbody.innerHTML = ""; empty.classList.remove("hidden"); return; }
    empty.classList.add("hidden");

    tbody.innerHTML = emails.map(e => {
        const intentClass = { Urgent: "b-urgent", "Action Required": "b-action", "Approval Required": "b-approval", Compliance: "b-compliance", Financial: "b-financial", Informational: "b-info" }[e.intent] || "b-unknown";
        const statusClass = { Pending: "b-pending", Approved: "b-approved", Forwarded: "b-forwarded" }[e.routing_status] || "b-pending";
        const prioClass = { Critical: "b-critical", High: "b-high", Medium: "b-medium", Low: "b-low" }[e.priority] || "b-medium";
        const scoreClass = (e.cc_completeness_score || 0) >= 80 ? "score-high" : (e.cc_completeness_score || 0) >= 50 ? "score-medium" : "score-low";
        return `<tr>
      <td><div class="subj-cell" title="${esc(e.subject)}">${esc(e.subject)}</div></td>
      <td style="font-size:11px;color:#94a3b8;">${esc(e.sender_email)}</td>
      <td><span style="font-size:11px;color:#818cf8;">${esc(e.sender_role || "—")}</span></td>
      <td><span class="badge ${intentClass}">${e.intent || "?"}</span></td>
      <td><span class="badge ${prioClass}">${e.priority || "?"}</span></td>
      <td class="score-cell ${scoreClass}">${e.cc_completeness_score || 0}%</td>
      <td><span class="badge ${statusClass}">${e.routing_status}</span></td>
      <td style="font-size:11px;color:#64748b;">${timeAgo(e.analyzed_at)}</td>
      <td><button class="btn-view" onclick="openEmailModal(${e.id})">View</button></td>
    </tr>`;
    }).join("");
}

["em-intent", "em-status", "em-priority"].forEach(id => document.getElementById(id).addEventListener("change", loadEmails));
document.getElementById("refresh-emails").addEventListener("click", loadEmails);

// ─── Email Modal ─────────────────────────────────────────────────────────────

async function openEmailModal(id) {
    document.getElementById("email-modal").classList.remove("hidden");
    document.getElementById("modal-body").innerHTML = `<div style="text-align:center;padding:32px;color:#64748b;">Loading...</div>`;
    const e = await api(`/emails/${id}`);
    if (!e) { document.getElementById("modal-body").innerHTML = `<p style="color:#fca5a5;">Failed to load</p>`; return; }

    document.getElementById("modal-subj").textContent = e.subject;
    const scoreColor = (e.cc_completeness_score || 0) >= 80 ? "#22c55e" : (e.cc_completeness_score || 0) >= 50 ? "#eab308" : "#ef4444";
    const routingHtml = (e.routing_suggestions || []).slice(0, 6).map(s => `
    <div class="routing-item"><div style="font-size:20px;">👤</div>
      <div><div class="routing-name">${esc(s.name || s.role)} <span style="font-size:10px;color:#64748b;">(${esc(s.role)})</span></div>
      <div class="routing-reason">${esc(s.reason || "")}</div></div>
    </div>`).join("") || `<div style="color:#475569;font-size:12px;">No suggestions</div>`;
    const missingHtml = (e.missing_recipients || []).map(m => `<div style="font-size:11px;color:#fca5a5;padding:3px 0;">⚠️ ${esc(m.name || m.email)} (${esc(m.role || "")})</div>`).join("") || `<div style="color:#22c55e;font-size:11px;">✓ All required recipients included</div>`;
    const actionsHtml = (e.extracted_actions || []).map(a => `<li>${esc(a)}</li>`).join("") || "<li style='color:#475569;'>None found</li>";
    const deadlinesHtml = (e.extracted_deadlines || []).map(d => `<span class="deadline-chip">📅 ${esc(d)}</span>`).join("") || "";
    const deptsHtml = (e.detected_departments || []).map(d => `<span class="dept-chip">${esc(d)}</span>`).join("") || `<span style="color:#475569;font-size:11px;">None detected</span>`;

    document.getElementById("modal-body").innerHTML = `
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px;">
      <span class="badge b-unknown">From: ${esc(e.sender_name || "")} &lt;${esc(e.sender_email)}&gt;</span>
      <span class="badge b-unknown">${esc(e.sender_role || "Unknown Role")}</span>
      <span class="badge ${{ "Urgent": "b-urgent", "Action Required": "b-action", "Approval Required": "b-approval", "Compliance": "b-compliance", "Financial": "b-financial", "Informational": "b-info" }[e.intent] || "b-unknown"}">${INTENT_ICONS[e.intent] || "📧"} ${e.intent}</span>
      <span class="badge ${{ "Critical": "b-critical", "High": "b-high", "Medium": "b-medium", "Low": "b-low" }[e.priority] || "b-medium"}">${e.priority} Priority</span>
    </div>
    <div class="result-section">
      <div class="rs-label">🤖 AI Summary</div>
      <div class="rs-value">${esc(e.ai_summary || "—")}</div>
    </div>
    <div class="result-section">
      <div class="rs-label">CC Completeness — ${e.cc_completeness_score || 0}%</div>
      <div class="cc-score-row">
        <div class="cc-score-val" style="color:${scoreColor};">${e.cc_completeness_score || 0}%</div>
        <div class="cc-bar-track"><div class="cc-bar-fill" style="width:${e.cc_completeness_score || 0}%;background:${scoreColor};"></div></div>
      </div>
      ${missingHtml}
    </div>
    <div class="result-section"><div class="rs-label">⚡ Action Items</div><ul class="action-list">${actionsHtml}</ul></div>
    ${deadlinesHtml ? `<div class="result-section"><div class="rs-label">📅 Deadlines</div><div class="deadline-chips">${deadlinesHtml}</div></div>` : ""}
    <div class="result-section"><div class="rs-label">🏢 Departments</div><div class="dept-chips">${deptsHtml}</div></div>
    <div class="result-section"><div class="rs-label">🔀 Routing Suggestions</div><div class="routing-list">${routingHtml}</div></div>
    ${e.routing_status === "Pending" ? `
      <div style="display:flex;gap:10px;margin-top:8px;">
        <button class="btn-approve" id="mdb-approve" data-id="${e.email_log_id}">✅ Approve & Forward</button>
        <button class="btn-reject" onclick="document.getElementById('email-modal').classList.add('hidden')">✗ Close</button>
      </div>
      <div id="mdb-status" class="r-status"></div>` :
            `<div style="text-align:center;padding:10px;"><span class="badge b-forwarded">✅ Status: ${e.routing_status}</span></div>`}
  `;

    const approveBtn = document.getElementById("mdb-approve");
    if (approveBtn) {
        approveBtn.addEventListener("click", async () => {
            const statusEl = document.getElementById("mdb-status");
            approveBtn.disabled = true; approveBtn.textContent = "Processing...";
            const ar = await api(`/emails/${e.email_log_id}/approve`, "POST", { approved_routing: e.routing_suggestions || [] });
            if (!ar) { statusEl.textContent = "❌ Approval failed"; approveBtn.disabled = false; approveBtn.textContent = "✅ Approve & Forward"; return; }
            const fr = await api(`/emails/${e.email_log_id}/forward`, "POST");
            if (fr) { statusEl.style.color = "#22c55e"; statusEl.textContent = "✅ Forwarded! Closing..."; setTimeout(() => { document.getElementById("email-modal").classList.add("hidden"); loadEmails(); loadDashboard(); }, 1500); }
            else { statusEl.style.color = "#fca5a5"; statusEl.textContent = "❌ Forward failed"; approveBtn.disabled = false; approveBtn.textContent = "✅ Approve & Forward"; }
        });
    }
}

document.getElementById("modal-close").addEventListener("click", () => document.getElementById("email-modal").classList.add("hidden"));
document.getElementById("email-modal").addEventListener("click", e => { if (e.target === document.getElementById("email-modal")) e.target.classList.add("hidden"); });
window.openEmailModal = openEmailModal;

// ─── Analyze ──────────────────────────────────────────────────────────────────

const SAMPLES = {
    compliance: {
        subject: "NBA Accreditation Documents — Submission Deadline 28 Feb 2025",
        sender_email: "registrar@institution.edu",
        sender_name: "Dr. R. Sharma",
        to: "dean.engineering@institution.edu",
        cc: "",
        body: "Dear Dean,\n\nThis is to inform all departments that NBA accreditation documents must be submitted by 28th February 2025. Required documents include:\n1. Course completion reports for all batches\n2. Faculty qualification certificates\n3. Lab utilization and expenditure records\n4. Student feedback analysis reports\n\nNon-compliance will result in accreditation delays. Kindly ensure all HODs submit their respective department documents within the deadline.\n\nRegards,\nDr. R. Sharma\nRegistrar"
    },
    financial: {
        subject: "Budget Approval Required — CSE Lab Equipment Purchase (Rs. 2,50,000)",
        sender_email: "hod.cse@institution.edu",
        sender_name: "Dr. C. Reddy",
        to: "dean.engineering@institution.edu",
        cc: "",
        body: "Dear Dean,\n\nI am writing to request approval for the purchase of new computer lab equipment for the CSE department.\n\nTotal Cost: Rs. 2,50,000\nVendor: TechPro Solutions\nItems: 20 Workstations with updated specifications\n\nThe current equipment is 6 years old and causing disruptions in practical sessions. Please review and approve the attached purchase order at the earliest.\n\nWith regards,\nDr. C. Reddy\nHOD - Computer Science"
    },
    urgent: {
        subject: "URGENT: Examination Hall Allocation — Paper Leak Concern",
        sender_email: "dean.engineering@institution.edu",
        sender_name: "Prof. A. Kumar",
        to: "hod.cse@institution.edu, hod.ece@institution.edu",
        cc: "",
        body: "Team,\n\nThis is an URGENT communication. There have been reports of a potential examination paper leak for the upcoming semester exams starting tomorrow.\n\nImmediate action required:\n1. All HODs must ensure physical security of exam halls\n2. Faculty must verify student ID before entry\n3. Mobile phones strictly prohibited\n4. Additional invigilators to be arranged by today evening\n\nReply with your readiness status ASAP. This cannot be delayed.\n\nProf. A. Kumar\nDean of Engineering"
    }
};

document.querySelectorAll(".sample-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        const s = SAMPLES[btn.dataset.sample];
        if (!s) return;
        document.getElementById("an-subject").value = s.subject;
        document.getElementById("an-sender").value = s.sender_email;
        document.getElementById("an-sname").value = s.sender_name;
        document.getElementById("an-to").value = s.to;
        document.getElementById("an-cc").value = s.cc;
        document.getElementById("an-body").value = s.body;
    });
});

document.getElementById("analyze-btn").addEventListener("click", async () => {
    const subject = document.getElementById("an-subject").value.trim();
    const sender_email = document.getElementById("an-sender").value.trim();
    const body = document.getElementById("an-body").value.trim();
    if (!subject || !sender_email || !body) { alert("Subject, Sender Email, and Body are required."); return; }

    const btn = document.getElementById("analyze-btn");
    document.getElementById("analyze-btn-text").textContent = "Analyzing...";
    document.getElementById("analyze-spinner").classList.remove("hidden");
    btn.disabled = true;
    document.getElementById("analysis-result-card").classList.add("hidden");

    const toRaw = document.getElementById("an-to").value;
    const ccRaw = document.getElementById("an-cc").value;
    const toList = toRaw.split(",").map(s => s.trim()).filter(Boolean);
    const ccList = ccRaw.split(",").map(s => s.trim()).filter(Boolean);

    const result = await api("/emails/analyze", "POST", {
        subject, sender_email,
        sender_name: document.getElementById("an-sname").value.trim(),
        recipients_to: toList, recipients_cc: ccList, recipients_bcc: [], body
    });

    document.getElementById("analyze-btn-text").textContent = "🤖 Analyze with AI";
    document.getElementById("analyze-spinner").classList.add("hidden");
    btn.disabled = false;

    if (!result) { alert("Analysis failed. Is the backend running?"); return; }
    renderAnalysisResult(result);
});

function renderAnalysisResult(r) {
    currentAnalysisId = r.email_log_id;
    const card = document.getElementById("analysis-result-card");
    card.classList.remove("hidden");
    const intentClass = { "Urgent": "b-urgent", "Action Required": "b-action", "Approval Required": "b-approval", "Compliance": "b-compliance", "Financial": "b-financial", "Informational": "b-info" }[r.intent] || "b-unknown";
    const prioClass = { "Critical": "b-critical", "High": "b-high", "Medium": "b-medium", "Low": "b-low" }[r.priority] || "b-medium";
    document.getElementById("r-badges").innerHTML = `
    <span class="badge ${intentClass}">${INTENT_ICONS[r.intent] || "📧"} ${r.intent}</span>
    <span class="badge ${prioClass}">${r.priority} Priority</span>
    <span class="badge b-unknown">Score: ${r.cc_completeness_score}%</span>`;
    document.getElementById("r-summary").textContent = r.ai_summary || "—";
    const sc = r.cc_completeness_score || 0;
    const scoreColor = sc >= 80 ? "#22c55e" : sc >= 50 ? "#eab308" : "#ef4444";
    document.getElementById("r-cc-score").textContent = sc + "%";
    document.getElementById("r-cc-score").style.color = scoreColor;
    document.getElementById("r-cc-bar").style.width = sc + "%";
    document.getElementById("r-cc-bar").style.background = scoreColor;
    const missing = (r.missing_recipients || []);
    document.getElementById("r-missing").innerHTML = missing.length ? missing.map(m => `<div style="font-size:11px;color:#fca5a5;padding:2px 0;">⚠️ ${esc(m.name || m.email)} (${esc(m.role || "")})</div>`).join("") : `<div style="font-size:11px;color:#22c55e;margin-top:6px;">✓ All required recipients included</div>`;
    const actions = r.extracted_actions || [];
    document.getElementById("r-actions-section").classList.toggle("hidden", !actions.length);
    document.getElementById("r-actions").innerHTML = actions.map(a => `<li>${esc(a)}</li>`).join("");
    const deadlines = r.extracted_deadlines || [];
    document.getElementById("r-deadlines-section").classList.toggle("hidden", !deadlines.length);
    document.getElementById("r-deadlines").innerHTML = deadlines.map(d => `<span class="deadline-chip">📅 ${esc(d)}</span>`).join("");
    const depts = r.detected_departments || [];
    document.getElementById("r-depts-section").classList.toggle("hidden", !depts.length);
    document.getElementById("r-depts").innerHTML = depts.map(d => `<span class="dept-chip">${esc(d)}</span>`).join("");
    document.getElementById("r-routing").innerHTML = (r.routing_suggestions || []).slice(0, 6).map(s => `
    <div class="routing-item"><div style="font-size:18px;">👤</div>
      <div><div class="routing-name">${esc(s.name || s.role)} <span style="font-size:10px;color:#64748b;">(${esc(s.role)})</span></div>
      <div class="routing-reason">${esc(s.reason || "")}</div></div>
    </div>`).join("") || `<div style="color:#475569;font-size:12px;">No suggestions generated</div>`;
    document.getElementById("r-status-msg").textContent = "";
    document.getElementById("r-approve-btn").disabled = false;
    document.getElementById("r-approve-btn").textContent = "✅ Approve & Forward";
}

document.getElementById("r-approve-btn").addEventListener("click", async () => {
    if (!currentAnalysisId) return;
    const btn = document.getElementById("r-approve-btn");
    const statusEl = document.getElementById("r-status-msg");
    btn.disabled = true; btn.textContent = "Approving...";
    const rSuggs = (await api(`/emails/${currentAnalysisId}`))?.routing_suggestions || [];
    const ar = await api(`/emails/${currentAnalysisId}/approve`, "POST", { approved_routing: rSuggs });
    if (!ar) { statusEl.style.color = "#fca5a5"; statusEl.textContent = "❌ Approval failed"; btn.disabled = false; btn.textContent = "✅ Approve & Forward"; return; }
    const fr = await api(`/emails/${currentAnalysisId}/forward`, "POST");
    if (fr) { statusEl.style.color = "#22c55e"; statusEl.textContent = `✅ Forwarded to ${(fr.forwarded_to || []).join(", ") || "recipients"}`; btn.textContent = "✅ Forwarded"; loadDashboard(); }
    else { statusEl.style.color = "#fca5a5"; statusEl.textContent = "❌ Forward failed"; btn.disabled = false; btn.textContent = "✅ Approve & Forward"; }
});

document.getElementById("r-reject-btn").addEventListener("click", () => { document.getElementById("analysis-result-card").classList.add("hidden"); });

// ─── Hierarchy ────────────────────────────────────────────────────────────────

async function loadHierarchy() {
    const [users, rules] = await Promise.all([api("/hierarchy/users"), api("/hierarchy/routing-rules")]);
    const ulEl = document.getElementById("users-list");
    ulEl.innerHTML = (users || []).map(u => `
    <div class="user-row">
      <div class="user-av">${(u.name || "U")[0]}</div>
      <div><div class="user-name">${esc(u.name)}</div><div class="user-email">${esc(u.email)}</div></div>
      <span class="user-role-badge ${u.is_mediator ? 'mediator-badge' : ''}">${esc(u.role)}${u.is_mediator ? " 🛡️" : ""}</span>
    </div>`).join("") || `<div style="padding:20px;text-align:center;color:#475569;">No users found</div>`;
    const rlEl = document.getElementById("rules-list");
    rlEl.innerHTML = (rules || []).map(r => `
    <div class="rule-row">
      <div class="rule-name">${esc(r.name)}</div>
      <div class="rule-meta">${esc(r.from_role)} <span class="rule-arrow">→</span> ${esc(r.to_role)}
        ${r.intent_filter ? `· <span style="color:#818cf8;">${esc(r.intent_filter)}</span>` : ""}</div>
    </div>`).join("") || `<div style="padding:20px;text-align:center;color:#475569;">No routing rules</div>`;
}

document.getElementById("add-user-btn").addEventListener("click", () => alert("Use the API at http://localhost:8000/docs to add users via POST /hierarchy/users"));

// ─── Audit ────────────────────────────────────────────────────────────────────

async function loadAudit() {
    const action = document.getElementById("audit-action-filter").value;
    let qs = "?limit=100";
    if (action) qs += `&action=${encodeURIComponent(action)}`;
    const logs = await api("/audit/" + qs);
    const tbody = document.getElementById("audit-tbody");
    tbody.innerHTML = (logs || []).map(l => `<tr>
    <td style="font-size:11px;color:#64748b;white-space:nowrap;">${l.timestamp ? new Date(l.timestamp).toLocaleString() : "—"}</td>
    <td><span class="badge b-unknown">${esc(l.action)}</span></td>
    <td style="font-size:11px;">${l.actor ? esc(l.actor.name || l.actor.email) : "System"}</td>
    <td style="font-size:11px;color:#94a3b8;">${l.details ? JSON.stringify(l.details).slice(0, 120) : "—"}</td>
  </tr>`).join("") || `<tr><td colspan="4" style="text-align:center;padding:24px;color:#475569;">No audit logs</td></tr>`;
}

document.getElementById("audit-action-filter").addEventListener("change", loadAudit);
document.getElementById("refresh-audit").addEventListener("click", loadAudit);

// ─── Search ───────────────────────────────────────────────────────────────────

document.getElementById("search-box").addEventListener("keyup", (e) => {
    if (e.key === "Enter") {
        const q = e.target.value.trim();
        if (q) {
            document.querySelector('[data-page="emails"]').click();
            loadEmails();
        }
    }
});

// ─── Utils ────────────────────────────────────────────────────────────────────

function esc(s) { return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
function timeAgo(d) {
    if (!d) return "";
    const diff = (Date.now() - new Date(d)) / 1000;
    if (diff < 60) return "just now";
    if (diff < 3600) return Math.floor(diff / 60) + "m ago";
    if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
    return Math.floor(diff / 86400) + "d ago";
}

// ─── Boot ─────────────────────────────────────────────────────────────────────
if (authToken) initApp();
