import { PhysicsLabController } from "./simulations.js";

const appState = {
  curriculum: null,
  mastery: null,
  chatMode: "socratic",
  sessionId: null,
  turnCount: 0,
  socraticState: "STEP_1_INTUITION",
  paperFilter: "all",
  labController: null,
};

const EXAM_PRESETS = {
  missing_unit: {
    command_word: "Calculate",
    marks_total: 3,
    is_six_marker: false,
    topic_id: "2",
    question:
      "A cyclist of total mass 78 kg accelerates uniformly from rest to 12.0 m s^-1 in 8.0 s. Calculate the resultant force acting on the cyclist.",
    student_answer: "a = (12.0 - 0) / 8.0 = 1.5\nF = m a = 78 * 1.5 = 117",
    mark_scheme: "MP1: Use of a = (v - u)/t = 1.5 m s^-2\nMP2: Use of F = ma\nMP3: F = 117 N (or 120 N to 2 s.f.)",
  },
  show_that: {
    command_word: "Show that",
    marks_total: 3,
    is_six_marker: false,
    topic_id: "3",
    question:
      "A wire of length 1.40 m and cross-sectional area 1.25 x 10^-7 m^2 has resistivity 4.90 x 10^-7 Ohm m. Show that its resistance is about 5.5 Ohm.",
    student_answer: "R = rho * l / A = (4.90 x 10^-7 * 1.40) / (1.25 x 10^-7) = 5.5 Ohm",
    mark_scheme: "MP1: Use of R = rho l / A\nMP2: Correct substitution\nMP3: R = 5.49 Ohm (must show at least 3 s.f.)",
  },
  six_mark: {
    command_word: "Explain",
    marks_total: 6,
    is_six_marker: true,
    topic_id: "3",
    question:
      "*Two identical bulbs B1 and B2 are connected in series to a cell of negligible internal resistance. A third identical bulb B3 is connected in parallel across B1 via an open switch S2. Explain what happens to the brightness of B1 and B2 when switch S2 is closed.",
    student_answer:
      "Before closing S2 both bulbs have the same brightness. When S2 closes, current flows through B3 in parallel with B1 so total resistance drops. Therefore current in B2 increases and B2 gets brighter while B1 gets dimmer.",
    mark_scheme:
      "IC1: Before closing S2, B1 and B2 have equal current/p.d. so equal brightness\nIC2: Closing S2 connects B3 in parallel with B1\nIC3: Resistance of parallel combination decreases (so total circuit resistance decreases)\nIC4: p.d. across B1 decreases / p.d. across B2 increases\nIC5: Current/power in B2 increases so B2 brighter (or power in B1 decreases)\nIC6: B1 is now dimmer than B2",
  },
};

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderRichMarkdown(text) {
  const escaped = escapeHtml(text);
  // Preserve display math $$...$$ and inline $...$ while converting lightweight markdown
  const html = escaped
    .replace(/^### (.+)$/gm, "<h4>$1</h4>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\n\n/g, "</p><p>")
    .replace(/\n/g, "<br/>");
  return `<p>${html}</p>`;
}

function typesetMath(element) {
  if (window.renderMathInElement) {
    window.renderMathInElement(element, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "$", right: "$", display: false },
        { left: "\\(", right: "\\)", display: false },
        { left: "\\[", right: "\\]", display: true },
      ],
      throwOnError: false,
    });
  }
}

async function apiJson(url, options = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || `HTTP ${resp.status}`);
  }
  return resp.json();
}

