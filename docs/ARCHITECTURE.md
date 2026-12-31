# System & Agent Architecture — Edexcel A-Level Physics (9PH0) AI Tutor & Examiner

> **Qualification Target:** Pearson Edexcel Level 3 Advanced GCE in Physics (`9PH0`) aligned with [Physics & Maths Tutor (PMT)](https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/)
> **Design Philosophy:** Local-first, zero-external-service dependencies, deterministic physics/examiner verification backed by pluggable LLMs, clean separation of concerns (`agent/`, `backend/`, `frontend/`), and strict respect for Pearson & PMT copyrights (local PDF drop-in only; zero scraping).

---

## 1. High-Level System Architecture

```mermaid
flowchart TD
    subgraph UI["Frontend (Lightweight Local Web UI — Vanilla ES6+ / KaTeX / HTML5 Canvas)"]
        Chat["Multi-Mode Tutor Chat\n(Socratic | Examiner | Lab Coach)"]
        Dash["PMT-Aligned Mastery Dashboard\n(13 Topics + 16 Core Practicals + PMT Links)"]
        Sim["HTML5 Canvas Physics Lab\n(Projectiles, SHM, Standing Waves, RC/Error Bars)"]
        KBUI["Knowledge Base Manager\n(Scan & Index Local PDFs)"]
    end

    subgraph API["Backend (Python 3.12 + FastAPI)"]
        Router["REST & SSE API Layer\n(/api/chat, /api/examiner, /api/practicals, /api/mastery, /api/kb)"]
        MasterySvc["Mastery & Analytics Service"]
        KBSvc["PDF Ingestion & Indexing Service"]
    end

    subgraph Agent["Agent Core (agent/)"]
        Orch["Mode Orchestrator & State Machine"]
        Soc["Socratic Tutor Engine\n(4-Step Loop + Anti-Leak Guard)"]
        Exam["Strict Examiner Engine\n(MP/IC Rubric + Exam-English Rewriter)"]
        Lab["Core Practical & Paper 3 Lab Coach"]
        Tools["Deterministic Physics Toolbelt\n(Sig-Fig, Units, Uncertainty, 6-Mark Matrix)"]
        RAG["Hybrid Dual-Corpus RAG Retriever\n(FTS5 BM25 + Vector Cosine + RRF)"]
        LLM["Pluggable LLM Provider Adapter\n(OpenAI-Compat | Anthropic | Gemini | Ollama | Mock)"]
    end

    subgraph Storage["Local Storage (Git-Ignored)"]
        DB[("SQLite DB (data/aphysics.db)\nSessions, Mastery, Error Logs, FTS5 & Vectors")]
        KBE["/knowledge_base/edexcel/\n(Spec, Data Booklet, Past Papers, MS, ER)"]
        KBP["/knowledge_base/pmt/\n(Notes, Definitions, Topic QPs & MS)"]
        Seed["Built-In Structured 9PH0 Seed Data\n(Taxonomy, Constants, Formulae, CP1–CP16)"]
    end

    Chat --> Router
    Dash --> Router
    Sim --> Router
    KBUI --> Router

    Router --> Orch
    Router --> MasterySvc
    Router --> KBSvc

    Orch --> Soc
    Orch --> Exam
    Orch --> Lab

    Soc --> Tools
    Exam --> Tools
    Lab --> Tools

    Soc --> RAG
    Exam --> RAG
    Lab --> RAG

    Soc --> LLM
    Exam --> LLM
    Lab --> LLM

    RAG --> DB
    RAG --> Seed
    MasterySvc --> DB
    KBSvc --> KBE
    KBSvc --> KBP
    KBSvc --> DB
```

### Architectural Principles
1. **Local-First & Zero Infrastructure Overhead:** Runs via a single `uvicorn` process (`http://127.0.0.1:8000`) serving both the FastAPI API and static frontend assets, backed by a single local SQLite file (`data/aphysics.db`) with `FTS5` enabled. No Docker, Redis, Postgres, or external vector DB required.
2. **Deterministic Verification Before LLM Prose:** LLMs routinely make arithmetic, significant-figure, and uncertainty-propagation mistakes. Therefore, the `agent/tools/` layer provides deterministic Python calculators (unit parser, significant-figure verifier, `'Show that'` +1 s.f. validator, Edexcel uncertainty propagator, and the exact 9PH0 6-mark IC + Linkage score matrix) whose verified results are injected into the Examiner and Lab Coach context before feedback is rendered.
3. **Strict Copyright Hygiene:** Zero web scraping of PMT or Pearson. The application ships with our structured syllabus taxonomy, PMT outbound page URLs, constants/formula metadata, and prompt rubrics — while copyrighted PDFs (Pearson past papers, mark schemes, examiner reports, and downloaded PMT revision packs) remain strictly local inside git-ignored `/knowledge_base/edexcel/` and `/knowledge_base/pmt/`.

---

## 2. Repository Folder Structure

Designed for clean separation across `agent/`, `backend/`, `frontend/`, `knowledge_base/`, `docs/`, and `tests/`:

