import json

import pytest

from feedback_agent.cli import main
from feedback_agent.llm import StageError
from feedback_agent.models import ReportStatus
from feedback_agent.runs import load_report
from tests.fakes import FakeLLM, text_msg
from tests.samples import ALL_THREE, BILLING_HIGH, GOOD_DRAFT

HAPPY = ([BILLING_HIGH, GOOD_DRAFT], [ALL_THREE, text_msg("done")])


def fake_factory(parse_results, converse_results):
    return lambda settings, trace, fail_stages: FakeLLM(parse_results, converse_results)


@pytest.fixture
def sample_file(tmp_path):
    path = tmp_path / "input.json"
    path.write_text(
        json.dumps(
            {"id": "sample-01", "text": "I was charged twice this month.", "customer_id": "CUST-1001"}
        ),
        encoding="utf-8",
    )
    return path


def test_run_prints_a_report_and_saves_it(tmp_path, capsys):
    argv = ["run", "--text", "I was charged twice", "--customer-id", "CUST-1001"]
    code = main([*argv, "--runs-dir", str(tmp_path), "--quiet"], llm_factory=fake_factory(*HAPPY))
    out = capsys.readouterr()
    assert code == 0 and "## Suggested actions" in out.out and "Saved to" in out.err
    assert len(list(tmp_path.iterdir())) == 1 and "lookup_customer" not in out.err


def test_trace_is_shown_unless_quiet(tmp_path, capsys):
    argv = ["run", "--text", "Charged twice", "--customer-id", "CUST-1001", "--runs-dir", str(tmp_path)]
    main(argv, llm_factory=fake_factory(*HAPPY))
    captured = capsys.readouterr()
    assert "lookup_customer" in captured.err and "lookup_customer" not in captured.out


@pytest.mark.parametrize(
    "argv", [["run"], ["run", "--text", "a", "--file", "b.json"], [], ["run", "--bogus"]]
)
def test_run_requires_exactly_one_input(argv):
    with pytest.raises(SystemExit) as exit_info:
        main(argv)
    assert exit_info.value.code == 2


