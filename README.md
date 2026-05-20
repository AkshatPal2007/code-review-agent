# 🔍 Code Review Agent

> **AI-powered, autonomous code review pipeline** built with LangGraph, PydanticAI, and Gemini 2.5 Flash.
> Submitted for the **LUMIQ AI Engineer Internship Assignment**.

---

## 🎯 What It Does

Paste a GitHub URL, upload a file, or paste a snippet — the agent autonomously **plans, prioritizes, analyzes, and audits** your code across a 5-node LangGraph pipeline, then delivers an interactive report with quality scores, security findings, and actionable recommendations.

---

## 🏗️ Architecture

```
INPUT (GitHub URL / Snippet / File Upload)
         │
         ▼
  ┌─────────────┐
  │   PLANNER   │  PydanticAI → decides review order & files to skip
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │ PRIORITIZER │  Pure Python → scores files deterministically (no API call)
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │  ANALYZER   │◀─┐  PydanticAI → reviews one file → returns FileReview schema
  └──────┬──────┘  │
         │  more   │
         │  files? ┘
         │  done
         ▼
  ┌─────────────┐
  │  SECURITY   │  PydanticAI → dedicated security audit (top 5 files only)
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │  SUMMARIZER │  PydanticAI → aggregates into final ReviewReport schema
  └──────┬──────┘
         ▼
  STREAMLIT DASHBOARD  (Score cards, charts, issue cards, JSON/MD export)
```

---

## ✨ Key Features

| Feature | Detail |
|---|---|
| **3 Input Modes** | GitHub URL, paste snippet, or upload a file |
| **5-Node Agentic Pipeline** | Planner → Prioritizer → Analyzer (loop) → Security → Summarizer |
| **Uniform PydanticAI Stack** | All 4 LLM nodes use `GoogleModel` + `output_type` — no raw JSON parsing |
| **Guaranteed Schema Output** | `CodeIssue`, `FileReview`, `ReviewReport` models enforced on every LLM call |
| **Smart File Chunking** | Large files auto-split into overlapping token-aware chunks |
| **Zero-Cost Prioritizer** | File ranking via pure Python scoring — no API call wasted |
| **Dedicated Security Audit** | Separate agent scans for SQL injection, hardcoded secrets, XSS, insecure crypto |
| **Rate Limit Detection** | Friendly UI warning for Gemini Free Tier 429/quota errors |
| **Dark Mode UI** | All status cards and issue cards styled for Streamlit's dark theme |
| **Live Progress Feed** | Node-by-node status updates during pipeline execution |
| **Report Export** | Download as JSON or Markdown |
| **GitHub Truncation Guard** | Warns when repos exceed 100k entries (GitHub API truncated flag) |

---

## 🛠️ Tech Stack