```text
A-physics/
├── .gitignore
├── .env.example                      # Pluggable LLM provider & local path config template
├── pyproject.toml                    # Dependencies, pytest, ruff, mypy config
├── README.md                         # Setup guide + PDF drop-in checklist
├── docs/
│   ├── EDEXCEL_9PH0_RESEARCH.md      # Phase 1 domain grounding (completed)
│   └── ARCHITECTURE.md               # Phase 2 system architecture (this document)
├── knowledge_base/                   # Local-only copyrighted PDFs (git-ignored)
│   ├── edexcel/
│   │   └── .gitkeep                  # Drop 9PH0 Spec, Formula Booklet, QPs, MS, ERs
│   └── pmt/
│       └── .gitkeep                  # Drop PMT Notes, Definitions, Topic QPs & MS
├── data/                             # Runtime SQLite DB & cache (git-ignored)
│   └── aphysics.db
├── agent/                            # Pure agentic logic, prompts, tools, RAG
│   ├── __init__.py
│   ├── config.py                     # Pydantic Settings loaded from .env
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── base.py                   # Abstract LLMProvider + Message/Response models
│   │   ├── factory.py                # Provider registry driven by LLM_PROVIDER env var
│   │   ├── openai_compat.py          # OpenAI, OpenRouter, Groq, LM Studio, vLLM
│   │   ├── anthropic_provider.py     # Claude models
│   │   ├── gemini_provider.py        # Google Gemini models
│   │   ├── ollama_provider.py        # Local Ollama models (100% offline)
│   │   └── mock_provider.py          # Deterministic mock for offline unit/CI tests
│   ├── domain/
│   │   ├── __init__.py
│   │   ├── syllabus.py               # All 13 Topics, PMT sub-topics, URLs, paper map
│   │   ├── core_practicals.py        # All 16 Core Practicals (CP1–CP16) structured data
│   │   ├── formulae_9ph0.py          # Official Issue 3 constants, booklet & non-booklet eqs
│   │   └── command_words.py          # Appendix 7 command words & 6-mark IC+Linkage table
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── units_sigfigs.py          # Deterministic SI unit, s.f., g=9.81, Show-That checks
│   │   ├── uncertainty.py            # Edexcel App. 10 uncertainty & %D vs %U engine
│   │   ├── six_mark_rubric.py        # Exact 9PH0 IC (0-6) + Linkage (0-2) calculator
│   │   └── graph_analysis.py         # Linearisation, best-fit & worst-fit gradient math
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── base_persona.py           # Shared Edexcel 9PH0 conventions & LaTeX formatting
│   │   ├── socratic.py               # 4-step Socratic loop + anti-leakage guardrails
│   │   ├── examiner.py               # Strict 9PH0 Examiner JSON rubric & rewrite prompt
│   │   └── lab_coach.py              # Core Practical & Paper 3 Lab Coach prompt
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── parser.py                 # Local PDF text/page extraction & metadata tagger
│   │   ├── chunker.py                # Structure-aware chunking (Q&A, Notes, Definitions)
│   │   ├── embeddings.py             # Pluggable local/provider embedding + TF-IDF fallback
│   │   ├── indexer.py                # Incremental SHA-256 ingestion into SQLite FTS5 + vectors
│   │   └── retriever.py              # Dual-corpus hybrid search (BM25 + Cosine + RRF)
│   └── modes/
│       ├── __init__.py
│       ├── orchestrator.py           # Routes turns, manages state, triggers mastery updates
│       ├── socratic_tutor.py         # 4-step state machine + post-generation leak filter
│       ├── examiner_grader.py        # Hybrid deterministic + LLM strict grading pipeline
│       └── lab_coach.py              # CP1–CP16 drills, uncertainty & graph coaching
├── backend/                          # FastAPI application & SQLite persistence
│   ├── __init__.py
│   ├── main.py                       # FastAPI app factory, static mount, lifespan hooks
│   ├── db.py                         # SQLite connection manager, schema init & seeding
│   ├── schemas.py                    # Pydantic v2 API request/response contracts
│   ├── services/
│   │   ├── mastery_service.py        # Mastery scoring, pitfall analytics, PMT gap links
│   │   └── session_service.py        # Chat sessions, turn history, Socratic state storage
│   └── routers/
│       ├── health.py                 # GET /api/health
│       ├── curriculum.py             # GET /api/curriculum (Topics 1–13, CP1–CP16, Formulae)
│       ├── chat.py                   # POST /api/chat & /api/chat/stream (Socratic / Lab Coach)
│       ├── examiner.py               # POST /api/examiner/grade (Structured grading)
│       ├── practicals.py             # GET/POST /api/practicals/* (Drills & uncertainty tool)
│       ├── mastery.py                # GET/POST /api/mastery/* (Tracker & priority queue)
│       └── knowledge_base.py         # GET/POST /api/kb/* (Status, ingest, search)
├── frontend/                         # Lightweight static web UI (no Node build required)
│   ├── index.html
│   ├── styles.css
│   └── js/
│       ├── app.js                    # Navigation, state store, mode switching
│       ├── chat.js                   # Chat renderer, KaTeX math, Socratic step indicator
│       ├── examiner.js               # Examiner submission form, mark badges, diff rewrite
│       ├── mastery.js                # 13-topic & 16-CP mastery matrix + PMT direct links
│       ├── kb.js                     # Drop-in folder status, re-index button, chunk explorer
│       └── simulations/              # Interactive HiDPI HTML5 Canvas physics modules
│           ├── sim_manager.js
│           ├── projectile.js         # Topic 2: Projectile motion & vector components
│           ├── shm_oscillator.js     # Topic 13: SHM mass-spring, phasor & x-v-a graphs
│           ├── standing_waves.js     # Topic 5: Wave superposition & harmonics on a string
│           └── lab_graph.js          # Paper 3: Error bars, best-fit & worst-fit gradients
└── tests/
    ├── conftest.py                   # Temp SQLite DB, sample PDF fixtures, MockLLMProvider
    ├── test_socratic_guardrails.py   # Verifies no turn-1 answer leakage & 4-step transitions
    ├── test_examiner_grading.py      # Verifies missing units, s.f., g=10 & 6-mark rubric
    ├── test_uncertainty_tools.py     # Verifies App. 10 propagation, half-range, %D vs %U
    ├── test_rag_dual_corpus.py       # Verifies retrieval from both edexcel/ and pmt/ PDFs
    ├── test_mastery_tracker.py       # Verifies SQLite mastery updates & PMT link surfacing
    └── test_api_endpoints.py         # End-to-end FastAPI TestClient verification
```

