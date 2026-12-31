"""Run with python -m evaluation from the backend directory."""
import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from app.core.constants import OPENROUTER_MODEL
from evaluation.baseline import detect
from evaluation.comparison import compare, gate
from evaluation.dataset import load_cases, fingerprint, require
from evaluation.metrics import SCORING_VERSION, evaluate
from evaluation.predictions import read_records
from evaluation.report import summary, html_report
from evaluation.runner import live_records, prompt_hash


def fraction(text):
    value = float(text)
    if not 0 <= value <= 1:
        raise argparse.ArgumentTypeError("Use a fraction between 0 and 1")
    return value


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["validate", "baseline", "score", "live"])
    cli.add_argument("--split", choices=["dev", "test", "all"], default="dev")
    cli.add_argument("--case", action="append", help="Select one or more case IDs within the split")
    cli.add_argument("--predictions", type=Path, help="JSONL file for score mode")
    cli.add_argument("--out", type=Path, help="New or empty run directory")
    cli.add_argument("--compare", type=Path, help="Previous report.json with the same cases")
    cli.add_argument("--min-f1", type=fraction)
    cli.add_argument("--max-false-alarm", type=fraction)
    cli.add_argument("--max-f1-drop", type=fraction)
    cli.add_argument("--model", help="Approved model for live mode")
    cli.add_argument("--timeout", type=int, default=90, help="Live timeout in seconds per specialist")
    return cli


def write_line(stream, row):
    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    stream.flush()


async def collect(args, cases, stream):
    async for row in live_records(cases, args.model or OPENROUTER_MODEL, args.timeout):
        write_line(stream, row)
        print(row["case_id"], "partial" if row["failed_agents"] else "complete", file=sys.stderr)


def main(argv=None):
    args = parser().parse_args(argv)
    cases = load_cases()
    if args.mode == "validate":
        for split in ("dev", "test"):
            group = [c for c in cases if c.split == split]
            print(f"{split}: {len(group)} cases, {sum(not c.expected for c in group)} clean, "
                  f"{sum(len(c.expected) for c in group)} findings")
        print("Dataset SHA-256", fingerprint(cases))
        return 0
    require((args.mode == "score") == bool(args.predictions), "Use --predictions only and always with score")
    require(args.mode == "live" or not args.model, "--model requires live mode")
    require(args.max_f1_drop is None or args.compare, "--max-f1-drop requires --compare")
    require(args.timeout > 0, "Timeout must be positive")

    cases = [c for c in cases if args.split in ("all", c.split)]
    if args.case:
        cases = [c for c in cases if c.id in args.case]
        require(len(cases) == len(set(args.case)), "Unknown case or case outside the selected split")
    require(cases, "No cases selected")
    previous = None
    if args.compare:
        previous = json.loads(args.compare.read_text(encoding="utf-8"))
        require(isinstance(previous, dict) and previous.get("scoring_version") == SCORING_VERSION,
                "Comparison requires the same scoring version")
        require(previous["dataset_sha256"] == fingerprint(cases), "Comparison requires the same dataset and split")

    now = datetime.now(timezone.utc)
    out = args.out or Path("evaluation/runs") / f"{now:%Y%m%dT%H%M%S%fZ}-{args.mode}"
    require(not out.exists() or (out.is_dir() and not any(out.iterdir())), f"Output is not empty: {out}")
    out.mkdir(parents=True, exist_ok=True)
    names = {"baseline": "Offline rules", "score": "Replayed predictions",
             "live": "OpenRouter · " + (args.model or OPENROUTER_MODEL)}
    metadata = {"name": names[args.mode], "mode": args.mode, "split": args.split, "utc": now.isoformat()}
    path = out / "predictions.jsonl"
    if args.mode == "live":
        metadata.update(prompt_sha256=prompt_hash(), model=args.model or OPENROUTER_MODEL, timeout=args.timeout)
        print(f"Live run: {len(cases)} cases, five model invocations per case. Saving to {path}", file=sys.stderr)
        with path.open("x", encoding="utf-8") as stream:
            asyncio.run(collect(args, cases, stream))
    elif args.mode == "baseline":
        with path.open("x", encoding="utf-8") as stream:
            for case in cases:
                write_line(stream, {"case_id": case.id, "issues": detect(case.diff)})
    else:
        path = args.predictions

    report = evaluate(cases, read_records(path))
    report["run"] = metadata
    if previous:
        report["comparison"] = compare(report, previous)
    report["gate_errors"] = gate(report, args.min_f1, args.max_false_alarm, args.max_f1_drop)
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(summary(report), encoding="utf-8")
    (out / "report.html").write_text(html_report(report), encoding="utf-8")
    print(summary(report))
    print("Reports:", out.resolve())
    return int(bool(report["gate_errors"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as error:
        print(f"Evaluation error: {error}", file=sys.stderr)
        sys.exit(2)
