# Automatic PR previews

Automatic reviews are disabled by default. Each enabled connection uses a separate secret. Deliveries can trigger model charges and send PR code to your configured provider, including contributions from forks. Enable only for repositories where that is appropriate.

1. Set a private, stable `SESSION_SECRET` and configure the GitHub OAuth and model credentials in `backend/.env`.
2. Set `WEBHOOK_BASE_URL` to a public HTTPS origin that forwards `POST /hooks/github/{repo_id}` to the backend. Preserve the raw request body and GitHub headers. Only this route needs to be public. Keep the rest of the local API private. Restart the backend.
3. Sign in, expand a connected repository and select **Automatic reviews → Enable automatic reviews**. Copy the displayed endpoint. Select **Reveal secret to copy** and save the secret before refreshing.
4. In the GitHub repository, open **Settings → Webhooks → Add webhook**. Enter the displayed URL and secret. Select `application/json`, keep SSL verification enabled and select the **Pull requests** event. Save the active webhook.
5. Open a non-draft PR or push a commit to one. Use **Refresh status** and **Refresh history** in the app to check progress. No review is submitted to GitHub.

The receiver verifies the raw-body SHA-256 signature and repository name. It accepts `opened`, `reopened`, `synchronize` and `ready_for_review` for open, non-draft PRs. A valid ping is acknowledged without running a review. Repeated deliveries for the same connection, PR and revision are ignored unless the prior run failed.

These jobs use the FastAPI process. A restart can interrupt queued or running jobs. Use a manual preview for a missed run. For a failed job, inspect the backend log and redeliver the event from GitHub after resolving the cause.

To stop new deliveries, disable automatic reviews in the app and remove the GitHub webhook. To rotate a lost secret, disable and re-enable the connection’s automation, then update GitHub. Existing reports remain available.

The account endpoints are `GET`, `POST` and `DELETE /repos/{repo_id}/automation`. Only the enable response contains the secret.

See [GitHub webhook validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries).