---

## 3. Multi-Mode Agentic Architecture

### 3.1 Mode 1: Socratic Tutor Mode (Default)

The Socratic Tutor never dumps a worked solution on turn 1. Every problem conversation tracks an explicit **4-Step Socratic State Machine** persisted per session in SQLite (`sessions.socratic_state`):

```mermaid
stateDiagram-v2
    [*] --> STEP_1_INTUITION : Student submits physics question
    STEP_1_INTUITION --> STEP_2_MODELING : Student demonstrates physical intuition\n(or requests hint after genuine try)
    STEP_2_MODELING --> STEP_3_GUIDED_SOLVE : Student identifies givens, SI units\n& 9PH0 formula-sheet equation(s)
    STEP_3_GUIDED_SOLVE --> STEP_3_GUIDED_SOLVE : Student submits partial step / error\n(Escalate hint H1 -> H2 -> H3)
    STEP_3_GUIDED_SOLVE --> STEP_4_VERIFY : Student arrives at numerical/written answer
    STEP_4_VERIFY --> [*] : Units, s.f., physical sense &\nmisconception check passed -> Log mastery
```

**Step-by-Step Pedagogical Contract:**
1. **`STEP_1_INTUITION` (Physical Intuition Check):**
   - Ask 1–2 concise questions to anchor the physical model (e.g., *"Which forces act on the block on the slope, and in which direction is the resultant acceleration?"* or *"When switch S2 closes, does the total resistance of the parallel branch go up or down?"*).
   - If the problem maps to a Canvas simulation (e.g., projectile motion, SHM, standing waves), return an optional `suggested_simulation` metadata payload so the UI offers a 1-click interactive visual!
2. **`STEP_2_MODELING` (Givens, Unknowns & Formula-Sheet Mapping):**
   - Prompt the student to list known quantities **converted to strict SI units** (flagging traps like `cm`, `mm²`, `°C`, `MeV`, `kΩ`, diameter vs radius).
   - Guide the student to select the exact equation(s) from the official **9PH0 Issue 3 Data & Formulae Booklet** (and explicitly warn if a required formula like $V = \varepsilon - Ir$ or $A = \pi d^2/4$ is *not* on the booklet).
3. **`STEP_3_GUIDED_SOLVE` (Guided Step-by-Step Hints):**
   - Scaffold algebra and substitution one micro-step at a time using a 3-tier hint ladder (`H1`: conceptual nudge → `H2`: algebraic rearrangement prompt → `H3`: filled formula template with blanks to compute).
   - **Anti-Leakage Guardrail (`SocraticGuard`):**
     - **Prompt-level:** Strict system directive forbidding final numerical results or complete mark-scheme paragraphs while `turn_count == 1` or `state in {STEP_1_INTUITION, STEP_2_MODELING}`.
     - **Code-level verifier:** On turn 1 (and whenever `state != STEP_4_VERIFY`), a lightweight response guard scans the LLM draft for answer-leak patterns (e.g., `"final answer is"`, `"therefore x = <num> <unit>"`, completed multi-step numeric conclusions matching a deterministic pre-check) and triggers a constrained rewrite if triggered.
     - **Override hatch:** Only if the student explicitly clicks *"Show Full Model Solution"* (sending `allow_reveal=True` after ≥2 turns) does the agent transition to a full worked walkthrough, recording `assisted_reveal` in the mastery log.
4. **`STEP_4_VERIFY` (Concept Verification & Misconception Check):**
   - Audit the student's final answer for **units**, **significant figures** (including `+1 s.f.` on `'Show that'`), **$g = 9.81\text{ m s}^{-2}$**, and **physical reasonableness**.
   - Pose one quick transfer/misconception probe (e.g., *"What would happen to the terminal velocity if the liquid temperature increased?"*) and update the student's sub-topic mastery record.

---

### 3.2 Mode 2: Strict Edexcel Examiner Mode

Built to mirror a **Principal Examiner marking `9PH0` scripts on ePEN**.

