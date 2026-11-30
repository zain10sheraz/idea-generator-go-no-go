import pytest
from pydantic import ValidationError
from verdict_engine import evaluate, load_config
from verdict_engine.models import Dimension, Stability, Verdict
from verdict_engine.rules import overall_confidence
from verdict_helpers import WORKED_EXAMPLE, make_request, uniform

CFG = load_config()


def verdict_of(**kwargs: object) -> Verdict:
    return evaluate(make_request(**kwargs), CFG).verdict  # type: ignore[arg-type]


# ---- hard gates -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("sources", "platforms", "expected"),
    [
        (2, 2, Verdict.INSUFFICIENT_EVIDENCE),  # too few sources
        (5, 1, Verdict.INSUFFICIENT_EVIDENCE),  # one platform only
        (3, 2, Verdict.GO),  # exactly on the gate
        (0, 0, Verdict.INSUFFICIENT_EVIDENCE),
    ],
)
def test_evidence_gate(sources: int, platforms: int, expected: Verdict) -> None:
    result = evaluate(
        make_request(uniform(4.5), n_sources=sources, n_platforms=platforms), CFG
    )
    assert result.verdict == expected
    if expected == Verdict.INSUFFICIENT_EVIDENCE:
        assert result.gates.evidence.status == "fail"
        assert "Evidence gate failed" in result.reasons[0]


def test_feasibility_gate_states_hours_gap() -> None:
    # available = 10 h/week x 12 weeks = 120 h
    over = evaluate(make_request(uniform(4.5), effort=121), CFG)
    assert over.verdict == Verdict.NO_GO
    assert over.gates.feasibility.status == "fail"
    assert "gap 1 h" in over.gates.feasibility.detail
    assert verdict_of(scores=uniform(4.5), effort=120) == Verdict.GO  # fits exactly


def test_same_idea_different_students() -> None:
    """Project.pdf section 2: GO with 200 free hours, NO-GO with 20."""
    team = make_request(uniform(4.5), hours_per_week=10, weeks=20, effort=150)
    solo = make_request(uniform(4.5), hours_per_week=10, weeks=2, effort=150)
    assert evaluate(team, CFG).verdict == Verdict.GO
    assert evaluate(solo, CFG).verdict == Verdict.NO_GO


def test_risk_gate_names_blocker() -> None:
    result = evaluate(make_request(uniform(4.5), blockers=["stores health records (HIPAA)"]), CFG)
    assert result.verdict == Verdict.NO_GO
    assert "HIPAA" in result.gates.risk.detail
    assert "HIPAA" in result.reasons[0]


def test_duplicate_gate_names_product_and_differentiation_escape() -> None:
    low = make_request({**uniform(4.5), Dimension.DIFFERENTIATION: 2.9}, duplicates=["Notion"])
    result = evaluate(low, CFG)
    assert result.verdict == Verdict.NO_GO
    assert "Notion" in result.gates.duplicate.detail

    ok = make_request({**uniform(4.5), Dimension.DIFFERENTIATION: 3.0}, duplicates=["Notion"])
    assert evaluate(ok, CFG).gates.duplicate.status == "pass"
    assert evaluate(ok, CFG).verdict == Verdict.GO


def test_gate_order_evidence_before_feasibility_before_risk_before_duplicate() -> None:
    everything_wrong = make_request(
        {**uniform(4.5), Dimension.DIFFERENTIATION: 1.0},
        n_sources=1,
        effort=999,
        blockers=["legal"],
        duplicates=["X"],
    )
    assert evaluate(everything_wrong, CFG).verdict == Verdict.INSUFFICIENT_EVIDENCE

    no_evidence_problem = make_request(
        {**uniform(4.5), Dimension.DIFFERENTIATION: 1.0},
        effort=999,
        blockers=["legal"],
        duplicates=["X"],
    )
    r = evaluate(no_evidence_problem, CFG)
    assert r.verdict == Verdict.NO_GO and "Feasibility gate failed" in r.reasons[0]

    r = evaluate(
        make_request(
            {**uniform(4.5), Dimension.DIFFERENTIATION: 1.0}, blockers=["legal"], duplicates=["X"]
        ),
        CFG,
    )
    assert "Risk gate failed" in r.reasons[0]


def test_gate_failure_gives_no_stability_but_all_gates_reported() -> None:
    r = evaluate(make_request(uniform(4.5), effort=999, blockers=["x"]), CFG)
    assert r.stability == Stability.NOT_APPLICABLE
    assert r.sensitivity is None
    assert r.gates.feasibility.status == "fail" and r.gates.risk.status == "fail"


# ---- score thresholds (edges) -------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (3.5, Verdict.GO),  # score 70.0 exactly: "at least T_go"
        (3.4999, Verdict.PIVOT),  # 69.998
        (2.5, Verdict.PIVOT),  # score 50.0 exactly: not below T_no
        (2.4999, Verdict.NO_GO),  # 49.998
        (0.0, Verdict.NO_GO),
        (5.0, Verdict.GO),
    ],
)
def test_threshold_edges(value: float, expected: Verdict) -> None:
    assert evaluate(make_request(uniform(value)), CFG).verdict == expected


