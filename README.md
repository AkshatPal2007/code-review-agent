# 🤖 Autonomous Code Review Agent (LUMIQ AI Internship Submission)

An intelligent, multi-agent code review pipeline built with **LangGraph**, **PydanticAI**, and **Gemini 2.5 Flash / Groq Llama 3 8B**. This agent automatically ingests code (via GitHub URLs, snippets, or files including `.ipynb`), orchestrates specialized AI sub-agents to analyze code quality and security, and synthesizes a comprehensive final report.

![Dashboard Preview](./dashboard.png) *(Note: To add a preview, save a screenshot of the dashboard as dashboard.png)*

## ✨ Features

- **Multi-Agent Orchestration (LangGraph):** The system uses a stateful graph to control flow between specialized AI roles.
- **Structured Outputs (PydanticAI):** All LLM responses are strictly validated against Pydantic schemas, ensuring the UI never crashes due to malformed text.
- **Dynamic Model Selection:** Choose between **Gemini 2.5 Flash** (default free tier) or **Llama 3 8B (via Groq)** for ultra-fast inference.
- **Automated Prioritization:** Ranks files logically (entry points first, tests last) before review.
- **Token-Aware Chunking:** Intelligently splits massive files into chunks to respect model context limits.
- **Dedicated Security Scanner:** A specialized agent audits top priority files for vulnerabilities (hardcoded secrets, injections, etc.).
- **Jupyter Notebook Support:** Native parsing of `.ipynb` files to review underlying code cells.
- **Graceful Error Handling:** Automatically handles and displays API quota limits (429s) beautifully within the UI.

## 🧠 System Architecture

The pipeline uses 5 distinct nodes within a LangGraph state machine:

1. 📋 **Planner Node:** Reviews the file tree and generates a strategic review plan.
2. 📊 **Prioritizer Node (Deterministic):** Sorts the files based on standard software engineering patterns (e.g., `main.py` before `utils.py`).
3. 🔬 **Analyzer Node (Loop):** Iterates over the prioritized files. Handles token chunking for large files.
4. 🔒 **Security Node:** Conducts a deep vulnerability scan exclusively on the top 5 highest-priority files.
5. 📝 **Summarizer Node:** Aggregates the per-file reviews and security findings into a cohesive final report with actionable recommendations.

## 🚀 Getting Started

### 1. Prerequisites

- Python 3.10+
- A Google AI Studio API Key (for Gemini) OR a Groq API Key
- GitHub Personal Access Token (optional, prevents API rate-limiting for large repos)

### 2. Installation

Clone the repository and install dependencies:

```bash
git clone <repository_url>
cd code-review-agent
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configuration

Copy the example environment file and add your keys:

```bash
cp .env.example .env
```

Edit `.env` and configure:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GROQ_API_KEY=your_groq_api_key_here
GITHUB_TOKEN=your_optional_github_token
```

### 4. Running the App

Launch the Streamlit dashboard:

```bash
streamlit run app.py
```

## 🛠️ Tech Stack

- **LangGraph:** Agent orchestration and state management
- **PydanticAI:** LLM schema validation and type-safe tool execution
- **Streamlit:** Interactive, glass-morphism dark-mode UI
- **Google Gemini / Groq Llama 3:** Underlying LLM providers
- **Tiktoken:** Token counting heuristic

## 📌 Known Limitations & Future Work

- **Token Limits:** The free tier of Gemini limits RPM. The agent uses chunking and limits GitHub ingestion to 20 files to mitigate this.
- **Context Awareness:** Currently, the Analyzer reviews files individually. Future versions will implement a RAG (Retrieval-Augmented Generation) layer for cross-file dependency mapping.

---
*Developed for the LUMIQ AI Engineering Internship Assignment.*