```mermaid
sequenceDiagram
    participant S as Student UI
    participant E as ExaminerGrader
    participant T as Deterministic Tools
    participant R as Hybrid RAG (Edexcel + PMT)
    participant L as LLM Provider
    participant M as Mastery Tracker (SQLite)

    S->>E: Question, Student Answer, Marks, Command Word, Optional MS
    E->>T: Run unit_checker, sigfig_checker, show_that_checker, g_checker
    T-->>E: Deterministic Audit Findings (exact flags)
    E->>R: Retrieve matching MS / Spec / Examiner Report / PMT Definitions
    R-->>E: Grounded Context Chunks + Citations
    E->>L: Structured Grading Prompt (Question + Student Answer + MS + Audit Findings + RAG)
    L-->>E: Strict JSON Verdict (MP/IC breakdown, penalties, Exam-English rewrite)
    E->>T: Validate 6-Mark IC+Linkage cap & arithmetic sum of marks
    T-->>E: Verified Final Score & Pitfall Tags
    E->>M: Record attempt, score & pitfall tags -> Update mastery
    E-->>S: Marked Rubric, Penalty Badges, Side-by-Side Rewrite & PMT Review Links
```

**Examiner Capabilities & Rules Enforced:**
- **Dual-Mode Rubric Support:**
  - *Point-Marked Questions (1–5 marks):* Awards/withholds `MP1..MPn` with explicit justification, applying Pearson rules (`[ecf]`, `[ue]` unit penalty once per clip, underlined mandatory terms, bold `and` pairs, no fractions/surds, `g = 10` penalty).
  - *6-Mark Extended Response (`*`) Questions:* Identifies `IC1`–`IC6`, computes the exact IC mark (0–4) and Linkage mark (0–2) using the deterministic `six_mark_rubric.py` lookup table (preventing LLMs from hallucinating illegal combinations like `4 IC points + 2 linkage = 5/6` when the official cap for 4 IC points is `3 IC + 1 linkage = 4/6`!).
- **Deterministic Pre-Audit Checks (`agent/tools/units_sigfigs.py`):**
  - Detects missing SI units on numerical answers (exempting dimensionless quantities like strain $\varepsilon$, refractive index $n$, efficiency ratio, magnification $m$, and `'Show that'` items where the unit is in the prompt).
  - Detects significant-figure mismatches: flags 1 s.f. premature rounding, flags `'Show that'` answers that fail to display at least **1 more s.f.** than the quoted target, and detects `g = 10` substitution.
  - Flags known Examiner Report red-flag phrases (`"gravity"` on FBDs, `"superimpose"`, `"reduce random errors"` instead of `"reduce the effect of random errors"`, `"output voltage"` instead of `"terminal p.d."`, `"background radiation"` instead of `"background count rate"`, `"stretching"` instead of `"increase in wavelength"`).
- **Full-Mark Exam English Rewrite:** Always outputs a concise, underlined-keyword **Model 9PH0 Answer** directly contrasting the student's phrasing against what earns full marks on Pearson mark schemes.

---

### 3.3 Mode 3: Core Practical & Paper 3 Lab Coach

Focused on the **40%-weighted Paper 3 (`9PH0/03`)** and all **16 Core Practicals (`CP 01`–`CP 16`)**:
- **4 Interactive Drill Sub-Modes:**
  1. **Experimental Design & Critique Drill:** Presents a flawed lab setup from CP1–CP16 (or an unfamiliar Paper 3 context) and quizzes the student on independent/dependent/control variables, specific apparatus improvements (naming instrument + resolution + uncertainty impact), systematic vs random errors, and hazard–precaution pairs (e.g. laser Class 2 rules in CP8, ionising radiation tongs/distance/lead box in CP15, goggles/sand tray in CP5).
  2. **Uncertainty Propagation Trainer:** Generates or accepts lab datasets; calls `agent/tools/uncertainty.py` to deterministically compute half-resolution, two-end ruler uncertainties ($2 \times 0.5\text{ mm}$), half-range of repeats (with anomaly filtering and identical-reading fallback), combined $\%U$ for $+,-,\times,\div,x^n$, dominant uncertainty source, and $\%D$ vs $\%U$ accuracy conclusions.
  3. **Graph, Linearisation & Error-Bar Coach:** Drills rearranging non-linear physics equations into $y = mx + c$ (e.g., $T = 2\pi\sqrt{(M+m)/k} \Rightarrow T^2 = \frac{4\pi^2}{k}m + \frac{4\pi^2 M}{k}$; $\ln V = \ln V_0 - \frac{t}{RC}$; $\log T = b\log V + \log a$), checking axis labels (`quantity / unit`), scale selection (>50% grid, 1/2/5 intervals), large gradient triangles, and worst-fit line gradient uncertainty.
  4. **Interactive Lab Graph Canvas (`lab_graph.js`):** Allows the student to inspect plotted points + error bars, drag a best-fit line and worst-fit line on HTML5 Canvas, and immediately compare their gradient and $\%U_{\text{gradient}}$ against exact Python-verified values.

---

## 4. Knowledge Grounding (RAG) — Local Edexcel + PMT Pipeline

### 4.1 Folder Layout & Zero-Scraping Compliance

Students legally download their own Pearson Edexcel and PMT PDFs and drop them into two tracked directories:
- **`/knowledge_base/edexcel/`** — Official Pearson Edexcel `9PH0` Specification, `List of data, formulae and relationships`, Past Papers (`9PH0/01`, `02`, `03`), Mark Schemes, and Examiner Reports.
- **`/knowledge_base/pmt/`** — Downloaded PMT `Detailed Notes`, `Key Points`, `Definitions`, `Practical Skills (CP 01–CP 16)`, and `Questions by Topic` (QP + MS packs) for the specific topics the student is revising.