def test_empty_text_is_a_one_line_error(capsys, tmp_path):
    assert main(["run", "--text", "   ", "--runs-dir", str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert err.startswith("error: ") and "Traceback" not in err and len(err.splitlines()) == 1


@pytest.mark.parametrize(
    "extra",
    [["--customer-id", "not a token"], ["--email", "nope"], ["--data-dir", "no-such-dir"]],
)
def test_bad_input_is_refused_before_any_model_call(tmp_path, capsys, extra):
    never_called = fake_factory([], [])
    code = main(["run", "--text", "hello", "--runs-dir", str(tmp_path), *extra], llm_factory=never_called)
    assert code == 2 and capsys.readouterr().err.startswith("error: ")
    assert list(tmp_path.iterdir()) == []


def test_metadata_flags_are_refused_with_a_file(tmp_path, sample_file, capsys):
    argv = [
        "run",
        "--file",
        str(sample_file),
        "--customer-id",
        "CUST-1002",
        "--runs-dir",
        str(tmp_path / "r"),
    ]
    assert main(argv, llm_factory=fake_factory([], [])) == 2
    assert "--file" in capsys.readouterr().err


def test_a_failed_run_can_be_run_again_with_the_same_command(tmp_path, sample_file, capsys):
    argv = ["run", "--file", str(sample_file), "--runs-dir", str(tmp_path / "runs"), "--quiet"]
    no_credentials = fake_factory([StageError("classify", "authentication failed")], [])
    assert main(argv, llm_factory=no_credentials) == 0
    assert "needs_manual_triage" in capsys.readouterr().out
    assert main(argv, llm_factory=fake_factory(*HAPPY)) == 0
    assert "pending_review" in capsys.readouterr().out


def test_a_reviewed_run_is_refused_before_any_model_call(tmp_path, sample_file, capsys):
    runs = ["--runs-dir", str(tmp_path / "runs")]
    argv = ["run", "--file", str(sample_file), *runs, "--quiet"]
    assert main(argv, llm_factory=fake_factory(*HAPPY)) == 0
    assert main(["review", "approve", "sample-01", "--reviewer", "dana", *runs]) == 0
    capsys.readouterr()
    assert main(argv, llm_factory=fake_factory([], [])) == 2
    assert "review decision" in capsys.readouterr().err


def test_missing_credentials_still_saves_and_explains(tmp_path, capsys):
    failing = fake_factory([StageError("classify", "authentication: invalid x-api-key")], [])
    code = main(
        ["run", "--text", "Charged twice", "--runs-dir", str(tmp_path), "--quiet"], llm_factory=failing
    )
    out = capsys.readouterr()
    assert code == 0 and "needs_manual_triage" in out.out
    assert "ant auth login" in out.out + out.err and len(list(tmp_path.iterdir())) == 1


def test_fault_flags_reach_the_pipeline(tmp_path, capsys):
    seen = {}

    def factory(settings, trace, fail_stages):
        seen["stages"] = fail_stages
        return FakeLLM(*HAPPY)

    argv = ["run", "--text", "Charged twice", "--customer-id", "CUST-1001", "--runs-dir", str(tmp_path)]
    code = main(
        [*argv, "--quiet", "--fail-tool", "search_policies", "--fail-stage", "report"], llm_factory=factory
    )
    assert code == 0 and seen["stages"] == frozenset({"report"})
    assert "tool_failure" in capsys.readouterr().out


def test_review_flow_through_the_cli(tmp_path, sample_file, capsys):
    runs = ["--runs-dir", str(tmp_path / "runs")]
    assert main(["review", "list", *runs]) == 0
    assert "No reports" in capsys.readouterr().out
    main(["run", "--file", str(sample_file), *runs, "--quiet"], llm_factory=fake_factory(*HAPPY))
    capsys.readouterr()
    assert main(["review", "list", *runs]) == 0
    listing = capsys.readouterr().out
    assert "sample-01" in listing and "pending_review" in listing and "billing_issue" in listing
    assert main(["review", "show", "sample-01", *runs]) == 0
    assert "## Suggested actions" in capsys.readouterr().out
    assert main(["review", "approve", "sample-01", "--reviewer", "dana", *runs]) == 0
    assert "approved" in capsys.readouterr().out
    assert main(["review", "approve", "sample-01", "--reviewer", "dana", *runs]) == 2
    assert "already reviewed" in capsys.readouterr().err
    assert main(["review", "show", "missing", *runs]) == 2
    assert main(["review", "list", *runs]) == 0
    assert "No reports" in capsys.readouterr().out


def test_override_and_reject_through_the_cli(tmp_path, sample_file, capsys):
    runs = ["--runs-dir", str(tmp_path / "runs")]
    main(["run", "--file", str(sample_file), *runs, "--quiet"], llm_factory=fake_factory(*HAPPY))
    assert main(["review", "reject", "sample-01", "--reviewer", "dana", *runs]) == 2
    override = ["review", "override", "sample-01", "--reviewer", "dana", "--action", "Escalate to finance"]
    assert main([*override, *runs]) == 0
    assert "overridden" in capsys.readouterr().out


def test_error_messages_cannot_carry_terminal_escapes(tmp_path, capsys):
    assert main(["run", "--file", str(tmp_path / "a\x1b[2Jb.json"), "--runs-dir", str(tmp_path / "r")]) == 2
    err = capsys.readouterr().err
    assert "\x1b" not in err and err.startswith("error: ")


def test_eval_command_accepts_an_output_folder_and_a_results_file_to_compare(tmp_path):
    from feedback_agent.cli import _build_parser

    args = _build_parser().parse_args(["eval", "--out", str(tmp_path), "--compare", "earlier.jsonl"])
    assert args.out == tmp_path and str(args.compare) == "earlier.jsonl"


def reply_argv(runs, *extra):
    base = ["review", "reply", "sample-01", "--answer", "The second payment.", "--reviewer", "dana"]
    return [*base, *extra, "--runs-dir", str(runs), "--quiet"]


def test_a_customer_reply_is_triaged_again_and_replaces_the_first_report(tmp_path, sample_file, capsys):
    runs = tmp_path / "runs"
    main(
        ["run", "--file", str(sample_file), "--runs-dir", str(runs), "--quiet"],
        llm_factory=fake_factory(*HAPPY),
    )
    capsys.readouterr()
    code = main(reply_argv(runs, "--question", "Which payment?"), llm_factory=fake_factory(*HAPPY))
    out = capsys.readouterr()
    assert code == 0 and "## Conversation with the customer" in out.out and "Which payment?" in out.out
    first, second = load_report(runs, "sample-01"), load_report(runs, "sample-01-r1")
    assert first.status is ReportStatus.superseded and first.superseded_by == "sample-01-r1"
    assert second.status is ReportStatus.pending_review and second.submission.follow_up_of == "sample-01"
    assert second.submission.clarifications[0].answer == "The second payment."
    assert (runs / "sample-01-r1" / "trace.jsonl").is_file()
    assert "superseded by sample-01-r1" in out.err


def test_a_reply_with_no_question_on_record_is_refused_before_any_model_call(tmp_path, sample_file, capsys):
    runs = tmp_path / "runs"
    main(
        ["run", "--file", str(sample_file), "--runs-dir", str(runs), "--quiet"],
        llm_factory=fake_factory(*HAPPY),
    )
    capsys.readouterr()

    def no_model(settings, trace, fail_stages):
        raise AssertionError("the model must not be called")

    assert main(reply_argv(runs), llm_factory=no_model) == 2
    err = capsys.readouterr().err
    assert err.startswith("error: ") and "question" in err and len(err.splitlines()) == 1
    assert load_report(runs, "sample-01").status is ReportStatus.pending_review
    assert sorted(path.name for path in runs.iterdir()) == ["sample-01"]


def test_a_reply_to_an_unknown_report_is_a_one_line_error(tmp_path, capsys):
    assert main(reply_argv(tmp_path, "--question", "Which?")) == 2
    assert capsys.readouterr().err.startswith("error: no report")


def test_an_override_can_say_what_the_category_should_have_been(tmp_path, sample_file, capsys):
    runs = tmp_path / "runs"
    main(
        ["run", "--file", str(sample_file), "--runs-dir", str(runs), "--quiet"],
        llm_factory=fake_factory(*HAPPY),
    )
    argv = ["review", "override", "sample-01", "--reviewer", "dana", "--action", "Call them"]
    assert main([*argv, "--category", "churn_risk", "--urgency", "critical", "--runs-dir", str(runs)]) == 0
    last = load_report(runs, "sample-01").reviews[-1]
    assert (last.correct_category, last.correct_urgency) == ("churn_risk", "critical")


def test_an_approval_takes_no_correction_flags(tmp_path):
    with pytest.raises(SystemExit):
        main(["review", "approve", "sample-01", "--reviewer", "dana", "--category", "praise"])


def test_corrections_are_exported_as_test_cases(tmp_path, sample_file, capsys):
    runs, out_file = tmp_path / "runs", tmp_path / "cases.jsonl"
    main(
        ["run", "--file", str(sample_file), "--runs-dir", str(runs), "--quiet"],
        llm_factory=fake_factory(*HAPPY),
    )
    main(
        [
            "review",
            "reject",
            "sample-01",
            "--reviewer",
            "dana",
            "--note",
            "Leaving",
            "--category",
            "churn_risk",
            "--runs-dir",
            str(runs),
        ]
    )
    capsys.readouterr()
    assert main(["review", "corrections", "--out", str(out_file), "--runs-dir", str(runs)]) == 0
    assert "1 test case" in capsys.readouterr().out
    (line,) = out_file.read_text(encoding="utf-8").splitlines()
    case = json.loads(line)
    assert case["id"] == "sample-01" and case["expected_category"] == "churn_risk"


def run_sample(runs, sample_file, capsys):
    main(
        ["run", "--file", str(sample_file), "--runs-dir", str(runs), "--quiet"],
        llm_factory=fake_factory(*HAPPY),
    )
    capsys.readouterr()


def test_a_follow_up_that_fails_leaves_the_first_report_in_the_queue_and_can_be_retried(
    tmp_path, sample_file, capsys
):
    runs = tmp_path / "runs"
    run_sample(runs, sample_file, capsys)
    failing = fake_factory([StageError("classify", "authentication failed")], [])
    assert main(reply_argv(runs, "--question", "Which payment?"), llm_factory=failing) == 0
    err = capsys.readouterr().err
    assert "stays in the queue" in err and "superseded" not in err
    first = load_report(runs, "sample-01")
    assert first.status is ReportStatus.pending_review and first.superseded_by is None
    assert load_report(runs, "sample-01-r1").status is ReportStatus.needs_manual_triage

    assert main(reply_argv(runs, "--question", "Which payment?"), llm_factory=fake_factory(*HAPPY)) == 0
    assert load_report(runs, "sample-01").superseded_by == "sample-01-r1"
    retried = load_report(runs, "sample-01-r1")
    assert retried.status is ReportStatus.pending_review and len(retried.submission.clarifications) == 1


def fail_a_follow_up(runs, sample_file, capsys):
    run_sample(runs, sample_file, capsys)
    failing = fake_factory([StageError("classify", "authentication failed")], [])
    main(reply_argv(runs, "--question", "Which payment?"), llm_factory=failing)
    capsys.readouterr()


def test_a_failed_follow_up_attempt_is_not_a_second_entry_in_the_queue(tmp_path, sample_file, capsys):
    runs = tmp_path / "runs"
    fail_a_follow_up(runs, sample_file, capsys)
    assert main(["review", "list", "--runs-dir", str(runs)]) == 0
    listed = capsys.readouterr().out
    assert "sample-01 " in listed and "sample-01-r1" not in listed


def test_a_failed_follow_up_attempt_cannot_be_decided_so_the_reply_can_still_be_sent_again(
    tmp_path, sample_file, capsys
):
    runs = tmp_path / "runs"
    fail_a_follow_up(runs, sample_file, capsys)
    reject = ["review", "reject", "sample-01-r1", "--reviewer", "dana", "--note", "failed run"]
    assert main([*reject, "--runs-dir", str(runs)]) != 0
    err = capsys.readouterr().err
    assert "failed attempt" in err and "sample-01" in err and len(err.splitlines()) == 1
    assert load_report(runs, "sample-01-r1").status is ReportStatus.needs_manual_triage

    assert main(reply_argv(runs, "--question", "Which payment?"), llm_factory=fake_factory(*HAPPY)) == 0
    assert load_report(runs, "sample-01").superseded_by == "sample-01-r1"


def test_a_failed_follow_up_attempt_cannot_be_answered_in_place_of_the_first_report(
    tmp_path, sample_file, capsys
):
    runs = tmp_path / "runs"
    fail_a_follow_up(runs, sample_file, capsys)

    def no_model(settings, trace, fail_stages):
        raise AssertionError("the model must not be called")

    argv = [arg if arg != "sample-01" else "sample-01-r1" for arg in reply_argv(runs, "--question", "Which?")]
    assert main(argv, llm_factory=no_model) != 0
    assert "failed attempt" in capsys.readouterr().err


def test_a_follow_up_never_overwrites_an_unrelated_run_with_the_same_id(tmp_path, sample_file, capsys):
    runs = tmp_path / "runs"
    run_sample(runs, sample_file, capsys)
    other = tmp_path / "other.json"
    other.write_text(json.dumps({"id": "sample-01-r1", "text": "My dashboard is down"}), encoding="utf-8")
    main(["run", "--file", str(other), "--runs-dir", str(runs), "--quiet"], llm_factory=fake_factory(*HAPPY))
    capsys.readouterr()

    def no_model(settings, trace, fail_stages):
        raise AssertionError("the model must not be called")

    assert main(reply_argv(runs, "--question", "Which payment?"), llm_factory=no_model) == 2
    assert "sample-01-r1" in capsys.readouterr().err
    assert load_report(runs, "sample-01-r1").submission.text == "My dashboard is down"
    assert load_report(runs, "sample-01").status is ReportStatus.pending_review


def test_a_superseded_report_cannot_be_run_again(tmp_path, sample_file, capsys):
    runs = tmp_path / "runs"
    run_sample(runs, sample_file, capsys)
    main(reply_argv(runs, "--question", "Which payment?"), llm_factory=fake_factory(*HAPPY))
    capsys.readouterr()

    def no_model(settings, trace, fail_stages):
        raise AssertionError("the model must not be called")

    assert main(["run", "--file", str(sample_file), "--runs-dir", str(runs)], llm_factory=no_model) == 2
    assert "follow-up" in capsys.readouterr().err
    assert load_report(runs, "sample-01").superseded_by == "sample-01-r1"


def test_the_export_says_how_many_corrections_it_left_out(tmp_path, sample_file, capsys):
    runs = tmp_path / "runs"
    run_sample(runs, sample_file, capsys)
    main(reply_argv(runs, "--question", "Which payment?"), llm_factory=fake_factory(*HAPPY))
    main(
        [
            "review",
            "reject",
            "sample-01-r1",
            "--reviewer",
            "dana",
            "--note",
            "No",
            "--category",
            "praise",
            "--runs-dir",
            str(runs),
        ]
    )
    capsys.readouterr()
    assert (
        main(["review", "corrections", "--out", str(tmp_path / "cases.jsonl"), "--runs-dir", str(runs)]) == 0
    )
    out = capsys.readouterr().out
    assert "Wrote 0 test cases" in out and "Left out 1 corrected report" in out