// ---------------------------------------------------------------------------
// Initialization
// ---------------------------------------------------------------------------
async function init() {
  bindNavigation();
  bindFormulaDrawer();
  bindChatWorkspace();
  bindExaminerWorkspace();
  bindKnowledgeBaseWorkspace();

  const [health, curriculum] = await Promise.all([
    apiJson("/api/health"),
    apiJson("/api/curriculum"),
  ]);
  appState.curriculum = curriculum;

  // Update provider pill
  const pill = document.getElementById("provider-pill");
  const isOffline = health.llm_provider === "offline";
  pill.textContent = isOffline
    ? "Offline Rule Mode (add key in .env)"
    : `${health.llm_provider}: ${health.llm_model}`;
  pill.classList.toggle("offline", isOffline);

  populateCurriculumSelectors(curriculum);
  renderFormulaDrawer(curriculum);

  // Setup Canvas Labs
  const canvas = document.getElementById("physics-canvas");
  appState.labController = new PhysicsLabController(
    canvas,
    document.getElementById("sim-controls"),
    document.getElementById("sim-readout")
  );
  document.querySelectorAll("#sim-selector .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#sim-selector .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      appState.labController.select(btn.dataset.sim);
    });
  });

  await Promise.all([createNewSession(), refreshMastery(), refreshKBStatus()]);
}

function populateCurriculumSelectors(curriculum) {
  const topicOpts = curriculum.topics
    .map((t) => `<option value="${t.id}">Topic ${t.id}: ${escapeHtml(t.name)}</option>`)
    .join("");
  document.getElementById("chat-topic-select").innerHTML =
    `<option value="">Auto-detect from question</option>${topicOpts}`;
  document.getElementById("exam-topic").innerHTML = `<option value="">Auto-detect</option>${topicOpts}`;

  const cpOpts = curriculum.core_practicals
    .map((cp) => `<option value="${cp.id}">${cp.code}: ${escapeHtml(cp.title)}</option>`)
    .join("");
  document.getElementById("chat-cp-select").innerHTML =
    `<option value="">Auto-detect Core Practical</option>${cpOpts}`;
}

function bindNavigation() {
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
}

function switchTab(tabName) {
  document.querySelectorAll(".nav-tab").forEach((b) => {
    const active = b.dataset.tab === tabName;
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".workspace").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `tab-${tabName}`);
  });
  if (tabName === "mastery") refreshMastery();
  if (tabName === "kb") refreshKBStatus();
  if (tabName === "labs" && appState.labController) {
    appState.labController.select(appState.labController.activeSim);
  }
}

// ---------------------------------------------------------------------------
// 9PH0 Formula Sheet Drawer
// ---------------------------------------------------------------------------
function bindFormulaDrawer() {
  const drawer = document.getElementById("formula-drawer");
  document.getElementById("toggle-formula-drawer").addEventListener("click", () => {
    drawer.classList.toggle("hidden");
  });
  document.getElementById("close-formula-drawer").addEventListener("click", () => {
    drawer.classList.add("hidden");
  });
}

function renderFormulaDrawer(curriculum) {
  const body = document.getElementById("formula-drawer-body");
  const constRows = curriculum.constants
    .map(
      (c) =>
        `<div class="formula-item"><strong>${escapeHtml(c.name)}</strong>: <code>${escapeHtml(c.symbol)} = ${escapeHtml(c.display_value)} ${escapeHtml(c.unit)}</code></div>`
    )
    .join("");

  const topicBlocks = curriculum.topics
    .filter((t) => t.booklet_formulae.length || t.non_booklet_formulae.length)
    .map((t) => {
      const bHtml = t.booklet_formulae
        .map((eq) => `<div class="formula-item"><div>${escapeHtml(eq.name)}</div>$$${eq.latex}$$</div>`)
        .join("");
      const nbHtml = t.non_booklet_formulae
        .map(
          (eq) =>
            `<div class="formula-item non-booklet"><div><strong>NOT on Booklet:</strong> ${escapeHtml(eq.name)}</div>$$${eq.latex}$$</div>`
        )
        .join("");
      return `<div class="formula-group"><h4>Topic ${t.id}: ${escapeHtml(t.name)}</h4>${bHtml}${nbHtml}</div>`;
    })
    .join("");

  body.innerHTML = `<div class="formula-group"><h4>Official Constants (Issue 3)</h4>${constRows}</div>${topicBlocks}`;
  typesetMath(body);
}