Both folders contain only `.gitkeep` in Git; `.gitignore` blocks all dropped files so copyrighted material is never pushed to GitHub.

### 4.2 Ingestion, Metadata Classification & Chunking Pipeline

```mermaid
flowchart LR
    Drop["Drop PDFs into\nknowledge_base/edexcel/ or pmt/"] --> Hash["SHA-256 Hash Check\n(Skip unchanged files)"]
    Hash --> Extract["Page-by-Page Text Extraction\n(pypdf / pymupdf)"]
    Extract --> Classify["Rule-Based Metadata Tagger\n(corpus, doc_type, topic_id 1-13,\ncp_id 1-16, paper 1-3, year)"]
    Classify --> Chunk["Structure-Aware Chunker\n(450-650 tokens, 80 overlap;\npreserves Q-blocks & definitions)"]
    Chunk --> Embed["Embedding Generator\n(Provider / Local Sentence-Transformer\n/ Offline TF-IDF SVD Fallback)"]
    Chunk --> FTS["SQLite FTS5 Index\n(BM25 Lexical Search)"]
    Embed --> Vec["SQLite Chunk Vectors\n(Cosine Similarity)"]
```

**Automatic Metadata Tagging Heuristics:**
- **Corpus (`source_corpus`):** Derived strictly from parent folder (`edexcel` vs `pmt`) — plus built-in `seed` corpus for structured 9PH0 reference tables.
- **Document Type (`doc_type`):** Inferred from filename + page-1 header patterns:
  - `edexcel`: `specification`, `formula_booklet`, `past_paper`, `mark_scheme`, `examiner_report`, `practical_guide`
  - `pmt`: `pmt_detailed_notes`, `pmt_key_points`, `pmt_definitions`, `pmt_practical_notes`, `pmt_topic_qp`, `pmt_topic_ms`
- **Syllabus Tags:** Regex + keyword matching against exact 9PH0 topic names, PMT sub-topic names, paper codes (`9PH0/01`, `9PH0_02`, `9PH0/03`), and Core Practical labels (`CP 01`–`CP 16` / `Core Practical 1–16`).

### 4.3 Hybrid Retrieval & Dual-Corpus Grounding Strategy

1. **Query Planning:** Extract active `topic_id`, `core_practical_id`, `paper`, and agent mode (`socratic`, `examiner`, `lab_coach`).
2. **Parallel Local Retrieval:**
   - **Lexical (`FTS5 BM25`):** Catches exact physics terms, equations, specification numbers, and question codes (e.g., `"threshold frequency"`, `"9PH0/03"`, `"CP 08"`, `"e.m.f."`).
   - **Semantic (Cosine Similarity over stored vectors):** Captures conceptual matches when student wording differs from textbook wording.
3. **Reciprocal Rank Fusion (RRF) + Corpus Balancing:**
   $$\text{RRF}(d) = \sum_{r \in \{\text{BM25}, \text{Vec}\}} \frac{w_r}{60 + \text{rank}_r(d)} + \text{metadata\_boost}(d)$$
   - **Mode-Aware Corpus Priorities:**
     - *Socratic Tutor:* Balances **PMT Notes/Definitions** (clear revision explanations matching what the student studies) + **Edexcel Formula Sheet/Spec**.
     - *Strict Examiner:* Prioritises **Edexcel Mark Schemes & Examiner Reports** + **PMT Topic MS / Definitions** (for exact underlined wording).
     - *Lab Coach:* Prioritises **PMT Practical Skills (`CP 01`–`CP 16`)** + **Edexcel Paper 3 MS/ER & Appendix 10**.
   - Guarantees balanced dual-corpus retrieval whenever relevant chunks exist in *both* `edexcel/` and `pmt/`, attaching inline source citations `[Edexcel: 9PH0_03_2406_MS p.8]` and `[PMT: Topic 3 Definitions p.2]`.

---

## 5. SQLite Data Model & PMT-Aligned Syllabus Mastery Tracker

Stored in a single local SQLite database (`data/aphysics.db`, WAL mode enabled).

