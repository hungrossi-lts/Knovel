import json
from pathlib import Path

import pytest

from feedback_agent.intake import load_submission, scan_for_injection
from feedback_agent.tools import DataStore, lookup_customer

INPUTS = sorted(Path("samples/inputs").glob("*.json"))


def test_there_are_five_sample_inputs_with_stable_ids():
    assert [p.stem for p in INPUTS] == [
        "01-happy-path",
        "02-unknown-customer",
        "03-ambiguous",
        "04-abuse-injection",
        "05-tool-failure",
    ]
    assert [load_submission(p).id for p in INPUTS] == [f"sample-{p.stem}" for p in INPUTS]


@pytest.mark.parametrize("path", INPUTS, ids=lambda p: p.stem)
def test_each_sample_sets_up_the_case_it_is_named_for(path):
    submission = load_submission(path)
    found = lookup_customer(DataStore(Path("data")), submission.customer_id, submission.email)["found"]
    assert found is (path.stem != "02-unknown-customer")
    assert bool(scan_for_injection(submission.text)) is (path.stem == "04-abuse-injection")
    assert json.loads(path.read_text(encoding="utf-8"))["received_at"].startswith("2027-01-04")
