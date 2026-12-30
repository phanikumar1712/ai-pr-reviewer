# AI PR Reviewer — Frontend

React 18 + Vite frontend for the AI PR Reviewer backend.

## Quick start

```bash
cd frontend
npm install
npm run dev   # serves on http://127.0.0.1:5173
```

The Vite dev server is pinned to `127.0.0.1:5173`, and `src/main.jsx` auto-redirects from
`localhost` to `127.0.0.1`. This makes the app and the FastAPI backend share the same host,
which is required for the httpOnly session cookie to be sent with API calls (the backend runs
at `http://127.0.0.1:8000`, see `src/api.js`).

## Key flows

- **GitHub OAuth sign-in** — redirects to `/auth/github/login`, session resolved via `/auth/me` (`src/context/AuthContext.jsx`)
- **Repo discovery & connection** — `/repos/available` (paginated, searchable) and `POST /repos/connect` (`RepoConnect.jsx`)
- **Connected repos** — `GET /repos` with sync-status polling while `pending`/`syncing` (`RepoList.jsx`)
- **PR listing** — `GET /repos/{id}/pulls?state=open` (`PullRequestList.jsx`)
- **Live review** — SSE `GET /review/stream?pr_url=...` consumed with the browser `EventSource` API; drives the step-tracker, then renders the report (`ReviewDashboard.jsx`)
- **Follow-up Q&A** — `POST /review/chat` ("Ask Review Assistant", `ReviewDashboard.jsx`)

## Build

```bash
npm run build   # outputs to dist/
```
