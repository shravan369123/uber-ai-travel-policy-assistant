document.addEventListener("DOMContentLoaded", () => {
    const appShell = document.querySelector(".app-shell");
    const empInput = document.getElementById("employeeIdInput");
    const lookupEmpBtn = document.getElementById("lookupEmpBtn");
    const empProfileCard = document.getElementById("empProfileCard");
    const categoryFilter = document.getElementById("categoryFilter");
    const chatContainer = document.getElementById("chatContainer");
    const welcomeHero = document.getElementById("welcomeHero");
    const askForm = document.getElementById("askForm");
    const questionInput = document.getElementById("questionInput");
    const loadingIndicator = document.getElementById("loadingIndicator");
    const errorBanner = document.getElementById("errorBanner");
    const apiStatusBadge = document.getElementById("apiStatusBadge");

    const toolTraceList = document.getElementById("toolTraceList");
    const chunkList = document.getElementById("chunkList");
    const memoryPreview = document.getElementById("memoryPreview");
    const memoryCount = document.getElementById("memoryCount");

    const policyModal = document.getElementById("policyModal");
    const modalBody = document.getElementById("modalBody");
    const modalTitle = document.getElementById("modalTitle");

    let cachedPolicies = [];

    // 1. Check Backend Health
    async function checkHealth() {
        try {
            const res = await fetch("/health");
            const data = await res.json();
            document.getElementById("healthDot").className = "dot online";
            document.getElementById("healthText").textContent =
                `${data.llm_provider.toUpperCase()} • ${data.indexed_chunks} Vector Chunks`;
        } catch {
            document.getElementById("healthDot").className = "dot";
            document.getElementById("healthText").textContent = "Backend Offline";
        }
    }
    checkHealth();

    // 2. Load Policy Documents Cache for Source Expansion
    async function fetchPolicies() {
        if (cachedPolicies.length) return cachedPolicies;
        const res = await fetch("/policies");
        const data = await res.json();
        cachedPolicies = data.policies || [];
        return cachedPolicies;
    }

    async function openPolicyModal(targetFilename = "") {
        const policies = await fetchPolicies();
        modalBody.innerHTML = "";
        const filtered = targetFilename
            ? policies.filter((p) => p.filename.toLowerCase() === targetFilename.toLowerCase())
            : policies;

        modalTitle.textContent = targetFilename
            ? `Policy Source: ${targetFilename}`
            : "Company Travel Policy Knowledge Base";

        if (!filtered.length) {
            modalBody.innerHTML = `<p>No policy files found in <code>data/company_policy/</code>.</p>`;
        } else {
            filtered.forEach((doc) => {
                const div = document.createElement("div");
                div.className = "policy-doc-block";
                div.innerHTML = `<h4>${escapeHtml(doc.filename)} (${escapeHtml(doc.metadata.country)})</h4><pre>${escapeHtml(doc.content)}</pre>`;
                modalBody.appendChild(div);
            });
        }
        policyModal.classList.remove("hidden");
    }

    document.getElementById("viewPoliciesBtn").addEventListener("click", () => openPolicyModal());
    document.getElementById("closeModalBtn").addEventListener("click", () => policyModal.classList.add("hidden"));

    // 3. Employee Live Profile Lookup
    async function verifyEmployee() {
        const empId = empInput.value.trim();
        if (!empId) {
            empProfileCard.innerHTML = "No active Employee ID selected (General Policy Mode).";
            return;
        }
        try {
            const res = await fetch(`/employee/${encodeURIComponent(empId)}`);
            const data = await res.json();
            if (!data.found) {
                empProfileCard.innerHTML = `<span class="emp-badge-no">✖ ${escapeHtml(data.error || "Unknown Employee")}</span>`;
            } else {
                const cls = data.eligible ? "emp-badge-ok" : "emp-badge-no";
                empProfileCard.innerHTML = `
          <div class="${cls}">● ${escapeHtml(data.status)}</div>
          <div><strong>ID:</strong> ${escapeHtml(data.employee_id)} • <strong>Country:</strong> ${escapeHtml(data.country)}</div>
          <div><strong>Role:</strong> ${escapeHtml(data.employee_type)} (${escapeHtml(data.department)})</div>
        `;
            }
        } catch {
            empProfileCard.innerHTML = `<span class="emp-badge-no">Unable to verify employee profile.</span>`;
        }
    }

    lookupEmpBtn.addEventListener("click", verifyEmployee);
    empInput.addEventListener("change", verifyEmployee);

    // 4. Theme & Drawer Toggles
    document.getElementById("themeToggleBtn").addEventListener("click", () => {
        const html = document.documentElement;
        html.dataset.theme = html.dataset.theme === "dark" ? "light" : "dark";
    });

    document.getElementById("toggleInspectorBtn").addEventListener("click", () => {
        appShell.classList.toggle("inspector-collapsed");
    });

    // 5. Scenario Quick Chips
    document.querySelectorAll(".scenario-chip").forEach((btn) => {
        btn.addEventListener("click", () => {
            empInput.value = btn.dataset.emp || "";
            verifyEmployee();
            questionInput.value = btn.dataset.q || "";
            askForm.requestSubmit();
        });
    });

    // 6. Clear Conversation Memory
    document.getElementById("clearChatBtn").addEventListener("click", async () => {
        await fetch("/clear", { method: "POST" });
        chatContainer.innerHTML = "";
        chatContainer.appendChild(welcomeHero);
        welcomeHero.classList.remove("hidden");
        toolTraceList.innerHTML = "No tools executed in current turn.";
        chunkList.innerHTML = "Submit a query to inspect vector similarity scores.";
        memoryPreview.innerHTML = "Session memory is empty.";
        memoryCount.textContent = "0";
        apiStatusBadge.textContent = "Memory Cleared";
    });

    // 7. Ask Assistant Submission
    askForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const question = questionInput.value.trim();
        const employee_id = empInput.value.trim();
        const category_filter = categoryFilter.value;

        errorBanner.classList.add("hidden");
        if (!question) {
            showError("Please type a travel policy or validation question.");
            return;
        }

        welcomeHero.classList.add("hidden");
        appendUserMessage(question, employee_id);
        questionInput.value = "";
        loadingIndicator.classList.remove("hidden");
        apiStatusBadge.textContent = "Processing...";

        try {
            const res = await fetch("/ask", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question, employee_id, category_filter }),
            });
            const data = await res.json();
            loadingIndicator.classList.add("hidden");

            if (!res.ok || !data.success) {
                apiStatusBadge.textContent = "Error";
                showError(data.error || "Unable to complete request.");
                return;
            }

            apiStatusBadge.textContent = "200 OK";
            appendAssistantMessage(data.answer, data.sources || [], data.tools_used || []);
            renderTelemetry(data.tools_used || [], data.retrieved_chunks || [], data.history || []);
        } catch (err) {
            loadingIndicator.classList.add("hidden");
            apiStatusBadge.textContent = "Network Error";
            showError("Could not connect to Flask server. Check terminal logs.");
        }
    });

    function appendUserMessage(text, empId) {
        const row = document.createElement("div");
        row.className = "msg-row user";
        const tag = empId ? `[${empId}] ` : "";
        row.innerHTML = `<div class="msg-bubble">${escapeHtml(tag + text)}</div>`;
        chatContainer.appendChild(row);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function appendAssistantMessage(answer, sources, toolsUsed) {
        const row = document.createElement("div");
        row.className = "msg-row assistant";

        const bubble = document.createElement("div");
        bubble.className = "msg-bubble";
        bubble.innerHTML = formatBasicMarkdown(answer);
        row.appendChild(bubble);

        const meta = document.createElement("div");
        meta.className = "msg-meta-bar";

        sources.forEach((src) => {
            const pill = document.createElement("button");
            pill.className = "source-pill";
            pill.textContent = `📄 ${src}`;
            pill.title = "Click to expand full source policy";
            pill.addEventListener("click", () => openPolicyModal(src));
            meta.appendChild(pill);
        });

        const uniqueTools = [...new Set(toolsUsed.map((t) => t.tool))];
        uniqueTools.forEach((tName) => {
            const tPill = document.createElement("span");
            tPill.className = "tool-pill";
            tPill.textContent = `⚙ ${tName}`;
            meta.appendChild(tPill);
        });

        // Helpful Feedback Buttons
        const upBtn = document.createElement("button");
        upBtn.className = "feedback-btn";
        upBtn.textContent = "👍 Helpful";
        upBtn.onclick = () => upBtn.classList.toggle("active");
        meta.appendChild(upBtn);

        row.appendChild(meta);
        chatContainer.appendChild(row);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function renderTelemetry(tools, chunks, history) {
        // Tools
        if (!tools.length) {
            toolTraceList.innerHTML = `<div class="telemetry-empty">Direct response (no external tool invoked).</div>`;
        } else {
            toolTraceList.innerHTML = tools
                .map(
                    (t) => `
          <div class="telemetry-card">
            <div class="telemetry-card-head"><span>⚙ ${escapeHtml(t.tool)}</span></div>
            <div class="telemetry-snippet">${escapeHtml(t.output)}</div>
          </div>`
                )
                .join("");
        }

        // Chunks + Relevance Score Bar
        if (!chunks.length) {
            chunkList.innerHTML = `<div class="telemetry-empty">No high-relevance policy chunks matched.</div>`;
        } else {
            chunkList.innerHTML = chunks
                .map((c) => {
                    const pct = Math.max(0, Math.min(100, Math.round(c.score * 100)));
                    return `
            <div class="telemetry-card">
              <div class="telemetry-card-head">
                <span>${escapeHtml(c.source)}</span>
                <span>${pct}% Match</span>
              </div>
              <div class="score-bar-track"><div class="score-bar-fill" style="width:${pct}%"></div></div>
              <div class="telemetry-snippet">${escapeHtml(c.content)}</div>
            </div>`;
                })
                .join("");
        }

        // Memory Turns
        memoryCount.textContent = String(history.length);
        if (!history.length) {
            memoryPreview.innerHTML = `<div class="telemetry-empty">Session memory is empty.</div>`;
        } else {
            memoryPreview.innerHTML = history
                .slice(-4)
                .map(
                    (h, idx) => `
          <div class="telemetry-card">
            <div><strong>Q:</strong> ${escapeHtml(h.user)}</div>
            <div class="telemetry-snippet"><strong>A:</strong> ${escapeHtml(h.assistant.slice(0, 110))}...</div>
          </div>`
                )
                .join("");
        }
    }

    function showError(msg) {
        errorBanner.textContent = msg;
        errorBanner.classList.remove("hidden");
    }

    function escapeHtml(str) {
        return String(str || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    function formatBasicMarkdown(str) {
        return escapeHtml(str).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    }
});