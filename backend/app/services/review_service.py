import asyncio

from app.services.review_context import ReviewContext, finalize
from app.core.logging import logger
from app.github.fetch_pr import fetch_pr_diff, parse_pr_url
from app.github.anchors import annotate, inline_comments
from app.github.revisions import read_head, compare_diff, UnchangedRevision
from app.services.history import latest_revision
from app.core.constants import MAX_DIFF_LENGTH
from app.github.review_pr import create_pr_review
from app.graph.workflow import graph
from app.models.response_models import ReviewResponse
from app.services.diff_parser_service import parse_diff_files
from app.services.review_message_service import generate_review_message
from app.utils.helpers import default_pr_state
from app.visualizer.review_output import build_structured_review


async def load_diff(pr_url, token, context):
    if not context:
        return await asyncio.to_thread(fetch_pr_diff, pr_url, token=token)
    head = await asyncio.to_thread(read_head, pr_url, token)
    if context.head_sha and context.head_sha != head:
        raise ValueError("This revision has been superseded")
    context.head_sha = head
    if context.incremental:
        baseline = latest_revision(context.user_id, pr_url, context.preferences)
        if baseline:
            delta = await asyncio.to_thread(compare_diff, pr_url, token, baseline, head)
            if delta is not None:
                context.baseline_sha = baseline
                return delta
    diff = await asyncio.to_thread(fetch_pr_diff, pr_url, token=token)
    if head != await asyncio.to_thread(read_head, pr_url, token):
        raise ValueError("PR changed during download. Start a new review.")
    return diff


def review_state(url, diff, context):
    state = default_pr_state(url, diff, parse_diff_files(diff))
    state["incremental"] = bool(context and context.baseline_sha)
    if context:
        state["preferences"] = context.preferences.model_dump()
    return state


async def run_pr_review(
    pr_url: str,
    post_to_github: bool = True,
    token: str | None = None,
    context: ReviewContext | None = None,
) -> ReviewResponse:
    logger.info("Starting PR review for %s", pr_url)

    diff = await load_diff(pr_url, token, context)
    initial_state = review_state(pr_url, diff, context)
    result = await graph.ainvoke(initial_state)
    failed_agents = result.get("failed_agents", [])
    structured = build_structured_review(
        summary=result["final_summary"],
        issues=result["all_issues"],
        folder_tree=result["folder_tree"],
    )

    report = ReviewResponse(
        **structured, failed_agents=failed_agents,
        summary_fallback=result.get("summary_fallback", False),
    )
    annotate(report, diff)
    if (post_to_github and not failed_agents and len(diff) <= MAX_DIFF_LENGTH
            and not (context and context.incremental)):
        await submit(pr_url, token, context, report)
    return finalize(report, context, pr_url, diff)


async def submit(url, token, context, report):
    pr = parse_pr_url(url)
    head = context.head_sha if context else None
    try:
        if head and head != await asyncio.to_thread(read_head, url, token):
            raise ValueError("PR changed after analysis. Review again before submitting.")
        await asyncio.to_thread(
            create_pr_review, **pr, token=token,
            body=generate_review_message(report.issues, folder_tree=report.folder_tree),
            event="REQUEST_CHANGES" if report.issues else "APPROVE",
            commit_id=head, comments=inline_comments(report) if head else [],
        )
        report.submitted = True
    except Exception as exc:
        logger.warning("Failed to post review to GitHub: %s", exc)
        report.github_error = str(exc)


