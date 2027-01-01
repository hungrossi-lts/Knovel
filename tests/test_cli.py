import json

import pytest

from feedback_agent.cli import main
from feedback_agent.llm import StageError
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