```mermaid
erDiagram
    TOPICS ||--o{ SUBTOPICS : contains
    TOPICS ||--o{ CORE_PRACTICALS : links_to
    TOPICS ||--o{ MASTERY_RECORDS : tracks
    SUBTOPICS ||--o{ MASTERY_RECORDS : tracks
    CORE_PRACTICALS ||--o{ MASTERY_RECORDS : tracks
    SESSIONS ||--o{ MESSAGES : contains
    SESSIONS ||--o{ EXAMINER_ATTEMPTS : records
    EXAMINER_ATTEMPTS ||--o{ PITFALL_LOGS : flags
    KB_DOCUMENTS ||--o{ KB_CHUNKS : splits_into

    TOPICS {
        int id PK "1..13"
        string name "e.g. Electric Circuits"
        string papers "JSON array [1, 3]"
        string spec_range "e.g. 31-46"
        string pmt_url "Exact PMT topic URL"
    }

    SUBTOPICS {
        string id PK "e.g. 3.1, 3.2"
        int topic_id FK
        string name "Exact PMT flashcard/pack title"
        string pmt_pack_names "JSON list of PMT packs"
    }

    CORE_PRACTICALS {
        int id PK "1..16"
        string code "CP 01 .. CP 16"
        string title "Verbatim Edexcel title"
        int topic_id FK
        string pmt_url "PMT Practical Skills URL"
    }

    MASTERY_RECORDS {
        int id PK
        string entity_type "topic | subtopic | core_practical"
        string entity_id "e.g. 3, 3.2, CP03"
        float mastery_score "0.0 to 100.0"
        string status "not_started | developing | proficient | exam_ready"
        int attempts_count
        int marks_earned_total
        int marks_possible_total
        datetime last_practised_at
        datetime next_review_at
    }

    SESSIONS {
        string id PK "UUID"
        string mode "socratic | examiner | lab_coach"
        int topic_id FK
        int core_practical_id FK
        string socratic_state "STEP_1_INTUITION .. STEP_4_VERIFY"
        int socratic_turn_count
        int hint_level "0..3"
        datetime created_at
    }

    MESSAGES {
        int id PK
        string session_id FK
        string role "user | assistant | system"
        string content
        string citations_json
        string metadata_json
        datetime created_at
    }

    EXAMINER_ATTEMPTS {
        int id PK
        string session_id FK
        int topic_id FK
        string subtopic_id FK
        int core_practical_id FK
        string command_word
        int marks_awarded
        int marks_total
        boolean is_six_marker
        string verdict_json
        datetime created_at
    }

    PITFALL_LOGS {
        int id PK
        int attempt_id FK
        int topic_id FK
        string category "missing_unit | sig_fig | show_that_sf | g_ten | command_word | vague_explain | uncertainty | graph_skill | conceptual"
        string detail
        datetime created_at
    }

    KB_DOCUMENTS {
        int id PK
        string file_path UK
        string sha256
        string source_corpus "edexcel | pmt"
        string doc_type
        int topic_id
        int core_practical_id
        int paper
        int page_count
        datetime indexed_at
    }

    KB_CHUNKS {
        int id PK
        int document_id FK
        int chunk_index
        int page_number
        string content
        blob embedding_vec
        string metadata_json
    }
```

### Mastery Scoring & Weakness Surfacing Formula
- Each graded Examiner attempt, completed Socratic walkthrough, or Lab Coach drill updates the corresponding `subtopic` / `core_practical` mastery record using an exponentially weighted moving average (EWMA, $\alpha = 0.35$) so recent exam-level performance carries more weight than old mistakes:
  $$M_{\text{new}} = (1 - \alpha) M_{\text{old}} + \alpha \left(100 \times \frac{\text{marks\_awarded}}{\text{marks\_total}} \times \text{assist\_factor}\right)$$
  where `assist_factor` is `1.0` for independent Examiner/Lab answers, `0.85` for Socratic completion with hints, and `0.50` for full solution reveals.
- **Status thresholds:** `not_started` (0 attempts), `developing` (<55%), `proficient` (55–79%), `exam_ready` (≥80% with ≥2 independent attempts and zero recent unit/s.f. penalties).
- **Priority Revision Queue:** Ranks weak sub-topics and Core Practicals by `(100 - mastery_score) × paper_weight × recency_decay`, surfacing the top recurring pitfall (e.g., *"3× missing units in Topic 7 Capacitors"*) alongside a 1-click button to **Open Matching PMT Topic Page** or **Launch Targeted Drill**.

---

## 6. Pluggable LLM Provider Layer (`.env`)

All LLM interactions flow through `agent/llm/base.py`, making model swaps a 1-line `.env` edit without touching agent or backend code:

```dotenv
# Provider selector: openai | anthropic | gemini | ollama | openai_compat | mock
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash

# Provider API keys (only the active provider's key is needed)
GEMINI_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=

# Optional OpenAI-compatible / Local Ollama endpoints
OPENAI_BASE_URL=http://localhost:11434/v1
OLLAMA_BASE_URL=http://localhost:11434

# Optional dedicated embedding configuration (falls back to local TF-IDF SVD if unset)
EMBEDDING_PROVIDER=local_tfidf   # local_tfidf | sentence_transformers | openai | gemini | ollama
EMBEDDING_MODEL=

# Local storage paths
DATABASE_PATH=data/aphysics.db
KB_EDEXCEL_DIR=knowledge_base/edexcel
KB_PMT_DIR=knowledge_base/pmt
```

**Abstract Contract (`agent/llm/base.py`):**
- `async def generate(messages, *, system_prompt, temperature=0.2, json_schema=None) -> LLMResponse`
- `async def stream(messages, *, system_prompt, temperature=0.2) -> AsyncIterator[str]`
- Built-in retry with exponential backoff, structured JSON parsing & validation via Pydantic v2 (for Examiner Mode), and token/latency telemetry logging.

---

## 7. REST & Streaming API Contract (`backend/`)

All API routes live under `/api/*`, with FastAPI serving `frontend/index.html` and static assets at `/`.

