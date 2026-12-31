# Edexcel A-Level Physics (9PH0) AI Teacher & Examiner Agent

A **local-first AI Agent web application** built as an elite UK **Pearson Edexcel Level 3 Advanced GCE in Physics (`9PH0`)** Socratic tutor, strict Principal Examiner, Paper 3 Core Practical Lab Coach, and **Physics & Maths Tutor (PMT)**–aligned mastery tracker.

- **Domain Reference:** [`docs/EDEXCEL_9PH0_RESEARCH.md`](docs/EDEXCEL_9PH0_RESEARCH.md)
- **System Architecture:** [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- **Primary Student Revision Portal:** [PMT Edexcel A-Level Physics](https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/)

---

## Key Capabilities

1. **Socratic Tutor Mode (Default):**
   - Enforces a 4-step pedagogical state machine: **1. Physical Intuition** &rarr; **2. SI Givens & 9PH0 Formula Booklet** &rarr; **3. Guided Solve** &rarr; **4. Units/s.f. Verification & Misconception Check**.
   - Includes both prompt-level and code-level **Turn-1 Anti-Leakage Guardrails** so the tutor never spoils the final numerical answer immediately.
2. **Strict Edexcel 9PH0 Examiner Mode:**
   - Grades past-paper or PMT topic questions mark-by-mark (`MP1..MPn` or 6-mark `*` `IC1..IC6` + Linkage `0–2` using the exact Pearson cap table).
   - Runs **deterministic Python pre-audits** for missing SI units (`[ue]`), wrong significant figures, missing `+1 s.f.` on *Show that* questions, `g = 10` penalties, missing conclusions on *Deduce/Assess/Evaluate*, and official Examiner Report red-flag phrases (`"superimpose"`, `"reduce random errors"`, `"gravity"` on FBDs, `"output voltage"`, `"background radiation"`).
   - Rewrites weak phrasing into concise **Full-Mark Edexcel Exam English**.
3. **Core Practical (`CP 01`–`CP 16`) & Paper 3 Lab Coach:**
   - Drills experimental design, systematic/random error critique, deterministic Appendix 10 uncertainty propagation (`half-resolution`, two-end ruler `2 × 0.5 mm`, `half-range`, powers, `%D` vs `%U`), and Paper 3 graph/error-bar analysis.
4. **Local Dual-Corpus RAG (Zero Scraping):**
   - Drop your own downloaded PDFs into git-ignored `knowledge_base/edexcel/` and `knowledge_base/pmt/`.
   - Incremental SHA-256 indexing into local SQLite `FTS5` (BM25) + TF cosine similarity fused via Reciprocal Rank Fusion (RRF) with inline `[Edexcel: ...]` and `[PMT: ...]` citations.
5. **PMT-Aligned Mastery Dashboard & Interactive HTML5 Canvas Labs:**
   - Tracks progress across all **13 Topics**, exact **PMT sub-topics**, **16 Core Practicals**, and **Examiner Pitfall categories** in local SQLite (`data/aphysics.db`), surfacing weak areas with direct links to the matching PMT pages.
   - Includes 4 HiDPI **HTML5 Canvas** physics simulations: **Projectile Motion (T2)**, **SHM Oscillator (T13)**, **Standing Waves (T5 / CP 07)**, and **Paper 3 Error Bars & Worst-Fit Gradient Lab**.

---

## Quick Start (Local Setup)

### 1. Clone & Create a Python 3.12 Virtual Environment

```bash
git clone https://github.com/yusrazaid/A-physics.git
cd A-physics

# Option A: using uv (recommended, fastest)
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# Option B: using standard Python venv + pip
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure `.env` (Pluggable LLM Provider)

Copy `.env.example` to `.env` and configure your preferred LLM backend:

```bash
cp .env.example .env
```

Supported `LLM_PROVIDER` values in `.env`:

| `LLM_PROVIDER` | Required `.env` Settings | Example `LLM_MODEL` |
| :--- | :--- | :--- |
| `gemini` *(default)* | `GEMINI_API_KEY=...` | `gemini-2.5-flash` |
| `openai` | `OPENAI_API_KEY=...` | `gpt-4o-mini` or `gpt-4.1` |
| `anthropic` | `ANTHROPIC_API_KEY=...` | `claude-3-5-sonnet-latest` |
| `ollama` *(100% offline local)* | `OLLAMA_BASE_URL=http://127.0.0.1:11434` | `qwen2.5:7b` or `llama3.3` |
| `openai_compat` | `OPENAI_BASE_URL=...`, `OPENAI_API_KEY=...` | OpenRouter / Groq / LM Studio model |
| `offline` *(zero-key demo)* | None | Built-in deterministic 9PH0 tutor/examiner rules |

> **Works Out of the Box:** If you start the server without an API key, the app safely falls back to **Offline Rule Mode** (full deterministic unit/s.f./6-mark/uncertainty verification, Socratic scaffolding, Mastery Tracker, Canvas Labs, and local PDF RAG search). Adding an API key in `.env` and restarting unlocks full semantic LLM reasoning.

### 3. Launch the Application

```bash
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Open **http://127.0.0.1:8000** in your browser.

---

## How to Use the App

1. **Tutor & Lab Coach Tab:**
   - Default mode is **Socratic Tutor**. Paste any Edexcel 9PH0 or PMT topic question (or click a starter prompt). Work through Steps 1–4; the *Reveal full worked solution* checkbox unlocks only after Turn 1.
   - Switch to **Paper 3 Lab Coach**, pick any Core Practical (`CP 01`–`CP 16`), and click **Design Drill**, **Uncertainty**, or **Graph & Error Bars**.
   - Click **9PH0 Formula Sheet** (top-right) anytime to view official Issue 3 constants, booklet formulae, and yellow-highlighted *NOT on Booklet* equations.
2. **Strict Examiner Tab:**
   - Select the **Command Word**, **Total Marks** (check **6-Mark (*)** for asterisk extended responses), paste the question, your written answer, and optionally the official Mark Scheme.
   - Review deterministic Unit/s.f./Red-Flag alerts, mark-by-mark `MP`/`IC` justifications, and the **Full-Mark Edexcel Exam English Rewrite**. Every graded script automatically updates your **PMT Mastery** dashboard and pitfall log.
3. **PMT Mastery Tab:**
   - Inspect readiness across **Paper 1 (30%)**, **Paper 2 (30%)**, and **Paper 3 (40%)**, review your **Priority Revision Queue**, filter all 13 Topics by paper, self-rate confidence, or click **PMT ↗** to jump straight to that topic's official PMT revision page.
4. **Physics Canvas Lab Tab:**
   - Explore live HiDPI simulations for **Projectile Motion**, **SHM Oscillator**, **Standing Waves (CP 07)**, and **Paper 3 Error Bars & Uncertainty Propagation**.
5. **Knowledge Base Tab:**
   - Drop your local PDFs into `knowledge_base/edexcel/` and `knowledge_base/pmt/` (or add them via the local upload form), click **Scan & Index Folders**, and test dual-corpus search queries directly.

---

## Local PDF Drop-In Checklist (Never Committed to Git)

Both folders inside `knowledge_base/` are strictly git-ignored (`.gitignore` tracks only `.gitkeep`), so copyrighted Pearson and PMT PDFs never leave your computer.

### Drop into `knowledge_base/edexcel/`
- [ ] **Pearson Edexcel A-Level Physics (9PH0) Specification (Issue 3)** (`pearsonedexcel-alevel-physics-spec.pdf`)
- [ ] **Official List of Data, Formulae and Relationships (Issue 3)** (`a-level-physics-data-formulae-relationships.pdf`)
- [ ] **Edexcel 9PH0 Core Practicals Teacher/Student Guide**
- [ ] **Past Question Papers (`9PH0/01`, `9PH0/02`, `9PH0/03`)** from 2017–2025
- [ ] **Official Mark Schemes (`9PH0_01_MS`, `9PH0_02_MS`, `9PH0_03_MS`)**
- [ ] **Principal Examiner Reports (`9PH0_01_ER`, `9PH0_02_ER`, `9PH0_03_ER`)**

### Drop into `knowledge_base/pmt/`
Download only the topic packs you are actively studying from [PMT Edexcel A-Level Physics](https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/):
- [ ] **Detailed Notes PDFs** (e.g. `Topic 2 - Mechanics Detailed Notes.pdf`)
- [ ] **Definitions & Key Points PDFs** (especially high-value for `Define` and 6-mark `*` terminology)
- [ ] **Practical Skills Notes PDFs (`CP 01`–`CP 16`)** from PMT Practical Skills
- [ ] **2017–2021 Questions by Topic (QP & MS PDFs)** for your weak sub-topics

> **Naming Tip:** Keep descriptive keywords in filenames (e.g. `9PH0_03_2024_MS.pdf`, `PMT_Topic5_Definitions.pdf`, `PMT_CP08_Notes.pdf`) so the automatic metadata classifier tags `doc_type`, `topic_id`, `core_practical_id`, and `paper` accurately.

---

## Running Tests & Quality Checks

```bash
# Install dev dependencies (if not already installed)
uv pip install --python .venv/bin/python pytest pytest-asyncio ruff mypy

# Run full automated test suite
.venv/bin/pytest -v

# Lint & static type check
.venv/bin/ruff check .
.venv/bin/mypy agent backend tests
```