| Technology | Role |
|---|---|
| **[LangGraph](https://github.com/langchain-ai/langgraph)** | Stateful graph with conditional edges and the analyzer loop |
| **[PydanticAI](https://ai.pydantic.dev/)** | Structured LLM output — `output_type` guarantees schema-valid responses |
| **[Gemini 2.5 Flash](https://ai.google.dev/)** | Free LLM API powering all 4 LLM nodes |
| **[Streamlit](https://streamlit.io/)** | Interactive dashboard with real-time progress and charts |
| **[tiktoken](https://github.com/openai/tiktoken)** | Token counting heuristic for file chunking |
| **[python-dotenv](https://pypi.org/project/python-dotenv/)** | Secure key management via `.env` with `override=True` |

---

## 🚀 Setup & Run

### Prerequisites
- Python 3.11+
- Free [Gemini API key](https://aistudio.google.com/) (Gemini 2.5 Flash)
- *(Optional)* [GitHub personal access token](https://github.com/settings/tokens) for higher rate limits

### 1. Clone & Install

```bash
git clone https://github.com/AkshatPal2007/code-review-agent.git
cd code-review-agent

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\activate          # Windows
# source venv/bin/activate       # macOS/Linux

# Install all dependencies
pip install -r requirements.txt
```

### 2. Configure API Keys

```bash
# Copy the template
cp .env.example .env
```

Edit `.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GITHUB_TOKEN=your_github_token_here   # optional
```

> ⚠️ The app uses `load_dotenv(override=True)` — always restart Streamlit after changing your `.env` to ensure the new key is picked up.

### 3. Run

```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## 📖 Usage

### GitHub URL
Paste any **public** repository URL:
```
https://github.com/pallets/flask
https://github.com/tiangolo/fastapi
```
The fetcher downloads up to **20 reviewable files**, skipping `node_modules`, `__pycache__`, lock files, images, and binaries.

### Paste Snippet
Paste raw code directly — select the language from the dropdown. This is the fastest option and uses only **4 API calls total**, staying safely under the free tier rate limit.

### Upload File
Upload any `.py`, `.js`, `.ts`, `.java`, `.go`, `.rs`, `.c`, `.cpp`, `.rb`, `.php`, or `.sh` file.

---

## 📂 Project Structure

```
code-review-agent/
│
├── app.py                          # Streamlit UI — Input, Progress, Report tabs
│
├── agent/
│   ├── graph.py                    # LangGraph pipeline — nodes + conditional edges
│   ├── state.py                    # AgentState TypedDict (shared across all nodes)
│   └── nodes/
│       ├── planner.py              # PydanticAI → ReviewPlan (review order)
│       ├── prioritizer.py          # Pure Python → deterministic file scoring
│       ├── analyzer.py             # PydanticAI → FileReview per file (with loop)
│       ├── security.py             # PydanticAI → SecurityFindings (top 5 files)
│       └── summarizer.py           # PydanticAI → ReviewReport (final aggregation)
│   └── tools/
│       ├── github_fetcher.py       # GitHub API with backoff + truncation handling
│       ├── file_reader.py          # Local file / snippet ingestion
│       └── language_detector.py    # Extension → language name mapping
│
├── schemas/
│   └── review.py                   # CodeIssue, FileReview, ReviewReport (Pydantic models)
│
├── utils/
│   ├── chunker.py                  # Token-aware file splitting with overlap
│   └── formatter.py                # Score → grade, severity → color/emoji helpers
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🧠 Design Decisions

### Why LangGraph?
The analyzer must **loop per file** and only proceed to security *after all files are done*. LangGraph's `add_conditional_edges` expresses this cleanly — a simple for-loop or chain can't model state-dependent routing between nodes.

### Why PydanticAI with `output_type`?
Raw LLM output is unpredictable. PydanticAI forces the model to return data matching `CodeIssue`, `FileReview`, or `ReviewReport` exactly. If the model deviates, PydanticAI retries automatically. This means the Streamlit dashboard can **always** render charts and cards without crashing on malformed data.

### Why a Uniform Framework (all nodes use PydanticAI)?
An earlier version used `langchain_google_genai.ChatGoogleGenerativeAI` in the planner and `pydantic_ai.GoogleModel` in other nodes. This was fixed so all 4 LLM-calling nodes use the same `GoogleModel` + `Agent` pattern — consistent behavior, one import path, easier debugging.

### Why a Deterministic Prioritizer?
Sorting files by importance (entry points → core logic → utilities → tests) is a rule-based task. Using an LLM for this wastes tokens, adds latency, and gives inconsistent results. The prioritizer is pure Python — fast, free, and reproducible.

### Why a Separate Security Node?
A general code reviewer optimizes for breadth. Security analysis requires thinking like an attacker. Dedicated prompts and a focused `SecurityFindings` schema produce dramatically better findings than asking a general reviewer to "also check for security issues."

---

## ⚠️ Free Tier Limits

Gemini Free Tier allows **15 requests per minute**. Each code review makes:

| Node | API Calls |
|---|---|
| Planner | 1 |
| Prioritizer | 0 (no API) |
| Analyzer | 1 per file |
| Security | 1 per file (max 5) |
| Summarizer | 1 |

**Paste Snippet** → ~4 total calls → ✅ Always safe  
**Small GitHub Repo (5 files)** → ~11 calls → ✅ Safe  
**Large GitHub Repo (20 files)** → ~26 calls → ⚠️ May hit rate limit

If you hit the limit, the app shows a friendly warning with instructions to wait 1 minute or use the snippet mode.

---

## 🔮 Future Improvements

- **`time.sleep` throttling** in the analyzer loop to stay under 15 RPM for large repos
- **Parallel analysis** using LangGraph's `Send` API (requires paid tier)
- **Semgrep integration** for rule-based static analysis alongside LLM review
- **Private repo support** via GitHub OAuth flow
- **Cross-file analysis** — trace imports and call graphs across files
- **CI/CD mode** — run as a GitHub Action on pull requests

---

## 📄 License

MIT License

---

*Built by **Akshat Pal** | LUMIQ AI Engineer Internship Assignment*  
*Stack: LangGraph + PydanticAI + Gemini 2.5 Flash + Streamlit*