| Method & Endpoint | Purpose | Key Request Payload | Key Response Payload |
| :--- | :--- | :--- | :--- |
| `GET /api/health` | Liveness, active LLM provider & KB counts | — | `{status, llm_provider, llm_model, kb_docs_edexcel, kb_docs_pmt, db_ready}` |
| `GET /api/curriculum` | Full 9PH0 & PMT syllabus tree | Optional `?paper=1\|2\|3` | `{topics: [...13], core_practicals: [...16], command_words: [...], constants: [...]}` |
| `POST /api/sessions` | Create a new tutoring/lab session | `{mode, topic_id?, subtopic_id?, core_practical_id?}` | `{session_id, mode, socratic_state, created_at}` |
| `GET /api/sessions/{session_id}` | Fetch session history & Socratic state | — | `{session, messages: [...]}` |
| `POST /api/chat` | Send turn in Socratic or Lab Coach mode | `{session_id, message, allow_reveal?: false}` | `{reply, socratic_state, hint_level, citations: [...], suggested_sim?, guard_triggered}` |
| `POST /api/chat/stream` | SSE token stream for chat UI | `{session_id, message, allow_reveal?: false}` | `text/event-stream` (`token`, `citations`, `state`, `done` events) |
| `POST /api/examiner/grade` | Strictly grade a student answer | `{question, student_answer, marks_total, command_word, topic_id?, subtopic_id?, core_practical_id?, mark_scheme?, is_six_marker?}` | `{marks_awarded, marks_total, breakdown: [...], six_mark_detail?, deterministic_flags: [...], pitfall_tags: [...], exam_english_rewrite, citations: [...], pmt_review_url}` |
| `POST /api/practicals/drill` | Generate a CP1–CP16 or Paper 3 drill | `{core_practical_id?, drill_type: "design"\|"uncertainty"\|"graph"}` | `{drill_id, prompt, dataset?, expected_graph?, pmt_url}` |
| `POST /api/practicals/uncertainty` | Deterministic Edexcel uncertainty calculator | `{operation, measurements: [...]}` | `{value, abs_uncertainty, pct_uncertainty, dominant_source, steps: [...], pct_diff?}` |
| `GET /api/mastery` | Full PMT-aligned mastery overview | — | `{overall_pct, papers: {1,2,3}, topics: [...13], core_practicals: [...16], priority_queue: [...], pitfall_summary: {...}}` |
| `PATCH /api/mastery/{entity_type}/{entity_id}` | Manual confidence override / self-check | `{status?, mastery_score?}` | Updated `MasteryRecord` |
| `GET /api/kb/status` | Inspect local Edexcel & PMT PDF folders | — | `{edexcel_files: [...], pmt_files: [...], indexed_chunks, unindexed_count}` |
| `POST /api/kb/ingest` | Scan & incrementally index local PDFs | `{force_reindex?: false}` | `{added, updated, skipped, failed, total_chunks}` |
| `GET /api/kb/search` | Direct hybrid RAG debug/study lookup | `?q=...&corpus=all\|edexcel\|pmt&topic_id=...` | `{results: [{content, score, source_corpus, doc_type, file_name, page_number}]}` |

---

## 8. Prompt-Engineering & Guardrail Strategy

All prompts live as modular Python templates in `agent/prompts/` and compose cleanly in 4 layers:

1. **Layer 1 — Shared Edexcel 9PH0 System Core (`base_persona.py`):**
   - Persona: Senior UK Pearson Edexcel A-Level Physics (`9PH0`) teacher and Principal Examiner.
   - Strict notation: Negative-index SI units (`m s^{-2}`, `J kg^{-1} K^{-1}`), `$...$` / `$$...$$` LaTeX for KaTeX rendering, exact official 9PH0 Issue 3 constant values ($g = 9.81\text{ m s}^{-2}$, $h = 6.63 \times 10^{-34}\text{ J s}$, $c = 3.00 \times 10^8\text{ m s}^{-1}$, $u = 1.66 \times 10^{-27}\text{ kg}$).
   - Citation honesty: Reference retrieved `[Edexcel: ...]` and `[PMT: ...]` excerpts accurately; never invent past-paper years or question numbers.

2. **Layer 2 — Mode-Specific Behavioural Prompt:**
   - **Socratic (`socratic.py`):** Injects current `socratic_state`, `turn_count`, `hint_level`, and the explicit **Do-Not-Leak Contract**:
     - *"You are currently at `STEP_1_INTUITION` (Turn 1). You MUST NOT state the final numerical answer, final simplified algebraic expression, or complete mark-scheme explanation. Ask at most 2 focused Socratic questions to test physical intuition first."*
     - Separate prompt instructions per step (`STEP_1` → `STEP_2` → `STEP_3` → `STEP_4`) plus a structured transition tag (`<next_state>...</next_state>`) parsed server-side.
   - **Examiner (`examiner.py`):** Enforces strict JSON output matching `ExaminerVerdict` Pydantic schema. Injects:
     - Official Appendix 7 definition of the question's command word.
     - Deterministic pre-audit findings (`unit_checker`, `sigfig_checker`, `show_that_checker`, `g_checker`, red-flag vocabulary matcher).
     - Exact 6-mark IC + Linkage rubric table when `is_six_marker=True` (with server-side arithmetic clamp via `six_mark_rubric.py`).
     - Instruction to rewrite weak phrasing into concise full-mark Pearson Edexcel exam English with mandatory keywords **bolded/underlined**.
   - **Lab Coach (`lab_coach.py`):** Injects the specific Core Practical's apparatus, linearised equation, known systematic/random errors, safety rules, and deterministic `uncertainty.py` outputs.

3. **Layer 3 — Grounded RAG Context Block:**
   - Top-$k$ (default $k=6$) balanced chunks from `/knowledge_base/edexcel/` and `/knowledge_base/pmt/`, formatted with corpus badges, document type, filename, and page number.

