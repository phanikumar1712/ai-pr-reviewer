# Reviewing a pull request

Sign in with GitHub, then use **Quick Review** or select a connected repository and choose **AI Review**. The browser defaults to preview. Both preview and submission send the diff to the configured model provider.

## Themes and code comparison

The first visit follows the browser's light or dark preference. Use the sun or moon button in either header to switch themes. The browser remembers the selection on this device when local storage is available.

When a finding includes both snippets, the dashboard aligns the original code and suggested fix side by side. Highlighted rows show changes. Numbers are relative to each snippet. Use the finding's line label for the actual file location. Choose **Stack snippets** for more horizontal space. Large rewrites that exceed the comparison limit display stacked automatically.

## Downloading a report

Use **Export PDF** for a paginated document, **Export Markdown** for text with fenced code examples, or **Export JSON** for the full structured payload, including any generated patches. PDF and Markdown include the summary, available risk assessment, completion warnings and findings from every file, even if a dashboard filter hides some findings. Downloads are generated in your browser. The first PDF download loads the renderer and embedded fonts. Exported files may contain private source code.

## History

Signed-in reviews appear under **Review history**. Refresh to see automatic runs. Open a saved report to inspect it without fetching the PR, running agents or submitting another review. Delete removes the local snapshot only. Disconnecting a repository removes automatic review settings and keeps existing reports.

Search across all pages by repository name, owner or pull request number. For example, enter `team/demo #42` to narrow the results to one pull request. Combine the search with source (manual or webhook), completion status and whether findings were reported. Opening and closing a report keeps your search and page. **Clear filters** returns to the newest reviews.

The server creates the new SQLite tables at startup. Report content is encrypted with a key derived from `SESSION_SECRET`. Set a unique value before use and keep it stable. Repository names, revisions, timestamps and counts are stored as searchable metadata. Saved reports can contain private code. Signed-out reviews are not saved.

## Incremental previews

Select **Review changes since my last complete review**. The app compares the latest complete, untruncated revision for this user and PR with the current head. A new descendant revision gets a diff-only review. Check the two commit IDs above the findings. The report covers that range only, so it has no overall PR score. Unchanged revisions skip model calls. Missing or divergent history falls back to a full preview. Incremental mode never posts, even on fallback.

## Inline comments and fixes

For a signed-in full review, choosing **Submit the review to GitHub** can approve the PR or request changes. The app checks the current head again and pins submission to the reviewed revision. Up to 30 matches become inline comments. All findings remain in the review body. Failed specialists, truncated input or an outdated head prevent submission.

A finding must match a unique snippet spanning an added line in the diff. Open **Preview AI patch** when a matching replacement is available. Each patch targets the original reviewed head independently. Inspect generated changes and test them locally. In a clean checkout of the reviewed revision, check applicability first.

```sh
git apply --check path/to/fix.patch
```

If the patch looks correct and passes the check, apply it with `git apply path/to/fix.patch`. The app never applies or pushes fixes. A patch can still require manual editing, especially after other changes or when the model proposes a larger replacement.

## Review API

Use the signed-in session cookie for account features. Direct review requests retain the existing posting default. Set `post_to_github=false` explicitly to preview.

| Endpoint | Behavior |
| --- | --- |
| `GET /reviews?page=1` | Newest first, ten per page with `has_next` |
| `GET /reviews/{id}` | Saved report and PR identity |
| `DELETE /reviews/{id}` | Remove your saved report |
| `POST /review` | Add `"incremental": true` to the request body for a comparison. HTTP 409 indicates no changes. |
| `GET /review/stream` | Add `incremental=true` to the query. The terminal event is `complete`, `unchanged` or `error`. |

See [GitHub review payloads](https://docs.github.com/en/rest/pulls/reviews) and [commit comparisons](https://docs.github.com/en/rest/commits/commits#compare-two-commits).

## Repository review settings

Expand a connected repository and open **Review settings**. Enter up to 2,000 characters of conventions and choose **Save settings**. For example, ask reviewers to check that every new API endpoint includes a permissions test. These instructions guide all five specialists in your manual and automatic reviews. They do not enforce a merge policy.

Settings belong to your connection. Another user reviewing the same repository has separate settings. **Reset defaults** removes your rules and model overrides. The next incremental request runs a full preview if the settings differ from your last complete review. Changing settings does not trigger a review by itself.

The backend encrypts saved settings with the session secret. Rules are sent to the selected model providers and can be reflected in generated text. Never put credentials in rules.

### Model selection

The server uses its existing OpenRouter model unless an administrator adds a comma-separated list of additional model IDs to `REVIEW_MODELS` in `backend/.env` and restarts the backend. Use model IDs available to the configured OpenRouter account. Pricing and data handling can vary by model.

Each specialist and the summary agent can use an independent override. Chat keeps the server default. If an override is removed from the server list, that agent returns to the default. The report records model overrides and whether custom rules were enabled. If summary generation fails, a count-only summary preserves the specialist findings.

### Settings API

Authenticated clients can use `GET /repos/{repo_id}/settings` to read the preferences, agent names and enabled models. PUT replaces both settings fields and DELETE restores the defaults.

```json
{
  "rules": "Check new endpoints for permissions tests.",
  "models": {}
}
```

To select a model, map an agent name to an approved model ID in `models`. An omitted agent uses the default.

## Reading the risk assessment

Risk is an advisory label for the findings in a complete review. It does not change GitHub submission behavior. Earlier saved reports without a risk assessment still open normally.

| Rating | Reason |
| --- | --- |
| Unrated | A specialist failed, the diff was truncated, only an incremental range was reviewed, or a finding has an unknown severity. |
| High | At least one critical or high finding. |
| Moderate | No high or critical findings, but at least one medium or warning finding, or five or more findings in total. |
| Low | Fewer than five findings, all low or informational, including zero findings. |

A low rating cannot establish that a change is safe. Use the explanation alongside tests and human review.
