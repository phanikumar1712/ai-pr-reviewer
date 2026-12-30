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
- **Live review** — SSE `GET /review/stream?pr_url=...` consumed with the browser `EventSource` API; drives the step-tracker, then renders the report (`hooks/useReviewStream.js`, `ReviewDashboard.jsx`)
- **Follow-up Q&A** — `POST /review/chat` (`ReviewChat.jsx`)

## Finding a pull request

Filter the repository picker by name. The filter applies to each page of GitHub results, so a page with no matches can still have a Next button. Changing the filter returns to page one.

Expand a connected repository with a click, Enter or Space. Choose Open, Closed or All and use the page controls to browse older requests. Changing status returns to the first page. Use Retry if loading fails.

## Review controls

**Quick Review** accepts GitHub PR URLs and shorthand such as `owner/repo #42`. A repository selection fills in the same form. The form starts in preview mode each time and sends an explicit `post_to_github` flag to the streaming endpoint.

Search the dashboard by file path, category, problem or recommendation. Combine the search with a severity filter to narrow the list. Clear filters restores all findings. The score, overall counts and JSON export always cover the full report.

The dashboard hides the score for incomplete reports. **Export JSON** includes the repository, PR number and report. Treat exported files as source code because findings can include code snippets.

## Frontend structure

- `App.jsx` switches between the public landing page, signed-in repositories and a review.
- `ReviewDashboard.jsx` composes progress, findings, insights and chat. `reviewProgress.mjs` maps stream events to visible status changes.
- `styles.css` imports feature styles from `styles/`. Shared controls and colors live in `styles/base.css`. Fonts and icons ship with the build.
- The landing page examples use local sample data. **Report an issue** opens the public GitHub issue tracker. Keep private code and credentials out of public issues.

## Tests and formatting

From `frontend/`, install packages with `npm ci`. Browser tests run against a separate Vite server on port 5198. They mock API requests and need no GitHub credentials or backend.

```bash
npm test
npx playwright install chromium
npm run test:browser
npm run format:check
```

Run `npm run format` to apply the shared formatting rules. Browser tests cover desktop and mobile navigation, review consent, partial results, chat retries, pagination and repository settings.

## Build

```bash
npm run build   # outputs to dist/
```
