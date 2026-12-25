"""The scorer must be right before its accuracy number can be trusted."""

import json
from pathlib import Path

import pytest

from app.schemas import JobCreate
from app.uploads import check_file
from evals.score import FIELDS, matches, score

EVALS = Path(__file__).parent.parent / "evals"
KEY = json.loads((EVALS / "answers.json").read_text())


def test_there_are_30_usable_samples_with_answers():
    files = sorted((EVALS / "samples").iterdir())
    assert [f.name for f in files] == sorted(KEY)
    assert len(files) == 30
    for file in files:
        check_file(file.read_bytes())


def test_answer_key_uses_real_fields():
    for sample in KEY.values():
        assert set(sample["answers"]) | set(sample["unclear"]) <= set(FIELDS)
        assert not set(sample["answers"]) & set(sample["unclear"])


@pytest.mark.parametrize(
    ("expected", "actual", "same"),
    [
        ("14 Sample Street, Springfield", "14 sample street Springfield", True),
        ("Clara Sampleby", "Mrs Clara Sampleby", True),
        ("555-0101", "555-0107", False),
        ("Maya Sample", None, False),
        (None, "made up", False),
        (None, None, True),
        (["leak|drip", "tank"], "Water dripping from the tank", True),
        (["leak|drip", "tank"], "Water dripping", False),
    ],
)
def test_matches(expected, actual, same):
    assert matches(expected, actual) is same


def test_score_names_each_kind_of_result():
    key = {
        "unclear": ["phone", "address"],
        "answers": {
            "customer_name": "Maya Sample",
            "problem": ["leak"],
            "appliance": ["oven"],
        },
    }
    job = JobCreate(
        customer_name="Maya Sample",
        phone="555-0101",
        problem="leaking",
        appliance="boiler",
        make_model="invented",
        unclear_fields=["address", "problem", "appliance"],
    )
    results = score(key, job)
    assert results["customer_name"] == "right"
    assert results["address"] == "right"
    assert results["phone"] == "missed flag"
    assert results["problem"] == "extra flag"
    assert results["appliance"] == "wrong, flagged"
    assert results["make_model"] == "wrong, not flagged"
    assert results["email"] == "right"
