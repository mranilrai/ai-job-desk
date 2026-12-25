"""Reads the 30 samples with the real Claude and compares them with the answer key.

This costs money. Run from the api folder: python -m evals.score
Every field of every sample counts once:
- expected unclear: right if it was flagged for a person to check
- expected empty:   right if it is empty
- otherwise:        right if the value matches and it was not flagged
"""

import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from app import reader
from app.schemas import JobCreate, JobFields
from app.uploads import check_file

HERE = Path(__file__).parent
FIELDS = list(JobFields.model_fields)


def plain(value: str) -> str:
    """Ignores capitals, punctuation, extra spaces and titles such as Mrs."""
    words = re.sub(r"[^\w]+", " ", value.lower()).split()
    return " ".join(w for w in words if w not in {"mr", "mrs", "ms"})


def matches(expected: str | list[str] | None, actual: str | None) -> bool:
    if expected is None or actual is None:
        return expected is None and actual is None
    if isinstance(expected, str):
        return plain(expected) == plain(actual)
    # A list means: each entry must appear, where a|b accepts either word.
    return all(any(w in actual.lower() for w in e.split("|")) for e in expected)


def score(key: dict, job: JobCreate) -> dict[str, str]:
    """Gives each field one result: right, wrong, missed or extra flag."""
    results = {}
    for field in FIELDS:
        flagged = field in job.unclear_fields
        if field in key["unclear"]:
            results[field] = "right" if flagged else "missed flag"
        elif not matches(key["answers"].get(field), getattr(job, field)):
            results[field] = "wrong, flagged" if flagged else "wrong, not flagged"
        else:
            results[field] = "extra flag" if flagged else "right"
    return results


def read_sample(name: str) -> tuple[str, reader.ReadResult | None, float]:
    checked = check_file((HERE / "samples" / name).read_bytes())
    start = time.monotonic()
    try:
        result = reader.read_file(checked.claude_block)
    except reader.CannotRead as error:
        print(f"{name}: could not be read ({error})")
        result = None
    return name, result, time.monotonic() - start


def main() -> None:
    key = json.loads((HERE / "answers.json").read_text())
    try:
        with ThreadPoolExecutor(4) as pool:
            reads = list(pool.map(read_sample, key))
    except reader.ReaderNotSetUp:
        sys.exit("No working Claude key. Add ANTHROPIC_API_KEY to api/.env first.")
    except reader.ReaderUnavailable:
        sys.exit("Claude is not available now. Nothing was scored. Try again later.")

    totals, by_field, details = Counter(), {f: Counter() for f in FIELDS}, {}
    for name, result, _ in reads:
        # A file that could not be read counts as wrong in every field.
        results = (
            score(key[name], result.job) if result else dict.fromkeys(FIELDS, "unread")
        )
        for field, outcome in results.items():
            totals[outcome] += 1
            by_field[field][outcome] += 1
            if outcome != "right":
                value = getattr(result.job, field) if result else None
                details.setdefault(name, {})[field] = {"result": outcome, "read": value}

    good = [result for _, result, _ in reads if result]
    seconds = sorted(seconds for _, _, seconds in reads)
    count = sum(totals.values())
    report = {
        "date": date.today().isoformat(),
        "models": dict(Counter(result.model for result in good)),
        "samples": len(reads),
        "samples_all_right": len(reads) - len(details),
        "fields_right": f"{totals['right']} of {count}",
        "fields_right_percent": round(100 * totals["right"] / count, 1),
        "results": dict(totals),
        "right_by_field": {
            f: f"{c['right']} of {len(reads)}" for f, c in by_field.items()
        },
        "median_seconds": round(seconds[len(seconds) // 2], 1),
        "input_tokens": sum(result.input_tokens for result in good),
        "output_tokens": sum(result.output_tokens for result in good),
        "not_right": details,
    }
    text = json.dumps(report, indent=2, ensure_ascii=False)
    (HERE / "result.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
