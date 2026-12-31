<!-- markdownlint-disable MD033 -->
<div align="center">
  <h1>🛡️ AI PR Reviewer</h1>
  <p><strong>Multi-Agent AI System for Automated Pull Request Analysis</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.11%2B-blue?style=flat-square&logo=python" alt="Python">
    <img src="https://img.shields.io/badge/FastAPI-0.136+-teal?style=flat-square&logo=fastapi" alt="FastAPI">
    <img src="https://img.shields.io/badge/React-18+-61DAFB?style=flat-square&logo=react" alt="React">
    <img src="https://img.shields.io/badge/LangGraph-1.2+-purple?style=flat-square" alt="LangGraph">
    <img src="https://img.shields.io/badge/OpenRouter-LLM-orange?style=flat-square" alt="OpenRouter">
    <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License">
  </p>
</div>

---

## 📋 Overview

[History, inline comments, AI patches and incremental reviews](docs/reviews.md)

[Set up automatic previews with GitHub webhooks](docs/webhooks.md)

**AI PR Reviewer** is an **AI-powered pull request reviewer** that automatically analyzes GitHub PRs across five dimensions: **security, code quality, performance, testing coverage, and architecture**. It combines:

- 🤖 **Multi-agent LLM system** — 5 specialist agents + a summary agent, powered by OpenRouter (default model: `deepseek/deepseek-chat-v3-0324` — swap in `app/core/constants.py` for GPT-4, Claude, Gemini, etc.)
- 🔍 **Static analysis tooling** — Semgrep, Bandit & Pylint wired into the pipeline; ESLint, SpotBugs, Roslyn & SQLFluff runners included behind a language-detecting tool registry
- ⚡ **Real-time streaming** — SSE-powered live review progress in the browser
- 🔗 **GitHub OAuth & API integration** — authenticate, connect repos, and post reviews back to GitHub as PR reviews (`REQUEST_CHANGES` / `APPROVE`)
- 🧠 **LangGraph orchestration** — stateful workflow graph that coordinates parallel agent execution