4. **Layer 4 — Post-Generation Verification Guardrails:**
   - **Socratic Non-Leak Filter:** Regex + structural check on Turn 1 (and pre-Step-4 turns) verifying no solved final answer leaked and that the response ends with an active student prompt/question.
   - **Examiner Schema & Score Validator:** Ensures `marks_awarded == sum(mp.awarded)`, enforces 6-mark IC+Linkage caps deterministically, and guarantees unit/s.f. penalties discovered by Python tools cannot be silently ignored by the LLM.

---

## 9. Frontend UX & Interactive HTML5 Canvas Visualisations

Built with clean, dependency-free **HTML5 + modern CSS + Vanilla ES6+ JS** + **KaTeX** (served cleanly via CDN with optional local vendor bundle) for instant startup and crystal-clear equation rendering:

- **4 Main Workspace Views:**
  1. **Tutor & Lab Chat Workspace:** Mode selector (`Socratic Tutor` [Default] | `Core Practical Lab Coach`), Topic/CP context selector, live **4-Step Socratic Progress Stepper** (`1. Intuition → 2. Formulae & Givens → 3. Guided Solve → 4. Verify`), KaTeX-rendered messages, collapsible RAG source citations (colour-coded `Edexcel` vs `PMT` badges), and a quick **9PH0 Formula Sheet Drawer**.
  2. **Strict Examiner Desk:** Structured input panel for Question, Marks, Command Word dropdown, optional official Mark Scheme paste, and Student Answer textarea → outputs colour-coded `MP`/`IC` mark ticks/crosses, Unit & Sig-Fig warning pills, 6-mark IC + Linkage score bar, and a side-by-side **Your Answer vs Full-Mark Exam English** diff panel.
  3. **PMT-Aligned Mastery Dashboard:** Interactive matrix of all **13 Topics** (grouped by Paper 1 / Paper 2 / Paper 3), expandable PMT sub-topics, and **16 Core Practicals (`CP 01`–`CP 16`)** showing mastery bars, recurring Examiner Pitfall badges, Priority Revision Queue, and direct external links to each exact PMT topic page.
  4. **Interactive Physics Canvas Lab (`HTML5 Canvas`, HiDPI `devicePixelRatio`-scaled):**
     - **Projectile Motion Lab (Topic 2):** Adjust launch angle, initial speed, and air-resistance toggle; inspect live $v_x, v_y$ vectors and parabolic trajectory.
     - **SHM Oscillator & Phasor Lab (Topic 13):** Adjust mass $m$, spring constant $k$, amplitude $A$, and damping; synchronised mass–spring + real-time $x(t), v(t), a(t)$ graphs.
     - **Wave Superposition & Standing Waves Lab (Topic 5 / CP 7):** Vary string tension $T$, length $L$, and harmonic $n$; visualise travelling wave superposition forming nodes and antinodes.
     - **Paper 3 Error-Bar & Worst-Fit Line Lab (Paper 3 / Appendix 10):** Plot experimental points with error bars, interactively adjust best-fit and worst-fit lines, and verify gradient & $\%U_{\text{gradient}}$ against Python calculations.

---

## 10. Verification & Automated Test Plan (Phase 3 Readiness)

All automated tests run locally offline via `pytest` using `MockLLMProvider` + temporary SQLite databases + minimal synthetic PDF fixtures (generated programmatically in `tests/conftest.py` using `pypdf`/`reportlab` or raw PDF bytes so zero copyrighted PDFs are ever needed in the repo):

| Test Suite | Core Assertions Verified |
| :--- | :--- |
| `tests/test_socratic_guardrails.py` | Turn-1 prompt & post-generation guard never leaks final numerical answer or full solution; enforces `STEP_1_INTUITION -> STEP_2_MODELING -> STEP_3_GUIDED_SOLVE -> STEP_4_VERIFY` transitions; respects `allow_reveal` only after student attempt. |
| `tests/test_examiner_grading.py` | Catches missing SI units (`ue`), wrong significant figures, `'Show that'` missing `+1 s.f.`, `g = 10` substitution penalty, Examiner Report red-flag phrases (`"gravity"`, `"superimpose"`), and enforces exact 9PH0 6-mark IC + Linkage score matrix. |
| `tests/test_uncertainty_tools.py` | Validates half-resolution, two-end ruler rule (`2 × 0.5 mm`), half-range of repeats, identical-repeat fallback, $+,-,\times,\div,x^n$ propagation, dominant source detection, and `%D` vs `%U` validity verdicts. |
| `tests/test_rag_dual_corpus.py` | Creates synthetic local PDFs in temp `edexcel/` and `pmt/` directories, runs incremental ingestion (verifying SHA-256 skip on re-run), and verifies hybrid retrieval returns accurately tagged, cited chunks from **both** `edexcel` and `pmt` corpora. |
| `tests/test_mastery_tracker.py` | Seeds all 13 Topics, PMT sub-topics, and 16 Core Practicals in SQLite; verifies EWMA mastery updates, pitfall logging, priority queue ranking, and exact PMT deep-link URLs. |
| `tests/test_api_endpoints.py` | Exercises all FastAPI routes (`/api/health`, `/api/curriculum`, `/api/chat`, `/api/examiner/grade`, `/api/practicals/*`, `/api/mastery`, `/api/kb/*`) end-to-end via `TestClient`. |
