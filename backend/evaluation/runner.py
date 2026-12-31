"""Only the explicit live command imports the provider or reads its credentials."""
import asyncio
import hashlib
from time import perf_counter

from app.core.constants import OPENROUTER_MODEL, SUPPORTED_CATEGORIES
from app.services.diff_parser_service import parse_diff_files
from app.utils.helpers import default_pr_state, load_prompt
from evaluation.predictions import normalize


def prompt_hash():
    text = [load_prompt(category.lower()) for category in SUPPORTED_CATEGORIES]
    return hashlib.sha256("\0".join(text).encode()).hexdigest()


async def review_one(diff, model, timeout, agents):
    """Run the production specialists without GitHub, history, summary, or a local checkout."""
    state = default_pr_state("", diff, parse_diff_files(diff))
    state["preferences"] = {"models": {name: model for name in agents}}
    start = perf_counter()

    async def invoke(name, agent):
        result = await asyncio.wait_for(agent(state), timeout=timeout)
        return [normalize(issue.model_dump()) for issue in result[name + "_issues"]]

    responses = await asyncio.gather(
        *(invoke(name, agent) for name, agent in agents.items()), return_exceptions=True
    )
    failed = []
    issues = []
    for name, response in zip(agents, responses, strict=True):
        if isinstance(response, BaseException):
            failed.append(name)
        else:
            issues.extend(response)
    return {"issues": issues, "failed_agents": failed, "elapsed_ms": round((perf_counter() - start) * 1000, 2)}


async def live_records(cases, model=OPENROUTER_MODEL, timeout=90):
    from app.core.config import OPENROUTER_API_KEY
    if not OPENROUTER_API_KEY:
        raise ValueError("Live evaluation needs OPENROUTER_API_KEY")
    from app.graph.nodes import SPECIALIST_AGENTS
    from app.services.preferences import available_models

    if model not in available_models():
        raise ValueError("Choose the default model or configure REVIEW_MODELS on the server")
    agents = {agent.__name__.removesuffix("_agent"): agent for agent in SPECIALIST_AGENTS}
    if set(agents) != {name.lower() for name in SUPPORTED_CATEGORIES}:
        raise ValueError("The specialist registry differs from the evaluation categories")
    for case in cases:
        result = await review_one(case.diff, model, timeout, agents)
        yield {"case_id": case.id, **result}
