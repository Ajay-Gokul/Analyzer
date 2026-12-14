# AI Engineering Operations Agent

## Requirements Specification

**Version:** 1.0  
**Status:** Proposed POC baseline  
**Date:** 2026-12-14

## 1. Purpose

The AI Engineering Operations Agent is a local engineering operations tool for investigating application incidents. It analyzes application logs, examines relevant local Git history, produces evidence-based root-cause hypotheses, and generates a structured incident report.

The product is intended to resemble a practical internal engineering tool while remaining lightweight enough for a proof of concept.

## 2. Goals

- Reduce the time needed to understand recurring application failures.
- Provide deterministic counts and summaries from uploaded logs.
- Use a locally hosted language model to interpret evidence and propose hypotheses.
- Correlate incident timing with recent local Git changes.
- Clearly separate observations, evidence, assumptions, and hypotheses.
- Produce a Markdown incident report that can be downloaded and shared locally.

## 3. Scope

### 3.1 In scope

- Upload and analyze local TXT or JSON application logs.
- Parse INFO, WARN, ERROR, and FATAL entries.
- Count entries and group recurring errors deterministically.
- Identify services and endpoints when they are present in log records.
- Detect unusual error patterns using simple, explainable rules.
- Investigate a user-selected local Git repository with read-only Git commands.
- Use Ollama with `qwen2.5:3b` for incident interpretation.
- Orchestrate the investigation with a sequential LangGraph workflow.
- Display results in a Streamlit dashboard.
- Generate and download Markdown incident reports.
- Handle malformed logs, missing Git repositories, and unavailable optional data gracefully.

### 3.2 Out of scope

- Cloud deployment or cloud data storage.
- Paid APIs, OpenAI APIs, or remote LLM services.
- Automatic remediation, deployment, rollback, or other destructive actions.
- Kubernetes, Kafka, Redis, or a cloud database.
- Production-grade authentication, authorization, multi-tenancy, or audit logging.
- Real-time log streaming or monitoring.
- Automatic Git commits or repository modifications.
- Vector search or ChromaDB in the initial POC.

## 4. Users and Primary Workflow

### 4.1 Primary user

An application engineer, SRE, or incident responder investigating a recent application failure on a local workstation.

### 4.2 Main workflow

1. Start Ollama locally with the required model available.
2. Open the Streamlit dashboard.
3. Upload one or more application log files.
4. Optionally enter a local Git repository path.
5. Review the log preview and click **Investigate Incident**.
6. Review deterministic incident statistics and error summaries.
7. Review AI-generated root-cause hypotheses and supporting evidence.
8. Review relevant Git commits and correlation notes.
9. Download the generated Markdown incident report.

## 5. Functional Requirements

### FR-01: Log upload and validation

- The system shall accept local application log files through the Streamlit interface.
- The initial implementation shall support TXT and JSON files.
- The system shall reject unsupported file types with a clear validation message.
- The system shall handle empty files and malformed records without crashing the application.
- The system shall show a bounded preview of uploaded content.
- The system shall not expose uploaded content outside the local application.

### FR-02: Log parsing

- The system shall parse timestamp, severity, message, service, and endpoint fields when available.
- The system shall recognize `INFO`, `WARN`, `ERROR`, and `FATAL` severities.
- The parser shall preserve unrecognized lines as parse failures or unstructured entries rather than silently discarding them.
- The parser shall support the sample timestamp format `YYYY-MM-DD HH:MM:SS`.
- Parsing behavior shall be implemented in deterministic Python code.

### FR-03: Log analysis

- The system shall calculate total log entries.
- The system shall calculate counts for INFO, WARN, ERROR, and FATAL entries.
- The system shall calculate total errors and warnings.
- The system shall identify recurring errors and their frequencies.
- The system shall group similar error messages using explainable normalization rules.
- The system shall identify affected services and endpoints when those values exist.
- The system shall flag unusual patterns, such as a sudden concentration of errors or repeated failures within a short interval, when the available timestamps support that analysis.
- The system shall return a structured log analysis object for downstream workflow nodes.
- All numerical values shown in the UI and report shall come from deterministic analysis results, not LLM estimates.

### FR-04: Incident investigation

- The investigator shall receive the structured log analysis as input.
- The investigator shall identify dominant failure patterns.
- The investigator shall produce one or more possible root-cause hypotheses.
- Each hypothesis shall include supporting evidence from the supplied analysis.
- The investigator shall distinguish confirmed observations from assumptions and hypotheses.
- Each hypothesis shall include a confidence level and a reason for that level.
- The investigator shall recommend practical, non-destructive troubleshooting steps.
- The investigator shall not invent log entries, metrics, deployments, Git changes, or other evidence.
- The system shall degrade gracefully when Ollama is unavailable or returns invalid output, while preserving deterministic log analysis.

