import json
import re


def strip_markdown_fences(text: str) -> str:
    cleaned = text.strip()
    match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL | re.IGNORECASE)
    return match.group(1) if match else cleaned


def parse_llm_json_array(content: str) -> list:
    # Only a complete array is a review. A nested [] in an error can look clean.
    data = json.loads(strip_markdown_fences(content))
    if not isinstance(data, list):
        raise ValueError("LLM response is not a JSON array")
    return data