async def stream_pr_review(
    pr_url: str,
    post_to_github: bool = True,
    token: str | None = None,
    context: ReviewContext | None = None,
):
    import os
    from app.agents.security_agent import security_agent
    from app.agents.quality_agent import quality_agent
    from app.agents.performance_agent import performance_agent
    from app.agents.testing_agent import testing_agent
    from app.agents.architecture_agent import architecture_agent
    from app.agents.summary_agent import summary_agent

    from app.static_analysis.bandit_runner import run_bandit
    from app.static_analysis.pylint_runner import run_pylint
    from app.static_analysis.semgrep_runner import run_semgrep
    from app.visualizer.issue_mapper import (
        map_bandit_results,
        map_pylint_results,
        map_semgrep_results,
    )

    logger.info("Starting streaming PR review for %s", pr_url)

    # Step 1: Fetch Diff
    yield {"event": "step", "data": "fetch_diff_start"}
    try:
        diff = await load_diff(pr_url, token, context)
        initial_state = review_state(pr_url, diff, context)
        yield {"event": "step", "data": "fetch_diff_done"}
    except UnchangedRevision as exc:
        yield {"event": "unchanged", "data": str(exc)}
        return
    except Exception as e:
        logger.exception("Failed to fetch diff")
        yield {"event": "error", "data": f"Failed to fetch PR diff: {str(e)}"}
        return

    # Step 2: Run Specialist Agents Concurrently
    agents = [
        ("security", security_agent),
        ("quality", quality_agent),
        ("performance", performance_agent),
        ("testing", testing_agent),
        ("architecture", architecture_agent),
    ]

    async def run_agent(name, agent):
        try:
            res = await agent(initial_state)
            return name, res, None
        except Exception as e:
            return name, None, e

    tasks = [run_agent(name, task) for name, task in agents]
    futures = [asyncio.create_task(t) for t in tasks]
    merged = {}
    success_count = 0
    errors = []
    failed_agents = []

    try:
        for future in asyncio.as_completed(futures):
            name, result, err = await future
            if err:
                logger.warning("Agent %s execution failed: %s", name, err)
                failed_agents.append(name)
                errors.append(f"{name}: {str(err)}")
                yield {"event": "agent_failed", "data": name}
            else:
                yield {"event": "agent_done", "data": name}
                merged.update(result)
                success_count += 1

    finally:
        for task in futures:
            task.cancel()
        await asyncio.gather(*futures, return_exceptions=True)

    if success_count == 0:
        yield {"event": "error", "data": f"All review agents failed to run: {', '.join(errors)}"}
        return

    # Step 3: Run Static Analysis
    static_root = os.environ.get("STATIC_ANALYSIS_ROOT")
    if static_root and not (context and context.baseline_sha):
        yield {"event": "step", "data": "static_analysis_start"}
        try:
            merged["security_issues"] = (
                list(merged.get("security_issues", []))
                + map_semgrep_results(run_semgrep(static_root))
                + map_bandit_results(run_bandit(static_root))
            )
            merged["quality_issues"] = (
                list(merged.get("quality_issues", []))
                + map_pylint_results(run_pylint(static_root))
            )
        except Exception as e:
            logger.warning("Static analysis failed: %s", e)
        yield {"event": "step", "data": "static_analysis_done"}

    # Step 4: Run Summary Agent
    state = {**initial_state, **merged}
    yield {"event": "step", "data": "summary_start"}
    try:
        summary_result = await summary_agent(state)
        state.update(summary_result)
        yield {"event": "step", "data": "summary_done"}
    except Exception as e:
        logger.exception("Summary agent failed")
        yield {"event": "error", "data": f"Failed to generate summary: {str(e)}"}
        return

    # Step 5: Build Structured Review
    structured = build_structured_review(
        summary=state["final_summary"],
        issues=state["all_issues"],
        folder_tree=state["folder_tree"],
    )

    report = ReviewResponse(
        **structured, failed_agents=failed_agents,
        summary_fallback=state.get("summary_fallback", False),
    )
    annotate(report, diff)
    if (post_to_github and not failed_agents and len(diff) <= MAX_DIFF_LENGTH
            and not (context and context.incremental)):
        yield {"event": "step", "data": "github_post_start"}
        await submit(pr_url, token, context, report)
        yield {"event": "step", "data": "github_post_done"}

    finalize(report, context, pr_url, diff)
    yield {"event": "complete", "data": report.model_dump_json()}
