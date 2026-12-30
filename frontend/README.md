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

## Review controls

**Quick Review** accepts GitHub PR URLs and shorthand such as `owner/repo #42`. A repository selection fills in the same form. The form starts in preview mode each time and sends an explicit `post_to_github` flag to the streaming endpoint.

The dashboard hides the score for incomplete reports. **Export JSON** includes the repository, PR number and report. Treat exported files as source code because findings can include code snippets.

## Tests

Run `npm test` in the frontend directory to check input validation and score calculations with Node’s test runner.

## Build

```bash
npm run build   # outputs to dist/
```