### FR-05: Git investigation

- The user shall be able to provide a local Git repository path.
- The system shall use Git CLI through Python subprocess calls with fixed, read-only commands.
- The system shall read recent commit history, commit timestamps, commit messages, and changed file names.
- The system should inspect relevant diffs when this can be done safely and within the configured scope.
- The system shall identify commits near the incident timeframe when timestamps are available.
- The system shall present relationships between commits and errors as correlations or hypotheses, never as confirmed causes.
- The system shall continue the investigation when no repository is provided or the path is not a valid Git repository.
- The system shall never execute shell commands generated by the LLM.

### FR-06: Workflow orchestration

- The system shall implement the investigation flow with LangGraph.
- The workflow shall use a shared typed state, preferably a `TypedDict`.
- The initial workflow shall execute sequentially in this order:
  1. Log Analyzer Node
  2. Incident Investigator Node
  3. Git Investigation Node
  4. RCA Report Generator Node
- Each node shall be independently testable.
- Node failures shall produce actionable error information and shall not expose secrets.

### FR-07: RCA report generation

The report generator shall create a Markdown report containing:

1. Incident summary.
2. Severity classification.
3. Affected services.
4. Total log entries.
5. Total errors and warnings.
6. Dominant error patterns.
7. Possible root causes.
8. Evidence supporting each hypothesis.
9. Relevant Git changes, when available.
10. Recommended troubleshooting steps.
11. Confidence assessment.
12. Suggested next actions.

The report shall preserve the distinction between evidence and hypothesis and shall be downloadable from the dashboard.

### FR-08: Streamlit dashboard

The dashboard shall:

- Display the title **AI Engineering Operations Agent**.
- Provide a log upload control.
- Provide a local Git repository path input.
- Display an uploaded log preview.
- Provide an **Investigate Incident** action.
- Display incident statistics using metrics or equivalent components.
- Display error and warning summaries using tables and/or charts where useful.
- Display root-cause hypotheses and confidence assessments.
- Display relevant Git commit information.
- Display recommended actions.
- Provide a Markdown report download control.
- Show clear progress, validation, and failure messages.

## 6. Non-Functional Requirements

### NFR-01: Local-only operation

All application data, logs, reports, and model requests shall remain on the user's laptop. The application shall not require cloud services or remote APIs.

### NFR-02: Cost

The POC shall use only free, locally runnable software and shall not require paid subscriptions or API keys.

### NFR-03: Runtime

- The implementation shall target Python 3.11 or later.
- The supported local LLM runtime shall be Ollama.
- The default model shall be `qwen2.5:3b`.
- The application shall be suitable for execution on a developer laptop.

### NFR-04: Security and safety

- Git operations shall be read-only.
- No automatic remediation or destructive action shall be available.
- User-supplied paths and files shall be validated.
- The LLM shall not receive an arbitrary shell execution capability.
- Secrets and sensitive content shall not be written to logs or reports unless explicitly present in user-provided evidence.

### NFR-05: Reliability and error handling

- Missing Ollama, missing model, invalid logs, invalid repository paths, and malformed LLM output shall produce understandable errors.
- Partial results shall be retained where possible; for example, deterministic log analysis should remain visible if AI investigation fails.
- The application shall not crash because the optional Git investigation cannot run.

### NFR-06: Maintainability

- Business logic shall be separated into modular agents and services.
- Type hints shall be used wherever practical.
- Prompts shall be kept separate from parsing and counting logic where appropriate.
- The code shall avoid unnecessary infrastructure and abstractions.
- Individual log, Git, investigator, and report components shall be testable independently.

## 7. Technical Design Requirements

### 7.1 Required technology

| Area                       | Requirement          |
| -------------------------- | -------------------- |
| Language                   | Python 3.11+         |
| LLM runtime                | Ollama               |
| Default model              | `qwen2.5:3b`         |
| Orchestration              | LangGraph            |
| LLM integration            | LangChain Ollama     |
| UI                         | Streamlit            |
| Log storage                | Local TXT/JSON files |
| Version control            | Local Git CLI        |
| Optional later enhancement | ChromaDB             |

### 7.2 Baseline project structure

