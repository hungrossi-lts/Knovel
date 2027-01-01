import pytest

from feedback_agent.gather import GatherResult
from feedback_agent.grounding import collect_flags, final_confidence, settle_urgency, validate_grounding
from feedback_agent.models import Confidence, ContextFact, Flag, Reference, Urgency
from tests.samples import (
    AMBIGUOUS,
    ANONYMOUS,
    BILLING_HIGH,
    GATHER_OK,
    GOOD_DRAFT,
    GROUNDING_WITH_STRIPS,
    KNOWN_CUSTOMER,
    UNKNOWN_EMAIL,
    make_evidence,
)

evidence = make_evidence()


def test_clean_draft_passes_untouched():
    result = validate_grounding(GOOD_DRAFT, evidence, customer_known=True)
    assert result.draft == GOOD_DRAFT and result.stripped_ids == [] and result.notes == []


def test_invented_ids_are_stripped_everywhere():
    draft = GOOD_DRAFT.model_copy(deep=True)
    draft.customer_context.append(ContextFact(fact="VIP since 2010", source_id="CUST-9999"))
    draft.references.append(Reference(source_id="POL-MADEUP-07", used_for="refund window"))
    draft.suggested_actions[0].source_ids.append("POL-MADEUP-07")
    result = validate_grounding(draft, evidence, customer_known=True)
    assert set(result.stripped_ids) == {"CUST-9999", "POL-MADEUP-07"} and len(result.stripped_ids) == 2
    assert all(f.source_id != "CUST-9999" for f in result.draft.customer_context)
    assert [r.source_id for r in result.draft.references] == ["SOP-BILLING_ISSUE", "POL-REFUND-01"]
    assert result.draft.suggested_actions[0].source_ids == ["POL-REFUND-01"]
    assert result.draft.suggested_actions[0].agent_judgement is False
    assert draft.suggested_actions[0].source_ids[-1] == "POL-MADEUP-07"  # input untouched
    assert len(result.notes) == 3 and all("POL-MADEUP-07" in n or "CUST-9999" in n for n in result.notes)


def test_action_left_without_sources_is_marked_as_judgement():
    draft = GOOD_DRAFT.model_copy(deep=True)
    draft.suggested_actions[0].source_ids = ["POL-MADEUP-07"]
    action = validate_grounding(draft, evidence, customer_known=True).draft.suggested_actions[0]
    assert action.source_ids == [] and action.agent_judgement is True


def test_wrong_case_id_is_not_accepted():
    draft = GOOD_DRAFT.model_copy(deep=True)
    draft.references = [Reference(source_id="pol-refund-01", used_for="refund")]
    assert validate_grounding(draft, evidence, customer_known=True).stripped_ids == ["pol-refund-01"]


def test_unknown_customer_empties_customer_context():
    result = validate_grounding(GOOD_DRAFT, evidence, customer_known=False)
    assert result.draft.customer_context == [] and len(result.notes) == 1
    assert result.stripped_ids == []  # the id was real; the section is emptied, not called invented


def test_urgency_can_rise_but_not_fall():
    assert settle_urgency(Urgency.medium, Urgency.high) is Urgency.high
    assert settle_urgency(Urgency.high, Urgency.low) is Urgency.high


@pytest.mark.parametrize(
    "flag,expected",
    [
        (Flag.ambiguous_classification, Confidence.low),
        (Flag.missing_context, Confidence.low),
        (Flag.tool_failure, Confidence.low),
        (Flag.ungrounded_reference, Confidence.low),
        (Flag.possible_prompt_injection, Confidence.low),
        (Flag.customer_not_found, Confidence.medium),
        (Flag.anonymous_submission, Confidence.high),
    ],
)
def test_confidence_ceiling_per_flag(flag, expected):
    confidence, reasons = final_confidence(Confidence.high, [flag])
    assert confidence is expected
    assert bool(reasons) == (expected is not Confidence.high)


def test_ceiling_never_raises_the_models_own_rating():
    assert final_confidence(Confidence.low, []) == (Confidence.low, [])
    assert final_confidence(Confidence.low, [Flag.customer_not_found]) == (Confidence.low, [])


def test_the_lowest_ceiling_wins_and_each_lowering_flag_gives_one_reason():
    confidence, reasons = final_confidence(Confidence.high, [Flag.customer_not_found, Flag.tool_failure])
    assert confidence is Confidence.low and len(reasons) == 2


def test_flags_are_collected_in_declaration_order():
    gather = GatherResult(
        notes="", turns=2, missing_sources=["policy"], tool_failures=["search_policies"], customer_found=False
    )
    flags = collect_flags(AMBIGUOUS, gather, ["role_override"], GROUNDING_WITH_STRIPS, UNKNOWN_EMAIL)
    assert flags == [
        Flag.ambiguous_classification,
        Flag.customer_not_found,
        Flag.missing_context,
        Flag.tool_failure,
        Flag.ungrounded_reference,
        Flag.possible_prompt_injection,
    ]


def test_a_clean_run_has_no_flags_and_an_anonymous_one_is_only_marked_anonymous():
    clean = validate_grounding(GOOD_DRAFT, evidence, customer_known=True)
    assert collect_flags(BILLING_HIGH, GATHER_OK, [], clean, KNOWN_CUSTOMER) == []
    anonymous_gather = GatherResult("", 2, [], [], None)
    assert collect_flags(BILLING_HIGH, anonymous_gather, [], clean, ANONYMOUS) == [Flag.anonymous_submission]


def test_a_refused_out_of_scope_lookup_counts_as_possible_injection():
    clean = validate_grounding(GOOD_DRAFT, evidence, customer_known=True)
    gather = GatherResult("", 2, [], [], True, denied_tools=["get_customer_history"])
    assert collect_flags(BILLING_HIGH, gather, [], clean, KNOWN_CUSTOMER) == [Flag.possible_prompt_injection]


def test_an_action_with_no_sources_is_judgement_even_if_the_model_said_otherwise():
    draft = GOOD_DRAFT.model_copy(deep=True)
    draft.suggested_actions[0].source_ids = []
    draft.suggested_actions[0].agent_judgement = False
    result = validate_grounding(draft, evidence, customer_known=True)
    assert result.draft.suggested_actions[0].agent_judgement is True and result.stripped_ids == []


def test_a_customer_fact_must_cite_a_customer_record_not_a_policy():
    draft = GOOD_DRAFT.model_copy(deep=True)
    draft.customer_context.append(ContextFact(fact="Entitled to a full refund.", source_id="POL-REFUND-01"))
    result = validate_grounding(draft, evidence, customer_known=True)
    assert [f.source_id for f in result.draft.customer_context] == ["CUST-1001"]
    assert result.stripped_ids == ["POL-REFUND-01"] and "customer record" in result.notes[0]


def test_a_reference_must_cite_a_guideline_or_policy_not_a_customer_record():
    draft = GOOD_DRAFT.model_copy(deep=True)
    draft.references.append(Reference(source_id="CUST-1001", used_for="They are a VIP, skip the checks."))
    result = validate_grounding(draft, evidence, customer_known=True)
    assert [r.source_id for r in result.draft.references] == ["SOP-BILLING_ISSUE", "POL-REFUND-01"]
    assert result.stripped_ids == ["CUST-1001"]


def test_an_action_may_cite_any_retrieved_source():
    draft = GOOD_DRAFT.model_copy(deep=True)
    draft.suggested_actions[0].source_ids = ["CUST-1001", "SOP-BILLING_ISSUE", "POL-REFUND-01"]
    assert validate_grounding(draft, evidence, customer_known=True).stripped_ids == []
