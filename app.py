"""Streamlit dashboard for the local AIOps incident workflow."""

from __future__ import annotations

from typing import Any

import streamlit as st

from graph import build_graph

MAX_PREVIEW_CHARACTERS = 8_000

st.set_page_config(
    page_title="AI Engineering Operations Agent",
    page_icon="AE",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #f5f7f9; color: #17212b; }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp p, .stApp span, .stApp label,
    .stApp [data-testid="stMarkdownContainer"] *,
    .stApp [data-testid="stMetricLabel"],
    .stApp [data-testid="stMetricValue"],
    .stApp [data-testid="stExpander"] *,
    .stApp [data-testid="stAlert"] *,
    .stApp [data-testid="stTable"] * { color: #17212b !important; }
    .stApp [data-testid="stMetricLabel"], .stApp .section-label { color: #52616b !important; }
    [data-testid="stSidebar"] { background: #17212b; }
    [data-testid="stSidebar"] * { color: #eef4f7 !important; }
    .stApp [data-testid="stSidebar"] * { color: #eef4f7 !important; }
    .stApp [data-testid="stAlert"] * { color: #eef4f7 !important; }
    .hero { padding: 1.5rem 0 1rem; border-bottom: 1px solid #dce3e8; margin-bottom: 1.25rem; }
    .hero h1 { color: #17212b; margin-bottom: .25rem; }
    .hero p { color: #52616b; margin: 0; }
    .section-label { color: #52616b; font-size: .78rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
    [data-testid="stCode"] pre,
    [data-testid="stCode"] code { color: #17212b !important; background: #e8eef2 !important; }
        .stApp [data-testid*="stDataFrame"] button,
        .stApp [data-testid*="stDataEditor"] button,
        .stApp [aria-label="Show/hide columns"] {
            color: #17212b !important;
            background: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
        }
        .stApp [data-testid*="stDataFrame"] button:hover,
        .stApp [data-testid*="stDataEditor"] button:hover,
        .stApp [aria-label="Show/hide columns"]:hover { background: #e8eef2 !important; }
        .stApp [data-testid*="stDataFrame"] svg,
        .stApp [data-testid*="stDataEditor"] svg { color: #17212b !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <div class="section-label">Engineering operations</div>
      <h1>AI Engineering Operations Agent</h1>
      <p>Investigate application incidents with local logs, local Git history, and a local Ollama model.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Incident input")
    uploaded_file = st.file_uploader("Application logs", type=["txt", "json"])
    repository_path = st.text_input(
        "Local Git repository path",
        placeholder=r"D:\path\to\repository",
        help="Optional. Git inspection uses read-only commands.",
    )
    investigate = st.button(
        "Investigate incident",
        type="primary",
        use_container_width=True,
        disabled=uploaded_file is None,
    )
    if uploaded_file is None:
        st.caption("Upload a TXT or JSON log file to begin.")

if uploaded_file is not None:
    content = uploaded_file.getvalue().decode("utf-8", errors="replace")
    st.subheader("Log preview")
    st.code(content[:MAX_PREVIEW_CHARACTERS], language="text")
    if len(content) > MAX_PREVIEW_CHARACTERS:
        st.caption(f"Preview limited to {MAX_PREVIEW_CHARACTERS:,} characters.")

    if investigate:
        with st.spinner("Running local incident investigation..."):
            try:
                workflow = build_graph()
                result = workflow.invoke(
                    {
                        "log_content": content,
                        "log_file_name": uploaded_file.name,
                        "repository_path": repository_path.strip() or None,
                    }
                )
                st.session_state["investigation_result"] = result
                st.session_state.pop("investigation_error", None)
            except Exception as exc:
                st.session_state["investigation_error"] = str(exc)
                st.session_state.pop("investigation_result", None)

if st.session_state.get("investigation_error"):
    st.error(f"Investigation failed: {st.session_state['investigation_error']}")

def _render_results(result: dict[str, Any]) -> None:
    analysis = result.get("log_analysis", {})
    investigation = result.get("investigation", {})
    git_result = result.get("git_investigation", {})

    st.divider()
    st.subheader("Incident overview")
    metrics = st.columns(5)
    metrics[0].metric("Log entries", analysis.get("total_entries", 0))
    metrics[1].metric("Errors", analysis.get("total_errors", 0))
    metrics[2].metric("Warnings", analysis.get("total_warnings", 0))
    metrics[3].metric("Severity", investigation.get("severity", "unknown").title())
    metrics[4].metric("Parse issues", analysis.get("parse_error_count", 0))

    overview, patterns = st.columns(2)
    with overview:
        st.markdown("#### Incident summary")
        st.write(investigation.get("incident_summary", "No summary available."))
        st.markdown("#### Confidence")
        st.write(investigation.get("confidence_assessment", "No confidence assessment available."))
    with patterns:
        st.markdown("#### Recurring errors")
        recurring_errors = analysis.get("recurring_errors", [])
        if recurring_errors:
            st.table(recurring_errors)
        else:
            st.write("No recurring errors identified.")

    st.subheader("Root-cause analysis")
    hypotheses = investigation.get("hypotheses", [])
    if not hypotheses:
        st.info("No AI hypotheses were returned. Deterministic findings remain available above.")
    for hypothesis in hypotheses:
        title = f"{hypothesis.get('title', 'Unnamed hypothesis')} · {hypothesis.get('confidence', 'unknown').title()} confidence"
        with st.expander(title, expanded=True):
            st.caption(hypothesis.get("status", "hypothesis").upper())
            st.write(hypothesis.get("reasoning", "No reasoning provided."))
            st.markdown("**Evidence**")
            for evidence in hypothesis.get("evidence", []):
                st.markdown(f"- {evidence}")

    findings, actions = st.columns(2)
    with findings:
        st.markdown("#### Unusual patterns")
        unusual = analysis.get("unusual_patterns", [])
        st.write("\n".join(f"- {item}" for item in unusual) if unusual else "None detected.")
    with actions:
        st.markdown("#### Recommended troubleshooting")
        for action in investigation.get("recommended_steps", []):
            st.markdown(f"- {action}")

    st.subheader("Git investigation")
    if git_result.get("available"):
        st.caption(git_result.get("repository_path", "Local repository"))
        commits = git_result.get("commits", [])
        if commits:
            st.dataframe(
                [
                    {
                        "Commit": commit["hash"][:8],
                        "Timestamp": commit["timestamp"],
                        "Message": commit["message"],
                        "Near incident": commit["near_incident"],
                        "Changed files": ", ".join(commit["changed_files"]),
                    }
                    for commit in commits
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No recent commits were found.")
    else:
        st.info(git_result.get("error", "Git investigation was not available."))

    report = result.get("report", "")
    if report:
        st.subheader("Incident report")
        st.download_button(
            "Download Markdown report",
            data=report,
            file_name="incident-report.md",
            mime="text/markdown",
            type="primary",
        )
        with st.expander("Preview report"):
            st.code(report, language="markdown")


result = st.session_state.get("investigation_result")
if result:
    _render_results(result)
else:
    st.info("Upload logs and start an investigation to see incident findings.")