```text
aiops-agent/
|-- agents/
|   |-- __init__.py
|   |-- log_analyzer.py
|   |-- investigator.py
|   |-- git_investigator.py
|   |-- report_generator.py
|-- services/
|   |-- __init__.py
|   |-- log_service.py
|   |-- git_service.py
|-- data/
|   |-- sample_logs.txt
|-- reports/
|-- app.py
|-- graph.py
|-- requirements.txt
|-- README.md
|-- .gitignore
```

The structure may be adjusted only when the change improves maintainability or testability and is documented in the project README.

### 7.3 Shared workflow state

The shared state shall carry, at minimum:

- Uploaded log content or a safe reference to it.
- Parsed log entries.
- Deterministic log analysis.
- Incident investigation results.
- Git investigation results.
- Generated report content.
- Non-sensitive error information.

## 8. Required Sample Scenario

The project shall include realistic payment-service sample logs containing:

- Successful service and database startup messages.
- Repeated payment API connection timeouts.
- Database connection pool utilization warnings.
- A database connection acquisition failure.

For this scenario, the system is expected to identify database connection-related failures as the dominant pattern and suggest database connection pool exhaustion as a possible root cause. It shall label that conclusion as a hypothesis unless the logs provide sufficient direct evidence to confirm it.

## 9. Acceptance Criteria

### AC-01: Environment readiness

A documented setup procedure verifies Python 3.11+, Git, Ollama, and availability of `qwen2.5:3b`.

### AC-02: Deterministic log counts

Given the sample payment logs, the application reports the correct total entries, error count, warning count, severity counts, and recurring error frequencies.

### AC-03: Dominant pattern detection

Given the sample payment logs, the analysis identifies database connection-related failures as the dominant error pattern and associates the relevant warnings and errors where possible.

### AC-04: Evidence discipline

The generated investigation does not present an unsupported deployment, metric, log entry, or Git change as fact. Root causes are explicitly labeled as hypotheses unless confirmed by supplied evidence.

### AC-05: Git absence handling

The investigation completes with log analysis and a clear Git-unavailable status when no valid local Git repository is supplied.

### AC-06: Safe Git behavior

Git investigation uses only fixed read-only commands and never executes model-generated shell commands or modifies repository contents.

### AC-07: Workflow execution

The LangGraph workflow executes all available nodes in the documented order and passes structured state between them.

### AC-08: Report completeness

The downloaded Markdown report contains all twelve required report sections and retains deterministic statistics from the log analyzer.

### AC-09: Dashboard usability

A user can upload logs, optionally provide a repository path, start an investigation, review results, and download the report from the Streamlit dashboard.

### AC-10: Failure handling

Invalid files, malformed records, unavailable Ollama, invalid model responses, and invalid repository paths produce visible, actionable feedback without an unhandled application crash.

## 10. Delivery Phases

1. **Environment verification:** Verify Python, Git, Ollama, and the required model.
2. **Project initialization:** Create the project structure, virtual environment, dependencies, and ignore rules.
3. **Log analysis:** Implement parsing, classification, grouping, counting, and focused tests.
4. **AI investigation:** Integrate Ollama and validate evidence-based structured output.
5. **Git investigation:** Add safe local Git history and change inspection.
6. **LangGraph orchestration:** Define typed state, nodes, graph edges, and end-to-end tests.
7. **Frontend:** Build the Streamlit dashboard and report download flow.
8. **Testing and documentation:** Test multiple incident scenarios and document setup, architecture, operation, and limitations.

Each phase shall be validated before the next phase begins.

## 11. Dependencies and Preconditions

- Python 3.11 or later is installed.
- Git is installed and available on `PATH`.
- Ollama is installed and running locally when AI investigation is used.
- The `qwen2.5:3b` model is pulled into Ollama.
- The user has read access to any selected log files and Git repository.

## 12. Risks and Mitigations

| Risk                                               | Mitigation                                                                                       |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Small local model produces unsupported conclusions | Supply only structured evidence, require structured output, and label all hypotheses explicitly. |
| Log formats vary between applications              | Use tolerant parsing, preserve unstructured lines, and report parse limitations.                 |
| Git repository is unavailable                      | Make Git investigation optional and return a clear unavailable status.                           |
| Large log uploads affect laptop performance        | Bound previews, process data locally, and keep the POC focused on manageable files.              |
| Sensitive data appears in logs                     | Keep processing local, avoid unnecessary logging, and document local data-handling limitations.  |

## 13. Future Enhancements

These are deliberately excluded from the initial POC:

- ChromaDB or another vector database for historical incident retrieval.
- Real-time log ingestion.
- Additional log formats and parsers.
- Authentication and role-based access control.
- Persistent incident history and search.
- Automated notification integrations.
- Human-approved remediation workflows.