// ---------------------------------------------------------------------------
// Tutor & Lab Coach Workspace
// ---------------------------------------------------------------------------
function bindChatWorkspace() {
  document.querySelectorAll("#chat-mode-switch .seg-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      setChatMode(btn.dataset.mode);
      await createNewSession();
    });
  });

  document.getElementById("new-session-btn").addEventListener("click", createNewSession);

  document.querySelectorAll("#starter-prompts .starter-chip").forEach((chip) => {
    chip.addEventListener("click", async () => {
      if (chip.dataset.modeSwitch) {
        setChatMode(chip.dataset.modeSwitch);
        if (chip.dataset.cp) {
          document.getElementById("chat-cp-select").value = chip.dataset.cp;
        }
        await createNewSession();
      }
      document.getElementById("chat-input").value = chip.dataset.prompt;
      document.getElementById("chat-input").focus();
    });
  });

  document.querySelectorAll("[data-drill]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const cpId = Number(document.getElementById("chat-cp-select").value || 1);
      const drill = await apiJson("/api/practicals/drill", {
        method: "POST",
        body: JSON.stringify({ core_practical_id: cpId, drill_type: btn.dataset.drill }),
      });
      appendChatMessage(
        "assistant",
        `${drill.prompt}\n\n**Key Examiner Checklist:**\n- ${drill.key_checklist.join("\n- ")}`,
        [],
        `Paper 3 Drill (${drill.code})`
      );
    });
  });

  document.getElementById("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("chat-input");
    const text = input.value.trim();
    if (!text) return;

    if (!appState.sessionId) await createNewSession();
    const sendBtn = document.getElementById("chat-send-btn");
    const allowReveal = document.getElementById("allow-reveal-checkbox").checked;

    appendChatMessage("user", text);
    input.value = "";
    sendBtn.disabled = true;
    sendBtn.textContent = "Thinking...";

    try {
      const res = await apiJson("/api/chat", {
        method: "POST",
        body: JSON.stringify({
          session_id: appState.sessionId,
          message: text,
          allow_reveal: allowReveal,
        }),
      });
      appState.turnCount = res.turn_count;
      appState.socraticState = res.socratic_state;
      updateSocraticStepper(res.socratic_state);

      // Unlock reveal toggle only after Turn 1
      const revealCb = document.getElementById("allow-reveal-checkbox");
      revealCb.disabled = res.turn_count < 1;
      revealCb.checked = false;

      const label =
        res.mode === "lab_coach"
          ? `Paper 3 Lab Coach (${res.provider})`
          : `Socratic Tutor · ${res.socratic_state.replace("STEP_", "Step ").replace(/_/g, " ")}`;
      appendChatMessage("assistant", res.reply, res.citations, label);

      const simBanner = document.getElementById("chat-sim-banner");
      if (res.suggested_sim) {
        simBanner.classList.remove("hidden");
        document.getElementById("chat-sim-open-btn").onclick = () => {
          switchTab("labs");
          document.querySelectorAll("#sim-selector .seg-btn").forEach((b) => {
            b.classList.toggle("active", b.dataset.sim === res.suggested_sim);
          });
          appState.labController.select(res.suggested_sim);
        };
      } else {
        simBanner.classList.add("hidden");
      }
    } catch (err) {
      appendChatMessage("assistant", `Error: ${err.message}`, [], "System");
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = "Send Turn";
    }
  });
}

function setChatMode(mode) {
  appState.chatMode = mode;
  document.querySelectorAll("#chat-mode-switch .seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.mode === mode);
  });
  const isLab = mode === "lab_coach";
  document.getElementById("cp-select-wrap").classList.toggle("hidden", !isLab);
  document.getElementById("topic-select-wrap").classList.toggle("hidden", isLab);
  document.getElementById("socratic-stepper").classList.toggle("hidden", isLab);
  document.getElementById("mode-description").textContent = isLab
    ? "Drills all 16 Core Practicals (CP 01-16), Appendix 10 uncertainty propagation, linearisation, and error-bar gradients."
    : "Default mode: guides you through a 4-step physical intuition -> formula -> solve -> verify loop without leaking the answer.";
}