def test_score_is_scaled_0_to_100() -> None:
    assert evaluate(make_request(uniform(5.0)), CFG).score == 100.0
    assert evaluate(make_request(uniform(0.0)), CFG).score == 0.0


def test_floor_edges_on_first_five_dimensions() -> None:
    high = uniform(4.5)
    at_floor = evaluate(make_request({**high, Dimension.COMPETITION: 1.5}), CFG)
    assert at_floor.verdict == Verdict.GO  # 1.5 is not below the floor

    below = evaluate(make_request({**high, Dimension.COMPETITION: 1.49}), CFG)
    assert below.score is not None and below.score >= 70
    assert below.verdict == Verdict.PIVOT  # floor breach blocks GO
    assert below.weakest_dimension == Dimension.COMPETITION
    assert "Floor breach" in below.reasons[0]


def test_floor_does_not_apply_to_learning() -> None:
    r = evaluate(make_request({**uniform(5.0), Dimension.LEARNING: 0.0}), CFG)
    assert r.verdict == Verdict.GO


def test_floor_breach_with_low_score_is_no_go() -> None:
    r = evaluate(make_request({**uniform(1.0), Dimension.COMPETITION: 0.5}), CFG)
    assert r.verdict == Verdict.NO_GO


def test_pivot_names_weakest_dimension() -> None:
    r = evaluate(make_request({**uniform(3.0), Dimension.RISK: 1.6}), CFG)
    assert r.verdict == Verdict.PIVOT
    assert r.weakest_dimension == Dimension.RISK
    assert "Weakest dimension: risk" in r.reasons[-1]


# ---- confidence and abstention ------------------------------------------------------------


def test_overall_confidence_formula() -> None:
    assert overall_confidence([0.8] * 6, 5, 5) == pytest.approx(0.7 * 0.8 + 0.3)
    assert overall_confidence([0.8] * 6, 3, 5) == pytest.approx(0.7 * 0.8 + 0.3 * 0.6)
    assert overall_confidence([0.5] * 6, 50, 5) == pytest.approx(0.65)  # source term capped at 1


def test_confidence_edge_exactly_half_is_enough_below_is_not() -> None:
    exactly_half = make_request(uniform(4.5), confidence=2 / 7, n_sources=5)
    r = evaluate(exactly_half, CFG)
    assert r.confidence == 0.5
    assert r.verdict == Verdict.GO

    below = evaluate(make_request(uniform(4.5), confidence=0.28, n_sources=5), CFG)
    assert below.confidence is not None and below.confidence < 0.5
    assert below.verdict == Verdict.INSUFFICIENT_EVIDENCE
    assert "below the minimum" in below.reasons[0]


def test_abstained_score_is_insufficient_evidence_not_a_guess() -> None:
    r = evaluate(make_request({**uniform(4.5), Dimension.RISK: None}), CFG)
    assert r.verdict == Verdict.INSUFFICIENT_EVIDENCE
    assert r.score is None and r.confidence is None
    assert "risk" in r.reasons[0]


def test_score_without_evidence_ids_counts_as_abstention() -> None:
    r = evaluate(
        make_request(uniform(4.5), evidence={Dimension.DEMAND_PAIN: []}),
        CFG,
    )
    assert r.verdict == Verdict.INSUFFICIENT_EVIDENCE
    assert "demand_pain" in r.reasons[0]


def test_request_must_contain_each_dimension_once() -> None:
    req = make_request()
    with pytest.raises(ValidationError, match="missing dimension"):
        type(req).model_validate({**req.model_dump(), "scores": req.model_dump()["scores"][:5]})
    with pytest.raises(ValidationError, match="duplicate dimension"):
        scores = req.model_dump()["scores"]
        type(req).model_validate({**req.model_dump(), "scores": scores[:5] + [scores[0]]})


def test_scores_outside_range_rejected() -> None:
    req = make_request()
    data = req.model_dump()
    data["scores"][0]["score"] = 5.5
    with pytest.raises(ValidationError):
        type(req).model_validate(data)


# ---- determinism and versions -------------------------------------------------------------


def test_same_input_same_output() -> None:
    req = make_request()
    first = evaluate(req, CFG).model_dump_json()
    for _ in range(5):
        assert evaluate(req, CFG).model_dump_json() == first


def test_versions_recorded() -> None:
    r = evaluate(make_request(), CFG)
    assert r.versions["engine"] == "m11@v1"
    assert r.versions["profile_weights"] == "w1"
    assert r.thresholds == {"T_go": 70, "T_no": 50, "floor": 1.5}


def test_worked_example_first_result_is_go() -> None:
    r = evaluate(make_request(WORKED_EXAMPLE), CFG)
    assert r.score == 70.5
    assert r.verdict == Verdict.GO
