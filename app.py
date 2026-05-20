"""
Code Review Agent — Streamlit UI
Interactive dashboard for running AI-powered code reviews.
"""

import os
import json
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# Must be the first Streamlit command
st.set_page_config(
    page_title="Code Review Agent",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

from agent.graph import graph
from agent.tools.github_fetcher import fetch_repo_files
from agent.tools.file_reader import read_snippet
from utils.formatter import (
    severity_color,
    severity_emoji,
    category_emoji,
    score_to_grade,
    score_to_color,
    format_issue_card,
    format_report_summary,
)


# ─── Custom CSS ─────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    .stApp {
        font-family: 'Inter', sans-serif;
    }

    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }

    .main-header h1 {
        font-size: 2.5rem;
        font-weight: 800;
        margin: 0;
        color: white;
    }

    .main-header p {
        font-size: 1.1rem;
        opacity: 0.9;
        margin-top: 0.5rem;
        color: #f0f0f0;
    }

    .score-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 16px;
        padding: 2rem;
        text-align: center;
        color: white;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
    }

    .score-value {
        font-size: 4rem;
        font-weight: 800;
        line-height: 1;
    }

    .score-grade {
        font-size: 1.5rem;
        font-weight: 600;
        margin-top: 0.5rem;
        opacity: 0.8;
    }

    /* Issue cards — dark mode compatible */
    .issue-card {
        border-left: 4px solid;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 0.75rem;
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(4px);
    }

    .issue-card span, .issue-card em {
        color: #e0e0e0 !important;
    }

    /* Node status cards — dark mode */
    .node-status {
        padding: 0.75rem 1rem;
        border-radius: 10px;
        margin: 0.4rem 0;
        font-weight: 500;
        font-size: 0.95rem;
        color: #f0f0f0;
    }

    .node-active {
        background: rgba(33, 150, 243, 0.15);
        border-left: 4px solid #42A5F5;
        color: #90CAF9;
    }

    .node-done {
        background: rgba(76, 175, 80, 0.15);
        border-left: 4px solid #66BB6A;
        color: #A5D6A7;
    }

    .node-pending {
        background: rgba(158, 158, 158, 0.1);
        border-left: 4px solid #616161;
        color: #9E9E9E;
    }
</style>
""", unsafe_allow_html=True)


# ─── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🔍 Code Review Agent</h1>
    <p>AI-powered multi-agent code review using LangGraph + PydanticAI + Gemini</p>
</div>
""", unsafe_allow_html=True)


# ─── Sidebar ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")

    model_choice = st.radio(
        "Model Selection",
        ["Gemini 2.5 Flash", "Llama 3 8B (Groq)"],
        help="Choose the underlying LLM for the review"
    )

    if "Groq" in model_choice:
        model_provider = "groq"
        model_name = "llama-3.1-8b-instant"
        if not os.getenv("GROQ_API_KEY"):
            st.warning("⚠️ GROQ_API_KEY not found in .env")
    else:
        model_provider = "gemini"
        model_name = "gemini-2.5-flash"
        if not os.getenv("GEMINI_API_KEY"):
            st.warning("⚠️ GEMINI_API_KEY not found in .env")

    github_token = st.text_input(
        "GitHub Token (optional)",
        value=os.getenv("GITHUB_TOKEN", ""),
        type="password",
        help="Personal access token for higher API rate limits",
    )

    st.markdown("---")
    st.markdown("### 🧠 How It Works")
    st.markdown(
        "This agent uses **5 specialized nodes** in a LangGraph pipeline:\n\n"
        "1. 📋 **Planner** — Creates review strategy\n"
        "2. 📊 **Prioritizer** — Sorts by importance\n"
        "3. 🔬 **Analyzer** — Deep code review (loop)\n"
        "4. 🔒 **Security** — Vulnerability scan\n"
        "5. 📝 **Summarizer** — Final report"
    )

    st.markdown("---")
    st.markdown("### 🛠️ Tech Stack")
    st.markdown(
        "- **LangGraph** — Agentic orchestration\n"
        "- **PydanticAI** — Structured LLM output\n"
        "- **Gemini 2.5 Flash** — Free LLM API\n"
        "- **Streamlit** — Interactive UI"
    )


# ─── Tabs with session-state driven selection ───────────────────────
# Determine which tab to show based on session state
active_tab = st.session_state.get("active_tab", "📥 Input")

tab_input, tab_progress, tab_report = st.tabs(
    ["📥 Input", "⚡ Agent Progress", "📊 Report"]
)