async function createNewSession() {
  const topicVal = document.getElementById("chat-topic-select").value;
  const cpVal = document.getElementById("chat-cp-select").value;
  const sess = await apiJson("/api/sessions", {
    method: "POST",
    body: JSON.stringify({
      mode: appState.chatMode,
      topic_id: topicVal ? Number(topicVal) : null,
      core_practical_id: cpVal ? Number(cpVal) : null,
    }),
  });
  appState.sessionId = sess.session_id;
  appState.turnCount = 0;
  appState.socraticState = sess.socratic_state;
  updateSocraticStepper("STEP_1_INTUITION");
  const revealCb = document.getElementById("allow-reveal-checkbox");
  revealCb.disabled = true;
  revealCb.checked = false;

  const box = document.getElementById("chat-messages");
  box.innerHTML = "";
  const greeting =
    appState.chatMode === "lab_coach"
      ? "Paper 3 Lab Coach session started! Select a Core Practical (`CP 01`–`CP 16`) on the left to launch a Design, Uncertainty, or Graph drill, or ask any Paper 3 practical question."
      : "New Socratic Tutor session started! Paste any Edexcel 9PH0 or PMT topic question below — we will begin with **Step 1 (Physical Intuition Check)** without leaking the answer.";
  appendChatMessage("assistant", greeting, [], appState.chatMode === "lab_coach" ? "Paper 3 Lab Coach" : "Edexcel 9PH0 Socratic Tutor");
}

function updateSocraticStepper(activeStep) {
  const steps = ["STEP_1_INTUITION", "STEP_2_MODELING", "STEP_3_GUIDED_SOLVE", "STEP_4_VERIFY"];
  const activeIdx = steps.indexOf(activeStep);
  document.querySelectorAll("#socratic-stepper .step-pill").forEach((pill) => {
    const idx = steps.indexOf(pill.dataset.step);
    pill.classList.toggle("active", idx === activeIdx);
    pill.classList.toggle("done", idx < activeIdx);
  });
}

function appendChatMessage(role, content, citations = [], metaLabel = "") {
  const box = document.getElementById("chat-messages");
  const wrap = document.createElement("div");
  wrap.className = `msg msg-${role}`;
  const citeHtml =
    citations && citations.length
      ? `<div class="citation-row">${citations
          .map(
            (c) =>
              `<span class="cite-chip ${escapeHtml(c.source_corpus)}" title="${escapeHtml(c.excerpt)}">${escapeHtml(c.citation)}</span>`
          )
          .join("")}</div>`
      : "";
  wrap.innerHTML = `
    <div class="msg-meta">${escapeHtml(metaLabel || (role === "user" ? "Student" : "Tutor"))}</div>
    <div class="msg-body">${renderRichMarkdown(content)}</div>
    ${citeHtml}
  `;
  box.appendChild(wrap);
  typesetMath(wrap);
  box.scrollTop = box.scrollHeight;
}

