# Reviewing a pull request

Sign in with GitHub, then use **Quick Review** or select a connected repository and choose **AI Review**. The browser defaults to preview. Both preview and submission send the diff to the configured model provider.

## History

Signed-in reviews appear under **Review history**. Refresh to see automatic runs. Open a saved report to inspect it without fetching the PR, running agents or submitting another review. Delete removes the local snapshot only. Disconnecting a repository removes automatic review settings and keeps existing reports.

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