> Built to **catch bugs, security gaps, and architectural drift before code lands**.

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       FRONTEND (React + Vite)                    │
│  ┌─────────────┐ ┌──────────────┐ ┌──────────────────────────┐  │
│  │ Auth UI     │ │ Repo Browser │ │ Review Dashboard (SSE)   │  │
│  │ (OAuth btn) │ │ (list/connect)│ │ • Progress Tracker      │  │
│  └─────────────┘ └──────────────┘ │ • Issue Explorer         │  │
│                                    │ • Score Ring Widget      │  │
│                                    │ • Chat Assistant         │  │
│                                    └──────────────────────────┘  │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP / SSE
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI + Python)                    │
│                                                                  │
│  ┌──────────────┐    ┌──────────────────────────────────────┐   │
│  │  API Layer   │    │     LangGraph Workflow Engine         │   │
│  │  ┌──────────┐│    │  ┌──────────┐  ┌──────────────────┐ │   │
│  │  │ /review  ││    │  │ Parallel │  │  Summary Agent   │ │   │
│  │  │ /auth/*  ││───▶│  │ Agent    │──▶│  (Merge + Report)│ │   │
│  │  │ /repos/* ││    │  │ Runner   │  └──────────────────┘ │   │
│  │  │ /health  ││    │  └────┬─────┘                      │   │
│  │  └──────────┘│    │       │                            │   │
│  └──────────────┘    │       ▼                            │   │
│                      │  ┌──────────────────────────┐      │   │
│  ┌──────────────┐    │  │  5 Specialist Agents     │      │   │
│  │  GitHub OAuth │    │  │  ╔══════════════════════╗│      │   │
│  │  Service      │    │  │  ║  Security Agent     ║│      │   │
│  │  (httpx)      │    │  │  ║  Quality Agent      ║│      │   │
│  └──────────────┘    │  │  ║  Performance Agent   ║│      │   │
│                      │  │  ║  Testing Agent       ║│      │   │
│  ┌──────────────┐    │  │  ║  Architecture Agent  ║│      │   │
│  │  LLM Service  │    │  │  ╚══════════════════════╝│      │   │
│  │  (OpenRouter) │    │  └──────────────────────────┘      │   │
│  └──────────────┘    └──────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────┐    ┌──────────────────────────────────────┐   │
│  │ Static       │    │  Visualizer / Reporter               │   │
│  │ Analysis     │    │  • build_structured_review()         │   │
│  │ • Bandit     │    │  • build_files_with_issues()         │   │
│  │ • Pylint     │───▶│  • build_folder_tree()              │   │
│  │ • Semgrep    │    │  • build_folder_view() (ASCII tree)  │   │
│  │ • ESLint     │    │  • build_stats()                     │   │
│  │ • SpotBugs   │    └──────────────────────────────────────┘   │
│  │ • Roslyn     │                                               │
│  │ • SQLFluff   │                                               │
│  └──────────────┘    ┌──────────────────────────────────────┐   │
│                      │  Database (Peewee ORM / SQLite)        │   │
│                      │  • User (GitHub OAuth)                  │   │
│                      │  • Repository (connected repos)        │   │
│                      │  • SyncJob (background sync status)    │   │
│                      └──────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Review Pipeline Workflow

The core review pipeline follows a **parallel-then-sequential** pattern orchestrated by LangGraph:

```
PR URL Input
      │
      ▼
┌──────────────┐
│ 1. Fetch     │   Requests GitHub API (application/vnd.github.v3.diff)
│    PR Diff   │   Returns unified diff of all changed files
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ 2. Parse     │   Extract file list, added/removed line counts
│    Diff      │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│ 3. Parallel Agent Execution (Async)                          │
│                                                              │
│  ┌──────────┐ ┌────────┐ ┌───────────┐ ┌────────┐ ┌──────┐ │
│  │ SECURITY │ │ QUALITY│ │PERFORMANCE│ │ TESTING│ │ARCH  │ │
│  │   Agent  │ │ Agent  │ │   Agent   │ │  Agent │ │Agent │ │
│  └────┬─────┘ └───┬────┘ └─────┬─────┘ └───┬────┘ └──┬───┘ │
│       │           │            │           │         │      │
│       ▼           ▼            ▼           ▼         ▼      │
│  [OWASP]    [PEP 8]      [N+1 Queries]  [Missing   [Layer  │
│   Patterns  Best Practices  Caching     Tests]    Violation]│
│  + Bandit   + Pylint     + Complexity             + Coupling│
│  + Semgrep               Analysis                        │
└──────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────┐
│ 4. Optional  │   If STATIC_ANALYSIS_ROOT is set, run:
│    Static    │   • Semgrep (pattern-based SAST)
│    Analysis  │   • Bandit (Python security linter)
│              │   • Pylint (errors & fatal only)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ 5. Summary   │   Merge all issues from all agents
│    Agent     │   Build folder tree (nested dict)
│              │   Generate natural-language summary via LLM
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ 6. Build     │   • Stats (severity/category counts)
│    Report    │   • Files with Issues (grouped)
│              │   • Folder View (ASCII tree)
│              │   • Quality Score (weighted calculation)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ 7. Post to   │   • REQUEST_CHANGES if issues found
│    GitHub    │   • APPROVE if clean
│    (optional)│   • Formatted with folder tree
└──────────────┘
```

### Streaming Variant (SSE)

The frontend consumes a **real-time streaming endpoint** (`/review/stream`) that emits events at each step:

| Event | Payload | Purpose |
|-------|---------|---------|
| `step` | `fetch_diff_start` / `fetch_diff_done` | Diff downloading |
| `step` | `static_analysis_start` / `static_analysis_done` | Static tools running |
| `step` | `summary_start` / `summary_done` | Summary generation |
| `step` | `github_post_start` / `github_post_done` | Posting to GitHub |
| `agent_done` | agent name (e.g. `security`) | Individual agent completed |
| `agent_failed` | agent name | Non-fatal agent failure |
| `complete` | JSON review payload | Final structured review data |
| `error` | error string | Pipeline failure |

> The frontend (`ReviewDashboard.jsx`) consumes these with the browser `EventSource` API (`GET /review/stream?pr_url=...`) and drives its live step-tracker from the `step`, `agent_done` and `agent_failed` events.

---

## ✨ Key Features

### 🤖 Multi-Agent AI Review
- **Security Agent** — injection flaws, auth weaknesses, secret leaks, OWASP Top 10
- **Quality Agent** — code smells, PEP 8 violations, maintainability, complexity
- **Performance Agent** — N+1 queries, caching gaps, heavy computations, resource leaks
- **Testing Agent** — missing test coverage, untested edge cases, low assertion density
- **Architecture Agent** — coupling violations, layer breaches, SOLID principles, design patterns
- **Summary Agent** — merges all findings, builds folder-tree map, generates executive summary

### 🔍 Multi-Language Static Analysis
- **Python** — Bandit (SAST), Pylint (errors/fatal only, `--enable=E,F`), Semgrep (pattern-based) — **these three are wired into the review pipeline** via the `STATIC_ANALYSIS_ROOT` env var
- **JavaScript/TypeScript** — ESLint
- **Java** — SpotBugs
- **C#** — Roslyn analyzers
- **SQL** — SQLFluff (linting)

> The non-Python runners live in `app/static_analysis/<lang>/` and are dispatched by a language-detecting tool registry (`app/static_analysis/shared/detector.py` + `registry.py`). That registry is unit-tested but **not yet wired into the live pipeline** — to enable it, call `run_static_analysis()` from `app/graph/nodes.py` / `app/services/review_service.py`.

### 🔗 GitHub Integration
- **OAuth sign-in** — secure GitHub OAuth flow with encrypted token storage (Fernet)
- **Repo browser** — paginated list of user repos with search, connect/disconnect
- **PR list** — browse open/closed PRs per connected repo
- **Auto-post reviews** — results are posted back to GitHub as a **PR review** (`REQUEST_CHANGES` when issues are found, `APPROVE` when clean) with a formatted folder-tree report
- **Background sync** — async repo metadata sync after connection

### 🖥️ Rich Frontend Dashboard
- **Real-time progress** — live SSE progress tracker with step indicators
- **Issue explorer** — grouped by file, filterable by severity
- **Score ring** — dynamic quality score (0-100) with SVG animated ring
- **Executive summary** — parsed verdict, bullet-point findings, recommendations
- **AI Chat** — ask follow-up questions about the review context
- **Copy-to-clipboard** — one-click copy for code suggestions and explanations
- **Folder tree view** — ASCII tree visualization of issues by directory

### 🧠 LangGraph Workflow
- **Stateful graph** — `StateGraph<PRState>` with typed state dictionary
- **Parallel execution** — all specialist agents run concurrently via `asyncio.gather`
- **Conditional edges** — fallback handling if agents fail
- **Plugin architecture** — agents plug into workflow via `NODE_FUNCTIONS` registry

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend Framework** | FastAPI (Python 3.11+) |
| **Workflow Engine** | LangGraph 1.2 |
| **LLM Gateway** | OpenRouter via `langchain-openai` (default model `deepseek/deepseek-chat-v3-0324`) |
| **Database** | SQLite via Peewee ORM |
| **Auth** | GitHub OAuth (httpx) + JWT session cookies + Fernet-encrypted tokens |
| **Static Analysis** | Semgrep, Bandit, Pylint (in pipeline) · ESLint, SpotBugs, Roslyn, SQLFluff (registry) |
| **Streaming** | Server-Sent Events (SSE) via `sse-starlette` |
| **Encryption** | Fernet (symmetric token encryption) |
| **Frontend** | React 18 + Vite |
| **Styling** | Custom CSS with design system variables |
| **Diff Fetching** | GitHub REST API (v3 diff media type) |
| **Async** | `asyncio`, `httpx.AsyncClient` |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- GitHub account (for OAuth app)
- OpenRouter API key

### 1. Clone the Repository
```bash
git clone https://github.com/phanikumar1712/ai-pr-reviewer.git
cd ai-pr-reviewer
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

From the backend directory, copy the template for a new installation. Keep an existing `.env` intact.

```bash
cp -n .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Save the generated value as `SESSION_SECRET` in `.env`. Keep it stable because the app uses it to encrypt stored GitHub tokens. Set `OPENROUTER_API_KEY`, `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`. Register `http://127.0.0.1:8000/auth/github/callback` as your GitHub OAuth callback.

Leave `DATABASE_PATH` commented out to use `backend/app_data.db`. Set `STATIC_ANALYSIS_ROOT` only to scan a local checkout. The optional `GITHUB_TOKEN` supplies credentials for reviews without a signed-in user.

> The default LLM model is `deepseek/deepseek-chat-v3-0324` (see `app/core/constants.py`). To use a different OpenRouter model, change `OPENROUTER_MODEL`.

### 3. Frontend Setup
Open a second terminal at the repository root.
```bash
cd frontend
npm install
npm run dev
```

### 4. Run the Backend
Return to the first terminal with the backend virtual environment active.
```bash
python run.py
```

### 5. Open the App
Visit **http://127.0.0.1:5173** in your browser. (If you open `localhost`, `main.jsx` redirects to `127.0.0.1` automatically so the browser shares the session cookie with the backend.)

---

## Review evaluation

The [evaluation guide](docs/evaluation.md) covers 56 paired Python and JavaScript cases, saved predictions, live specialist reviews and regression checks. Generate a searchable HTML report offline with Python 3.12.

```bash
cd backend
python -m evaluation validate
python -m evaluation baseline --split all
```

The baseline measures a small rule detector. Live AI evaluation is opt-in and may incur provider charges.

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/` · `/home` | Service info |
| `GET` | `/index` | Minimal HTML landing page |
| `POST` | `/review` | Review a PR (returns structured report) |
| `GET` | `/review/stream?pr_url=...` | Review a PR with SSE streaming |
| `POST` | `/review/chat` | Chat about a completed review |
| | **Auth** | |
| `GET` | `/auth/github/login?prompt=select_account` | Initiate GitHub OAuth (`prompt` forces the account chooser) |
| `GET` | `/auth/github/callback` | OAuth callback handler |
| `GET` | `/auth/me` | Current user info |
| `POST` | `/auth/logout` | Sign out |
| `POST` | `/auth/switch` | Switch GitHub account |
| | **Repositories** | |
| `GET` | `/repos/available` | List accessible GitHub repos |
| `POST` | `/repos/connect` | Connect a repository |
| `GET` | `/repos` | List connected repos |
| `GET` | `/repos/{id}/sync` | Sync status |
| `GET` | `/repos/{id}/pulls` | List PRs for a repo |
| `DELETE` | `/repos/{id}` | Disconnect repo |

### Repository pagination

Both `GET /repos/available` and `GET /repos/{id}/pulls` accept a one-based `page` and return `has_next` from GitHub’s pagination links. Repository search filters the requested page. The pull request endpoint accepts `state=open`, `state=closed` or `state=all`.

### Example: Review a PR

In the browser, choose **Quick Review** and enter a GitHub PR URL or `owner/repo #42`. The same form opens from a connected repository. Preview mode is selected by default. Check **Submit the review to GitHub** only if you want the app to approve the PR or request changes. Choose **Export PDF**, **Export Markdown** or **Export JSON** to download a report. The [review guide](docs/reviews.md) covers themes, side-by-side code comparisons and history filters.

Direct API calls retain the original posting default. For a preview, pass `post_to_github=false` in the streaming query or use the JSON body below. A preview still fetches the diff and sends it to the configured model provider.

If a specialist fails, the report lists its name in `failed_agents` and the app skips submission. If all specialists fail, the review stops. A GitHub write failure appears separately in `github_error`.

```bash
curl -X POST http://127.0.0.1:8000/review \
  -H "Content-Type: application/json" \
  -d '{"pr_url": "https://github.com/owner/repo/pull/42", "post_to_github": false}'
```

---

## 📁 Project Structure

```
├── backend/
│   ├── app/
│   │   ├── agents/              # AI specialist agents
│   │   │   ├── security_agent.py
│   │   │   ├── quality_agent.py
│   │   │   ├── performance_agent.py
│   │   │   ├── testing_agent.py
│   │   │   ├── architecture_agent.py
│   │   │   └── summary_agent.py
│   │   ├── api/routes/          # FastAPI route handlers
│   │   │   ├── auth_routes.py
│   │   │   ├── repo_routes.py
│   │   │   ├── review_routes.py
│   │   │   ├── health_routes.py
│   │   │   └── home_routes.py
│   │   ├── core/                # Config, constants, logging
│   │   │   ├── config.py
│   │   │   ├── constants.py
│   │   │   └── logging.py
│   │   ├── db/                  # Database models & connection
│   │   │   ├── models.py        # User, Repository, SyncJob
│   │   │   └── database.py
│   │   ├── github/              # GitHub API integration
│   │   │   ├── fetch_pr.py      # Fetch PR diff
│   │   │   ├── review_pr.py     # Post PR review (REQUEST_CHANGES / APPROVE)
│   │   │   └── github_client.py
│   │   ├── graph/               # LangGraph workflow
│   │   │   ├── workflow.py      # StateGraph definition
│   │   │   ├── nodes.py         # Node functions
│   │   │   └── edges.py         # Graph edges
│   │   ├── models/              # Pydantic models
│   │   │   ├── state.py         # PRState TypedDict
│   │   │   ├── issue.py         # Issue model
│   │   │   ├── request_models.py
│   │   │   └── response_models.py
│   │   ├── prompts/             # LLM prompt templates
│   │   ├── services/            # Business logic layer
│   │   │   ├── review_service.py        # sync + SSE pipeline entry points
│   │   │   ├── diff_parser_service.py   # diff → changed files / +/- line counts
│   │   │   ├── llm_service.py           # prompt loading + LLM calls
│   │   │   ├── issue_service.py         # merge_issues()
│   │   │   ├── review_message_service.py # builds the GitHub PR review body
│   │   │   ├── auth_service.py          # JWT session + OAuth state cookies
│   │   │   ├── crypto_service.py        # Fernet token encryption
│   │   │   ├── sync_service.py          # background repo sync jobs
│   │   │   └── github_oauth_service.py  # OAuth flow + GitHub API helpers
│   │   ├── static_analysis/     # Static analysis runners
│   │   │   ├── bandit_runner.py          # pipeline: Semgrep + Bandit + Pylint,
│   │   │   ├── pylint_runner.py          #   enabled via STATIC_ANALYSIS_ROOT
│   │   │   ├── semgrep_runner.py
│   │   │   ├── shared/                   # language detector + tool registry
│   │   │   │   ├── detector.py           #   (used by tests; not wired into the
│   │   │   │   ├── registry.py           #    pipeline yet)
│   │   │   │   └── semgrep_runner.py
│   │   │   ├── python/                   # registry variants of bandit/pylint
│   │   │   ├── javascript/eslint_runner.py
│   │   │   ├── java/spotbugs_runner.py
│   │   │   ├── csharp/roslyn_runner.py
│   │   │   └── sql/sqlfluff_runner.py
│   │   ├── utils/               # Helpers, LLM client, parser
│   │   └── visualizer/          # Report builders
│   │       ├── review_output.py
│   │       ├── folder_tree.py
│   │       └── issue_mapper.py
│   ├── tests/                   # Unit tests (unittest-style, pytest-compatible)
│   └── run.py                   # Entry point
├── frontend/
│   ├── index.html               # HTML shell (fonts, root div)
│   ├── vite.config.js           # Vite dev server pinned to 127.0.0.1:5173
│   ├── package.json
│   ├── src/
│   │   ├── components/          # React components
│   │   │   ├── Header.jsx
│   │   │   ├── LoginButton.jsx
│   │   │   ├── RepoConnect.jsx
│   │   │   ├── RepoList.jsx
│   │   │   ├── PullRequestList.jsx
│   │   │   ├── ReviewForm.jsx
│   │   │   └── ReviewDashboard.jsx   # SSE stream + score ring + AI chat
│   │   ├── context/AuthContext.jsx   # login / logout / switch-account state
│   │   ├── api.js               # API client (API_BASE + fetch wrapper)
│   │   ├── App.jsx              # Root component
│   │   ├── main.jsx             # Entry point (localhost → 127.0.0.1 redirect)
│   │   └── styles.css           # Design system
│   ├── public/fonts/            # Static assets
│   └── dist/                    # Production build output
└── package.json                 # Root workspace
```

---

## 📊 Quality Score Calculation

The dashboard displays a **dynamic quality score** (0-100) computed from issue severity:

```
score = max(0, 100 - (criticalCount × 15 + warningCount × 8 + hintCount × 3))
```

| Score Range | Label |
|-------------|-------|
| 90-100      | Excellent |
| 75-89       | Good |
| 50-74       | Fair |
| 0-49        | Needs Work |

---

## 🧪 Testing

From the repository root with the backend virtual environment active, run the unit tests.

```bash
cd backend
python -m unittest discover -s tests -v
```

Tests cover:
- **Graph workflow** — LangGraph state transitions and agent execution
- **API routes** — FastAPI endpoint responses and error handling
- **GitHub integration** — PR fetching, diff parsing, review posting
- **Static analysis** — Runner output parsing and edge cases
- **Agent response parsing** — LLM output to Issue model conversion

---

## 🧩 Extensibility

### Add a New Agent
1. Create `app/agents/my_agent.py` with an async function accepting `state`
2. Add a prompt template in `app/prompts/my_prompt.txt`
3. Register the agent in `app/graph/nodes.py` (`SPECIALIST_AGENTS` list) and in `stream_pr_review` in `app/services/review_service.py`
4. Add the issue field to `PRState` in `app/models/state.py`
5. Merge in `app/services/issue_service.py`

### Add a New Static Analysis Tool
1. Create a runner in `app/static_analysis/<lang>/<tool>_runner.py`
2. Register it in `app/static_analysis/shared/registry.py` (language → tool mapping)
3. Create an issue mapper in `app/visualizer/issue_mapper.py`
4. Integrate in `app/graph/nodes.py` (graph workflow) or `app/services/review_service.py` (streaming)

---

## 📄 License

MIT

---

<div align="center">
  <sub>Built with ❤️ for better code reviews</sub>
</div>