// ---------------------------------------------------------------------------
// Strict Examiner Workspace
// ---------------------------------------------------------------------------
function bindExaminerWorkspace() {
  document.querySelectorAll("[data-exam-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = EXAM_PRESETS[btn.dataset.examPreset];
      if (!p) return;
      document.getElementById("exam-command-word").value = p.command_word;
      document.getElementById("exam-marks").value = String(p.marks_total);
      document.getElementById("exam-six-marker").checked = p.is_six_marker;
      document.getElementById("exam-topic").value = p.topic_id;
      document.getElementById("exam-question").value = p.question;
      document.getElementById("exam-student-answer").value = p.student_answer;
      document.getElementById("exam-mark-scheme").value = p.mark_scheme;
    });
  });

  document.getElementById("exam-six-marker").addEventListener("change", (e) => {
    if (e.target.checked) document.getElementById("exam-marks").value = "6";
  });

  document.getElementById("examiner-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("exam-submit-btn");
    btn.disabled = true;
    btn.textContent = "Marking Script...";

    try {
      const topicVal = document.getElementById("exam-topic").value;
      const res = await apiJson("/api/examiner/grade", {
        method: "POST",
        body: JSON.stringify({
          question: document.getElementById("exam-question").value,
          student_answer: document.getElementById("exam-student-answer").value,
          marks_total: Number(document.getElementById("exam-marks").value || 3),
          command_word: document.getElementById("exam-command-word").value,
          mark_scheme: document.getElementById("exam-mark-scheme").value || null,
          topic_id: topicVal ? Number(topicVal) : null,
          is_six_marker: document.getElementById("exam-six-marker").checked,
        }),
      });
      renderExaminerVerdict(res);
      refreshMastery();
    } catch (err) {
      document.getElementById("examiner-results").innerHTML = `<div class="flag-banner penalty">Error: ${escapeHtml(err.message)}</div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = "Grade Strictly as 9PH0 Principal Examiner";
    }
  });
}

function renderExaminerVerdict(res) {
  const el = document.getElementById("examiner-results");
  const cls = res.percentage >= 80 ? "good" : res.percentage >= 50 ? "mid" : "low";

  const flagsHtml = res.deterministic_flags
    .map(
      (f) =>
        `<div class="flag-banner ${escapeHtml(f.severity)}"><strong>${escapeHtml(f.category.toUpperCase())}:</strong> ${escapeHtml(f.message)}<br/><em>Fix: ${escapeHtml(f.fix)}</em></div>`
    )
    .join("");

  const sixMarkHtml = res.six_mark_detail
    ? `<div class="flag-banner warning" style="background:#eff6ff;border-left-color:#2563eb;color:#1e3a8a;">
        <strong>6-Mark (*) Official 9PH0 Rubric:</strong>
        ${res.six_mark_detail.ic_points_hit}/6 IC points &rarr; <strong>${res.six_mark_detail.ic_mark}/4 IC marks</strong>
        + <strong>${res.six_mark_detail.linkage_mark_awarded}/${res.six_mark_detail.max_linkage_allowed} Linkage marks</strong>
        = <strong>${res.six_mark_detail.total_mark}/6</strong>
        <div style="font-size:0.78rem;margin-top:4px;">${escapeHtml(res.six_mark_detail.explanation)}</div>
       </div>`
    : "";

  const rowsHtml = res.breakdown
    .map(
      (mp) => `
      <tr>
        <td><span class="mp-pill ${mp.awarded ? "yes" : "no"}">${escapeHtml(mp.point_id)} ${mp.awarded ? "✓" : "✗"}</span></td>
        <td>${escapeHtml(mp.criterion)}</td>
        <td>${escapeHtml(mp.justification)}</td>
      </tr>`
    )
    .join("");

  const citesHtml = res.citations.length
    ? `<div class="citation-row">${res.citations
        .map((c) => `<span class="cite-chip ${escapeHtml(c.source_corpus)}">${escapeHtml(c.citation)}</span>`)
        .join("")}</div>`
    : "";

  el.innerHTML = `
    <div class="score-hero">
      <div>
        <div class="field-label" style="margin-bottom:2px;">Examiner Verdict (${escapeHtml(res.command_word)})</div>
        <div class="score-big ${cls}">${res.marks_awarded} / ${res.marks_total} <span style="font-size:1rem;">(${res.percentage}%)</span></div>
      </div>
      <a class="btn btn-soft btn-sm" href="${escapeHtml(res.pmt_review_url)}" target="_blank" rel="noopener noreferrer">Review on PMT &#8599;</a>
    </div>
    ${flagsHtml}
    ${sixMarkHtml}
    <p style="font-size:0.88rem;">${renderRichMarkdown(res.examiner_summary)}</p>
    <table class="mp-table">
      <thead><tr><th>Point</th><th>Requirement</th><th>Examiner Justification</th></tr></thead>
      <tbody>${rowsHtml}</tbody>
    </table>
    <div class="rewrite-box">
      <div class="field-label" style="color:#065f46;">Full-Mark Edexcel 9PH0 Exam English Rewrite</div>
      <div>${renderRichMarkdown(res.exam_english_rewrite)}</div>
    </div>
    ${citesHtml}
  `;
  typesetMath(el);
}

// ---------------------------------------------------------------------------
// PMT Mastery Tracker Workspace
// ---------------------------------------------------------------------------
async function refreshMastery() {
  const data = await apiJson("/api/mastery");
  appState.mastery = data;

  document.getElementById("kpi-overall").textContent = `${data.overall_pct}%`;
  document.getElementById("kpi-p1").textContent = `${data.papers["1"].mastery_pct}%`;
  document.getElementById("kpi-p2").textContent = `${data.papers["2"].mastery_pct}%`;
  document.getElementById("kpi-p3").textContent = `${data.papers["3"].mastery_pct}%`;

  // Priority Queue
  const pqEl = document.getElementById("priority-queue-list");
  pqEl.innerHTML = data.priority_queue
    .map(
      (item) => `
      <div class="priority-item">
        <div>
          <strong>${escapeHtml(item.title)}</strong>
          <span class="badge ${escapeHtml(item.status)}">${item.mastery_score}%</span>
          <div class="hint-text">${escapeHtml(item.recommended_action)}${item.top_pitfall ? ` &middot; Top pitfall: <code>${escapeHtml(item.top_pitfall)}</code>` : ""}</div>
        </div>
        <div style="display:flex;gap:6px;">
          <a class="btn btn-outline btn-xs" href="${escapeHtml(item.pmt_url)}" target="_blank" rel="noopener noreferrer">PMT Notes &#8599;</a>
          <button class="btn btn-soft btn-xs" data-launch-topic="${item.topic_id || ""}" data-launch-cp="${item.core_practical_id || ""}" type="button">Practise</button>
        </div>
      </div>`
    )
    .join("");

  pqEl.querySelectorAll("[data-launch-topic]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const cp = btn.dataset.launchCp;
      const tid = btn.dataset.launchTopic;
      switchTab("tutor");
      if (cp) {
        setChatMode("lab_coach");
        document.getElementById("chat-cp-select").value = cp;
      } else {
        setChatMode("socratic");
        document.getElementById("chat-topic-select").value = tid;
      }
      await createNewSession();
    });
  });

  // Pitfall Summary
  const pfEl = document.getElementById("pitfall-summary");
  const entries = Object.entries(data.pitfall_summary);
  pfEl.innerHTML = entries.length
    ? entries
        .map(([cat, count]) => `<span class="pitfall-pill">${escapeHtml(cat)}: ${count}&times;</span>`)
        .join("")
    : `<p class="hint-text">No Examiner pitfalls logged yet. Grade a script in Strict Examiner mode to begin diagnostic tracking!</p>`;

  // Paper filter buttons
  document.querySelectorAll("#paper-filter .seg-btn").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll("#paper-filter .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      appState.paperFilter = btn.dataset.paper;
      renderTopicsMastery(data.topics);
    };
  });

  renderTopicsMastery(data.topics);
  renderCPMastery(data.core_practicals);
}

function renderTopicsMastery(topics) {
  const filtered =
    appState.paperFilter === "all"
      ? topics
      : topics.filter((t) => t.papers.includes(Number(appState.paperFilter)));

  const grid = document.getElementById("topics-mastery-grid");
  grid.innerHTML = filtered
    .map((t) => {
      const paperBadges = t.papers.map((p) => `<span class="badge paper">P${p}</span>`).join(" ");
      const subRows = t.subtopics
        .map(
          (st) => `
          <div class="subtopic-row">
            <div>
              <div><strong>${escapeHtml(st.name)}</strong></div>
              <div class="hint-text" style="margin:0;">PMT QPs: ${escapeHtml(st.pmt_question_packs.slice(0, 2).join(", "))}</div>
            </div>
            <select class="input-control" style="width:128px;padding:4px 6px;font-size:0.76rem;" data-override-type="subtopic" data-override-id="${escapeHtml(st.id)}">
              <option value="not_started" ${st.status === "not_started" ? "selected" : ""}>Not Started</option>
              <option value="developing" ${st.status === "developing" ? "selected" : ""}>Developing</option>
              <option value="proficient" ${st.status === "proficient" ? "selected" : ""}>Proficient</option>
              <option value="exam_ready" ${st.status === "exam_ready" ? "selected" : ""}>Exam Ready</option>
            </select>
          </div>`
        )
        .join("");

      return `
        <div class="topic-card">
          <div class="topic-head">
            <div>
              <h3>Topic ${t.id}: ${escapeHtml(t.name)}</h3>
              <div style="margin-top:4px;display:flex;gap:5px;flex-wrap:wrap;">
                ${paperBadges}
                <span class="badge ${escapeHtml(t.status)}">${t.mastery_score}%</span>
              </div>
            </div>
            <a class="btn btn-outline btn-xs" href="${escapeHtml(t.pmt_url)}" target="_blank" rel="noopener noreferrer">PMT &#8599;</a>
          </div>
          <div class="progress-track"><div class="progress-fill ${escapeHtml(t.status)}" style="width:${t.mastery_score}%"></div></div>
          ${subRows}
        </div>`;
    })
    .join("");

  grid.querySelectorAll("[data-override-type]").forEach((sel) => {
    sel.addEventListener("change", async () => {
      await apiJson(`/api/mastery/${sel.dataset.overrideType}/${encodeURIComponent(sel.dataset.overrideId)}`, {
        method: "PATCH",
        body: JSON.stringify({ status: sel.value }),
      });
      refreshMastery();
    });
  });
}

function renderCPMastery(cps) {
  const grid = document.getElementById("cp-mastery-grid");
  grid.innerHTML = cps
    .map(
      (cp) => `
      <div class="cp-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <strong>${escapeHtml(cp.code)} (Topic ${cp.topic_id})</strong>
          <span class="badge ${escapeHtml(cp.status)}">${cp.mastery_score}%</span>
        </div>
        <div style="font-size:0.83rem;">${escapeHtml(cp.title)}</div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-top:auto;">
          <select class="input-control" style="width:124px;padding:4px 6px;font-size:0.75rem;" data-cp-override="${escapeHtml(cp.entity_id)}">
            <option value="not_started" ${cp.status === "not_started" ? "selected" : ""}>Not Started</option>
            <option value="developing" ${cp.status === "developing" ? "selected" : ""}>Developing</option>
            <option value="proficient" ${cp.status === "proficient" ? "selected" : ""}>Proficient</option>
            <option value="exam_ready" ${cp.status === "exam_ready" ? "selected" : ""}>Exam Ready</option>
          </select>
          <button class="btn btn-soft btn-xs" data-drill-cp="${cp.id}" type="button">Lab Drill</button>
        </div>
      </div>`
    )
    .join("");

  grid.querySelectorAll("[data-cp-override]").forEach((sel) => {
    sel.addEventListener("change", async () => {
      await apiJson(`/api/mastery/core_practical/${encodeURIComponent(sel.dataset.cpOverride)}`, {
        method: "PATCH",
        body: JSON.stringify({ status: sel.value }),
      });
      refreshMastery();
    });
  });

  grid.querySelectorAll("[data-drill-cp]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      switchTab("tutor");
      setChatMode("lab_coach");
      document.getElementById("chat-cp-select").value = btn.dataset.drillCp;
      await createNewSession();
    });
  });
}

// ---------------------------------------------------------------------------
// Knowledge Base Workspace
// ---------------------------------------------------------------------------
function bindKnowledgeBaseWorkspace() {
  document.getElementById("kb-scan-btn").addEventListener("click", async () => {
    await apiJson("/api/kb/ingest", { method: "POST", body: JSON.stringify({ force_reindex: false }) });
    refreshKBStatus();
  });
  document.getElementById("kb-reindex-btn").addEventListener("click", async () => {
    await apiJson("/api/kb/ingest", { method: "POST", body: JSON.stringify({ force_reindex: true }) });
    refreshKBStatus();
  });

  document.getElementById("kb-upload-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fileInput = document.getElementById("kb-upload-file");
    if (!fileInput.files.length) return;
    const fd = new FormData();
    fd.append("corpus", document.getElementById("kb-upload-corpus").value);
    fd.append("file", fileInput.files[0]);
    const resp = await fetch("/api/kb/upload", { method: "POST", body: fd });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: resp.statusText }));
      alert(`Upload failed: ${err.detail}`);
      return;
    }
    fileInput.value = "";
    refreshKBStatus();
  });

  document.getElementById("kb-search-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const q = document.getElementById("kb-search-input").value.trim();
    const corpus = document.getElementById("kb-search-corpus").value;
    if (!q) return;
    const data = await apiJson(`/api/kb/search?q=${encodeURIComponent(q)}&corpus=${encodeURIComponent(corpus)}`);
    const box = document.getElementById("kb-search-results");
    box.innerHTML = data.results.length
      ? data.results
          .map(
            (r) => `
            <div class="search-hit">
              <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:4px;">
                <span class="cite-chip ${escapeHtml(r.source_corpus)}">${escapeHtml(r.citation)}</span>
                <span class="badge">${escapeHtml(r.doc_type)} &middot; score ${r.score}</span>
              </div>
              <div>${escapeHtml(r.excerpt)}...</div>
            </div>`
          )
          .join("")
      : `<p class="hint-text">No matching chunks found. Drop Edexcel or PMT PDFs into <code>knowledge_base/</code> and click Scan &amp; Index.</p>`;
  });
}

async function refreshKBStatus() {
  const status = await apiJson("/api/kb/status");
  document.getElementById("kb-folder-paths").innerHTML = `
    <div><strong>Edexcel folder:</strong> ${escapeHtml(status.edexcel_dir)}</div>
    <div><strong>PMT folder:</strong> ${escapeHtml(status.pmt_dir)}</div>
    <div><strong>Indexed chunks:</strong> ${status.indexed_chunks} | <strong>Unindexed files on disk:</strong> ${status.unindexed_count}</div>
  `;
  document.getElementById("kb-edexcel-count").textContent = String(status.edexcel_files.length);
  document.getElementById("kb-pmt-count").textContent = String(status.pmt_files.length);

  const renderFiles = (files, emptyMsg) =>
    files.length
      ? files
          .map(
            (f) => `
            <div class="file-item">
              <strong>${escapeHtml(f.file_name)}</strong>
              <div class="hint-text" style="margin-top:2px;">
                ${escapeHtml(f.doc_type)} &middot; ${f.page_count} pg${f.topic_id ? ` &middot; Topic ${f.topic_id}` : ""}${f.core_practical_id ? ` &middot; CP ${f.core_practical_id}` : ""}${f.paper ? ` &middot; Paper ${f.paper}` : ""}
              </div>
            </div>`
          )
          .join("")
      : `<p class="hint-text">${emptyMsg}</p>`;

  document.getElementById("kb-edexcel-list").innerHTML = renderFiles(
    status.edexcel_files,
    "No Edexcel PDFs indexed yet. Drop Specification, Data Booklet, Past Papers, Mark Schemes, or Examiner Reports here."
  );
  document.getElementById("kb-pmt-list").innerHTML = renderFiles(
    status.pmt_files,
    "No PMT PDFs indexed yet. Drop downloaded PMT Detailed Notes, Definitions, Practical Notes, or Topic Question packs here."
  );
}

window.addEventListener("DOMContentLoaded", () => {
  init().catch((err) => {
    console.error("App init failed:", err);
  });
});
