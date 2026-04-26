/**
 * Content Script — Injected into Gmail pages
 * Monitors email viewing events, extracts email data,
 * and communicates with the background service worker.
 */

(function () {
    "use strict";

    let lastAnalyzedUrl = "";
    let analysisPanel = null;
    let isAnalyzing = false;

    // ─── Gmail Page Monitor ────────────────────────────────────────────────────

    function observeGmailNavigation() {
        // Gmail uses dynamic navigation — watch for URL changes
        let currentUrl = location.href;

        setInterval(() => {
            if (location.href !== currentUrl) {
                currentUrl = location.href;
                onUrlChange(currentUrl);
            }
        }, 800);

        // Also watch for email open events via DOM mutations
        const observer = new MutationObserver(() => {
            const emailView = document.querySelector('[data-message-id]') ||
                document.querySelector('.adn.ads') ||
                document.querySelector('[role="main"] .h7');
            if (emailView && location.href !== lastAnalyzedUrl) {
                setTimeout(() => extractAndAnalyzeEmail(), 1500);
            }
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true,
        });
    }

    function onUrlChange(url) {
        // Gmail email view URLs contain #inbox/ or #sent/ followed by message ID
        if (url.includes("#") && !url.endsWith("#inbox") && url !== lastAnalyzedUrl) {
            setTimeout(() => extractAndAnalyzeEmail(), 2000);
        }
    }

    // ─── Email Data Extraction ─────────────────────────────────────────────────

    function extractEmailData() {
        try {
            // Subject
            const subjectEl = document.querySelector('h2[data-thread-perm-id], .hP');
            const subject = subjectEl?.innerText?.trim() || "(No Subject)";

            // Sender
            const senderEl = document.querySelector('.gD[email], span[email].g2');
            const senderEmail = senderEl?.getAttribute("email") || "";
            const senderName = senderEl?.getAttribute("name") || senderEl?.innerText?.trim() || "";

            // Recipients — "To" field
            const toEls = document.querySelectorAll('.g2[email]');
            const toEmails = Array.from(toEls).map((el) => el.getAttribute("email")).filter(Boolean);

            // CC field
            const ccSection = document.querySelector('.aef:has(.g3), [aria-label="Cc:"]');
            const ccEls = ccSection ? ccSection.querySelectorAll('[email]') : [];
            const ccEmails = Array.from(ccEls).map((el) => el.getAttribute("email")).filter(Boolean);

            // Email body
            const bodyEl = document.querySelector('.a3s.aiL, .a3s, [dir="ltr"].ii.gt div');
            const body = bodyEl?.innerText?.trim() || "";

            // Try to get Gmail Message ID from URL
            const urlMatch = location.href.match(/#[^/]+\/([a-zA-Z0-9]+)$/);
            const gmailMessageId = urlMatch ? urlMatch[1] : null;

            if (!senderEmail || !body) return null;

            return {
                gmail_message_id: gmailMessageId,
                subject,
                sender_email: senderEmail,
                sender_name: senderName,
                recipients_to: toEmails,
                recipients_cc: ccEmails,
                recipients_bcc: [],
                body: body.substring(0, 5000), // Limit for API
                received_at: new Date().toISOString(),
            };
        } catch (error) {
            console.error("[InstituteMail] Extraction error:", error);
            return null;
        }
    }

    // ─── Analysis Trigger ──────────────────────────────────────────────────────

    async function extractAndAnalyzeEmail() {
        if (isAnalyzing || location.href === lastAnalyzedUrl) return;

        const emailData = extractEmailData();
        if (!emailData || !emailData.sender_email) return;

        isAnalyzing = true;
        lastAnalyzedUrl = location.href;

        // Show loading panel
        showAnalysisPanel({ loading: true, subject: emailData.subject });

        try {
            const response = await chrome.runtime.sendMessage({
                type: "ANALYZE_EMAIL",
                payload: emailData,
            });

            if (response?.success) {
                showAnalysisPanel({ loading: false, analysis: response.analysis });
            } else {
                showAnalysisPanel({
                    loading: false,
                    error: response?.error || "Analysis failed. Is the backend running?",
                });
            }
        } catch (err) {
            showAnalysisPanel({ loading: false, error: "Extension error: " + err.message });
        } finally {
            isAnalyzing = false;
        }
    }

    // ─── Analysis Panel UI ────────────────────────────────────────────────────

    function showAnalysisPanel({ loading, analysis, error, subject }) {
        removeExistingPanel();

        const panel = document.createElement("div");
        panel.id = "institutemail-panel";
        panel.style.cssText = `
      position: fixed;
      right: 20px;
      top: 80px;
      width: 360px;
      max-height: 85vh;
      background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
      border: 1px solid rgba(99,102,241,0.3);
      border-radius: 16px;
      box-shadow: 0 25px 50px rgba(0,0,0,0.7), 0 0 0 1px rgba(255,255,255,0.05);
      font-family: 'Inter', -apple-system, sans-serif;
      z-index: 99999;
      overflow: hidden;
      backdrop-filter: blur(20px);
      transition: all 0.3s ease;
      color: #e2e8f0;
    `;

        if (loading) {
            panel.innerHTML = `
        <div style="padding:20px;">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:12px;">
            <div style="width:32px;height:32px;background:linear-gradient(135deg,#6366f1,#8b5cf6);border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:16px;">🏛️</div>
            <div>
              <div style="font-weight:700;font-size:13px;color:#e2e8f0;">InstituteMail Mediator</div>
              <div style="font-size:11px;color:#94a3b8;">AI Analysis</div>
            </div>
            <button onclick="document.getElementById('institutemail-panel').remove()" style="margin-left:auto;background:none;border:none;color:#64748b;cursor:pointer;font-size:18px;">×</button>
          </div>
          <div style="text-align:center;padding:20px;">
            <div style="font-size:28px;margin-bottom:10px;">🤖</div>
            <div style="color:#94a3b8;font-size:13px;">Analyzing with AI...</div>
            <div style="margin-top:12px;height:3px;background:#1e293b;border-radius:99px;overflow:hidden;">
              <div style="height:100%;width:60%;background:linear-gradient(90deg,#6366f1,#8b5cf6);border-radius:99px;animation:slide 1.5s ease-in-out infinite;"></div>
            </div>
          </div>
        </div>
        <style>@keyframes slide{0%{transform:translateX(-100%)}100%{transform:translateX(300%)}}</style>
      `;
        } else if (error) {
            panel.innerHTML = `
        <div style="padding:20px;">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:16px;">
            <div style="width:32px;height:32px;background:linear-gradient(135deg,#6366f1,#8b5cf6);border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:16px;">🏛️</div>
            <div style="font-weight:700;font-size:13px;">InstituteMail Mediator</div>
            <button onclick="document.getElementById('institutemail-panel').remove()" style="margin-left:auto;background:none;border:none;color:#64748b;cursor:pointer;font-size:18px;">×</button>
          </div>
          <div style="background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);border-radius:10px;padding:12px;color:#fca5a5;font-size:12px;">
            ⚠️ ${error}
          </div>
          <div style="margin-top:10px;font-size:11px;color:#64748b;text-align:center;">Make sure backend is running on localhost:8000 and you are logged in.</div>
        </div>
      `;
        } else if (analysis) {
            const priorityColors = {
                Critical: "#ef4444", High: "#f97316", Medium: "#eab308", Low: "#22c55e"
            };
            const intentIcons = {
                "Urgent": "🚨", "Action Required": "⚡", "Approval Required": "✅",
                "Compliance": "📋", "Financial": "💰", "Informational": "ℹ️", "Unknown": "❓"
            };
            const scoreColor = analysis.cc_completeness_score >= 80 ? "#22c55e" :
                analysis.cc_completeness_score >= 50 ? "#eab308" : "#ef4444";

            const actionsHtml = (analysis.extracted_actions || []).slice(0, 3)
                .map(a => `<li style="padding:4px 0;border-bottom:1px solid rgba(255,255,255,0.05);">${a}</li>`).join("") ||
                '<li style="color:#64748b;">No action items found</li>';

            const missingHtml = (analysis.missing_recipients || []).slice(0, 3)
                .map(m => `<div style="display:flex;align-items:center;gap:6px;padding:3px 0;font-size:11px;color:#fca5a5;">
          ⚠️ <span>${m.name || m.email} (${m.role})</span></div>`).join("") || "";

            const suggestionsHtml = (analysis.routing_suggestions || []).slice(0, 4)
                .map((s, i) => `
          <label style="display:flex;align-items:flex-start;gap:8px;padding:6px;background:rgba(255,255,255,0.03);border-radius:6px;margin:3px 0;cursor:pointer;">
            <input type="checkbox" data-idx="${i}" checked style="margin-top:2px;accent-color:#6366f1;">
            <div>
              <div style="font-size:12px;font-weight:600;color:#c7d2fe;">${s.name || s.role}</div>
              <div style="font-size:10px;color:#64748b;">${s.reason}</div>
            </div>
          </label>`).join("");

            panel.innerHTML = `
        <div style="background:linear-gradient(135deg,rgba(99,102,241,0.15),rgba(139,92,246,0.1));padding:14px 16px;border-bottom:1px solid rgba(255,255,255,0.06);">
          <div style="display:flex;align-items:center;gap:10px;">
            <div style="width:32px;height:32px;background:linear-gradient(135deg,#6366f1,#8b5cf6);border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:16px;">🏛️</div>
            <div>
              <div style="font-weight:700;font-size:13px;color:#e2e8f0;">InstituteMail Mediator</div>
              <div style="font-size:10px;color:#94a3b8;">AI Analysis Complete</div>
            </div>
            <button id="im-close-btn" style="margin-left:auto;background:none;border:none;color:#64748b;cursor:pointer;font-size:20px;line-height:1;">×</button>
          </div>
        </div>

        <div style="padding:14px 16px;overflow-y:auto;max-height:calc(85vh - 120px);scrollbar-width:thin;scrollbar-color:#334155 transparent;">

          <!-- Intent & Priority Badges -->
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px;">
            <span style="background:rgba(99,102,241,0.2);color:#a5b4fc;border:1px solid rgba(99,102,241,0.3);padding:3px 10px;border-radius:99px;font-size:11px;font-weight:600;">
              ${intentIcons[analysis.intent] || "📧"} ${analysis.intent}
            </span>
            <span style="background:rgba(0,0,0,0.3);color:${priorityColors[analysis.priority] || "#eab308"};border:1px solid ${priorityColors[analysis.priority] || "#eab308"}40;padding:3px 10px;border-radius:99px;font-size:11px;font-weight:600;">
              ${analysis.priority} Priority
            </span>
          </div>

          <!-- CC Score -->
          <div style="background:rgba(255,255,255,0.04);border-radius:10px;padding:10px 12px;margin-bottom:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <span style="font-size:11px;color:#94a3b8;font-weight:600;">CC Completeness</span>
              <span style="font-size:14px;font-weight:700;color:${scoreColor};">${analysis.cc_completeness_score}%</span>
            </div>
            <div style="height:5px;background:rgba(255,255,255,0.08);border-radius:99px;">
              <div style="height:100%;width:${analysis.cc_completeness_score}%;background:${scoreColor};border-radius:99px;transition:width 0.5s;"></div>
            </div>
            ${missingHtml ? `<div style="margin-top:8px;">${missingHtml}</div>` : ""}
          </div>

          <!-- AI Summary -->
          <div style="margin-bottom:12px;">
            <div style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:6px;">🤖 AI Summary</div>
            <div style="font-size:12px;color:#cbd5e1;line-height:1.6;background:rgba(255,255,255,0.03);padding:10px;border-radius:8px;border-left:2px solid #6366f1;">
              ${analysis.ai_summary || "No summary available."}
            </div>
          </div>

          <!-- Action Items -->
          <div style="margin-bottom:12px;">
            <div style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:6px;">⚡ Action Items</div>
            <ul style="margin:0;padding:0 0 0 16px;font-size:11px;color:#cbd5e1;line-height:1.7;">
              ${actionsHtml}
            </ul>
          </div>

          <!-- Departments -->
          ${(analysis.detected_departments || []).length > 0 ? `
          <div style="margin-bottom:12px;">
            <div style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:6px;">🏢 Departments</div>
            <div style="display:flex;flex-wrap:wrap;gap:5px;">
              ${analysis.detected_departments.map(d => `<span style="background:rgba(16,185,129,0.15);color:#6ee7b7;border:1px solid rgba(16,185,129,0.2);padding:2px 8px;border-radius:99px;font-size:10px;">${d}</span>`).join("")}
            </div>
          </div>` : ""}

          <!-- Routing Suggestions -->
          <div style="margin-bottom:14px;">
            <div style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:8px;">🔀 Routing Suggestions</div>
            <div id="im-routing-list">
              ${suggestionsHtml || '<div style="color:#64748b;font-size:12px;">No routing suggestions available.</div>'}
            </div>
          </div>

          <!-- Action Buttons -->
          <div style="display:flex;gap:8px;">
            <button id="im-approve-btn" data-id="${analysis.email_log_id}" style="flex:1;background:linear-gradient(135deg,#6366f1,#8b5cf6);color:white;border:none;border-radius:8px;padding:9px;font-size:12px;font-weight:600;cursor:pointer;transition:opacity 0.2s;">
              ✅ Approve & Forward
            </button>
            <button id="im-reject-btn" style="background:rgba(239,68,68,0.15);color:#fca5a5;border:1px solid rgba(239,68,68,0.2);border-radius:8px;padding:9px 12px;font-size:12px;cursor:pointer;">
              ✗
            </button>
          </div>

          <div id="im-status-msg" style="margin-top:8px;font-size:11px;text-align:center;color:#94a3b8;"></div>
        </div>
      `;

            // Attach event listeners after render
            setTimeout(() => {
                panel.querySelector("#im-close-btn")?.addEventListener("click", removeExistingPanel);
                panel.querySelector("#im-approve-btn")?.addEventListener("click", () => handleApprove(analysis, panel));
                panel.querySelector("#im-reject-btn")?.addEventListener("click", removeExistingPanel);
            }, 50);
        }

        document.body.appendChild(panel);
        analysisPanel = panel;

        // Draggable
        makeDraggable(panel);
    }

    function removeExistingPanel() {
        const existing = document.getElementById("institutemail-panel");
        if (existing) existing.remove();
        analysisPanel = null;
    }

    // ─── Approve & Forward ─────────────────────────────────────────────────────

    async function handleApprove(analysis, panel) {
        const checkboxes = panel.querySelectorAll("#im-routing-list input[type=checkbox]:checked");
        const selectedIndices = Array.from(checkboxes).map(cb => parseInt(cb.dataset.idx));
        const selected = (analysis.routing_suggestions || []).filter((_, i) => selectedIndices.includes(i));

        const statusEl = panel.querySelector("#im-status-msg");
        const btn = panel.querySelector("#im-approve-btn");
        btn.textContent = "Approving...";
        btn.disabled = true;

        // 1. Approve routing
        const approveRes = await chrome.runtime.sendMessage({
            type: "APPROVE_ROUTING",
            payload: { email_id: analysis.email_log_id, approved_routing: selected },
        });

        if (!approveRes?.success) {
            statusEl.style.color = "#fca5a5";
            statusEl.textContent = "❌ " + (approveRes?.error || "Approval failed");
            btn.disabled = false;
            btn.textContent = "✅ Approve & Forward";
            return;
        }

        // 2. Forward email
        const forwardRes = await chrome.runtime.sendMessage({
            type: "FORWARD_EMAIL",
            payload: { email_id: analysis.email_log_id },
        });

        if (forwardRes?.success) {
            statusEl.style.color = "#6ee7b7";
            statusEl.textContent = "✅ Email forwarded successfully!";
            btn.textContent = "✅ Forwarded";
        } else {
            statusEl.style.color = "#fca5a5";
            statusEl.textContent = "❌ " + (forwardRes?.error || "Forward failed");
            btn.disabled = false;
            btn.textContent = "✅ Approve & Forward";
        }
    }

    // ─── Drag Support ──────────────────────────────────────────────────────────

    function makeDraggable(el) {
        let isDragging = false, startX, startY, startRight, startTop;

        el.addEventListener("mousedown", (e) => {
            if (e.target.tagName === "BUTTON" || e.target.tagName === "INPUT") return;
            isDragging = true;
            startX = e.clientX;
            startY = e.clientY;
            startRight = parseInt(el.style.right) || 20;
            startTop = parseInt(el.style.top) || 80;
            el.style.cursor = "grabbing";
        });

        document.addEventListener("mousemove", (e) => {
            if (!isDragging) return;
            const dx = e.clientX - startX;
            const dy = e.clientY - startY;
            el.style.right = (startRight - dx) + "px";
            el.style.top = (startTop + dy) + "px";
        });

        document.addEventListener("mouseup", () => {
            isDragging = false;
            if (el) el.style.cursor = "default";
        });
    }

    // ─── Init ───────────────────────────────────────────────────────────────────

    console.log("[InstituteMail] Content script loaded on Gmail.");
    observeGmailNavigation();

    // Expose manual trigger for testing
    window.instituteMailAnalyze = extractAndAnalyzeEmail;
})();