with tab_input:
    input_type = st.radio(
        "How would you like to provide code?",
        ["🔗 GitHub URL", "📋 Paste Snippet", "📁 Upload File"],
        horizontal=True,
    )

    source = None
    snippet_lang = "python"

    if input_type == "🔗 GitHub URL":
        source = st.text_input(
            "GitHub Repository URL",
            placeholder="https://github.com/owner/repo",
            help="Public repository URL. Example: https://github.com/pallets/flask",
        )

    elif input_type == "📋 Paste Snippet":
        col1, col2 = st.columns([3, 1])
        with col1:
            source = st.text_area(
                "Paste your code below",
                height=300,
                placeholder="def hello():\n    print('Hello, world!')\n    ...",
            )
        with col2:
            snippet_lang = st.selectbox(
                "Language",
                ["python", "javascript", "typescript", "java", "go", "rust", "c", "cpp", "ruby", "php"],
            )

    elif input_type == "📁 Upload File":
        uploaded_file = st.file_uploader("Upload a code file", type=["py", "js", "ts", "jsx", "tsx", "java", "go", "rs", "cpp", "c", "h", "cs", "php", "rb", "swift", "kt", "html", "css", "ipynb"])
        if uploaded_file:
            source = uploaded_file.read().decode("utf-8")
            
            if uploaded_file.name.endswith(".ipynb"):
                from agent.tools.file_reader import parse_notebook
                source = parse_notebook(source)
                
            snippet_lang = "python" # fallback

    # Run button
    col_run, col_clear = st.columns([1, 1])

    with col_run:
        run_clicked = st.button(
            "🚀 Run Code Review",
            type="primary",
            use_container_width=True,
            disabled=not source,
        )

    with col_clear:
        if st.button("🗑️ Clear Results", use_container_width=True):
            for key in ["report", "progress_log", "running"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()


# ─── Run the Agent ──────────────────────────────────────────────────
if run_clicked and source:
    st.session_state["running"] = True
    st.session_state["progress_log"] = []
    st.session_state["report"] = None

    with tab_progress:
        progress_container = st.container()
        progress_bar = st.progress(0, text="Initializing agent...")

        try:
            # Step 1: Ingest files
            with progress_container:
                st.markdown('<div class="node-status node-active">📥 Ingesting code...</div>', unsafe_allow_html=True)

            if input_type == "🔗 GitHub URL":
                raw_files = fetch_repo_files(source, token=github_token or None)
                agent_input_type = "url"
            elif input_type == "📋 Paste Snippet":
                ext_map = {"python": ".py", "javascript": ".js", "typescript": ".ts", "java": ".java", "go": ".go", "rust": ".rs", "c": ".c", "cpp": ".cpp", "ruby": ".rb", "php": ".php"}
                ext = ext_map.get(snippet_lang, ".py")
                raw_files = read_snippet(source, filename=f"snippet{ext}")
                agent_input_type = "snippet"
            else:
                ext_map = {"py": ".py", "js": ".js", "ts": ".ts", "jsx": ".jsx", "tsx": ".tsx", "java": ".java", "go": ".go", "rs": ".rs", "c": ".c", "cpp": ".cpp", "rb": ".rb", "php": ".php", "sh": ".sh"}
                ext = f".{snippet_lang}" if snippet_lang else ".py"
                raw_files = read_snippet(source, filename=f"uploaded{ext}")
                agent_input_type = "file"

            if not raw_files:
                st.error("❌ No reviewable files found. Please check your input.")
                st.stop()

            with progress_container:
                st.markdown(f'<div class="node-status node-done">✅ Ingested {len(raw_files)} file(s)</div>', unsafe_allow_html=True)

            progress_bar.progress(10, text="Files ingested. Starting review pipeline...")

            # Step 2: Run the LangGraph pipeline
            initial_state = {
                "input_type": agent_input_type,
                "raw_files": raw_files,
                "model_provider": model_provider,
                "model_name": model_name,
                "review_plan": [],
                "prioritized_files": [],
                "analysis_results": [],
                "security_findings": [],
                "current_file_index": 0,
                "final_report": {},
                "messages": [],
                "error": None,
            }

            node_names = ["planner", "prioritizer", "analyzer", "security", "summarizer"]
            node_emojis = {"planner": "📋", "prioritizer": "📊", "analyzer": "🔬", "security": "🔒", "summarizer": "📝"}
            completed_nodes = set()

            # Stream the graph execution
            for event in graph.stream(initial_state, stream_mode="updates"):
                for node_name, node_output in event.items():
                    completed_nodes.add(node_name)

                    emoji = node_emojis.get(node_name, "⚙️")
                    with progress_container:
                        st.markdown(
                            f'<div class="node-status node-done">{emoji} {node_name.title()} — Complete</div>',
                            unsafe_allow_html=True,
                        )

                    # Update progress bar
                    total_steps = len(raw_files) + 4  # files + planner + prioritizer + security + summarizer
                    if node_name == "planner":
                        progress_bar.progress(20, text="Planning complete...")
                    elif node_name == "prioritizer":
                        progress_bar.progress(30, text="Files prioritized...")
                    elif node_name == "analyzer":
                        idx = node_output.get("current_file_index", 0)
                        total = len(raw_files)
                        pct = 30 + int((idx / max(total, 1)) * 40)
                        progress_bar.progress(min(pct, 70), text=f"Analyzing file {idx}/{total}...")
                    elif node_name == "security":
                        progress_bar.progress(80, text="Security scan complete...")
                    elif node_name == "summarizer":
                        progress_bar.progress(100, text="Report generated! ✅")

                    # Store the final report when summarizer completes
                    if node_name == "summarizer" and "final_report" in node_output:
                        st.session_state["report"] = node_output["final_report"]

            st.session_state["running"] = False
            st.session_state["active_tab"] = "📊 Report"
            st.success("✅ Code review complete!")
            if st.button("📊 View Report →", type="primary", use_container_width=True):
                st.rerun()

        except Exception as e:
            st.session_state["running"] = False
            error_str = str(e).lower()
            
            if "429" in error_str or "quota" in error_str or "rate_limit" in error_str:
                st.markdown("""
                <div style="background-color: rgba(255, 152, 0, 0.1); border-left: 4px solid #FF9800; padding: 1rem; border-radius: 8px; color: #e0e0e0; margin-bottom: 1rem;">
                    <strong>⚠️ API quota temporarily exceeded.</strong><br/>
                    <span style="opacity: 0.9">The model provider rate limit was reached. Please wait a moment and try again.</span>
                </div>
                """, unsafe_allow_html=True)
            elif "validation_failed" in error_str:
                st.markdown("""
                <div style="background-color: rgba(255, 152, 0, 0.1); border-left: 4px solid #FF9800; padding: 1rem; border-radius: 8px; color: #e0e0e0; margin-bottom: 1rem;">
                    <strong>⚠️ Structured output validation failed.</strong><br/>
                    <span style="opacity: 0.9">The model failed to return valid JSON. Please try again or switch to Gemini.</span>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.error(f"❌ Agent failed: {str(e)}")
                with st.expander("Show trace details"):
                    st.exception(e)


# ─── Report Tab ─────────────────────────────────────────────────────
with tab_report:
    report = st.session_state.get("report")

    if not report:
        st.info("👈 Submit code in the **Input** tab to generate a review report.")
    else:
        # Top row: Score + Grade + Files
        col1, col2, col3 = st.columns(3)

        overall_score = report.get("overall_score", 0)
        grade = score_to_grade(overall_score)

        with col1:
            st.markdown(
                f"""
                <div class="score-card">
                    <div class="score-value" style="color: {score_to_color(overall_score)}">
                        {overall_score}
                    </div>
                    <div class="score-grade">/ 100</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col2:
            st.markdown(
                f"""
                <div class="score-card">
                    <div class="score-value" style="color: {score_to_color(overall_score)}">
                        {grade}
                    </div>
                    <div class="score-grade">Grade</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col3:
            st.markdown(
                f"""
                <div class="score-card">
                    <div class="score-value" style="color: #448AFF">
                        {report.get('total_files_reviewed', 0)}
                    </div>
                    <div class="score-grade">Files Reviewed</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("---")

        # Per-file scores chart
        files = report.get("files", [])
        if files:
            st.markdown("### 📊 Per-File Scores")
            import pandas as pd

            chart_data = pd.DataFrame(
                {
                    "File": [f.get("filename", "?")[-30:] for f in files],
                    "Score": [f.get("score", 0) for f in files],
                }
            )
            st.bar_chart(chart_data.set_index("File"), color="#667eea")

        st.markdown("---")

        # Top Issues
        top_issues = report.get("top_issues", [])
        if top_issues:
            st.markdown("### 🔍 Top Issues")
            for issue in top_issues:
                card = format_issue_card(issue)
                line_info = f" (line ~{card['line']})" if card['line'] else ""
                st.markdown(
                    f"""
                    <div class="issue-card" style="border-left-color: {card['severity_color']}">
                        <strong>{card['severity_emoji']} {card['severity'].upper()}</strong>
                        &nbsp;{card['category_emoji']} {card['category']}
                        &nbsp;|&nbsp; 📄 {card['file']}{line_info}
                        <br/>
                        <span>{card['description']}</span>
                        <br/>
                        <em>💡 {card['suggestion']}</em>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.success("🎉 No critical issues found! Great code quality.")

        st.markdown("---")

        # Security Summary
        sec_summary = report.get("security_summary", "")
        if sec_summary:
            st.markdown("### 🔒 Security Summary")
            st.info(sec_summary)

        # Recommendations
        recs = report.get("recommendations", [])
        if recs:
            st.markdown("### 💡 Recommendations")
            for i, rec in enumerate(recs, 1):
                st.markdown(f"**{i}.** {rec}")

        st.markdown("---")

        # Download report
        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            st.download_button(
                "📥 Download Report (JSON)",
                data=json.dumps(report, indent=2, default=str),
                file_name="code_review_report.json",
                mime="application/json",
                use_container_width=True,
            )
        with col_dl2:
            md_report = format_report_summary(report)
            st.download_button(
                "📥 Download Report (Markdown)",
                data=md_report,
                file_name="code_review_report.md",
                mime="text/markdown",
                use_container_width=True,
            )

        # Raw JSON expander
        with st.expander("🔧 Raw JSON Report"):
            st.json(report)
