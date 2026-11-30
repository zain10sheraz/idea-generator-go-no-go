import pytest
from verdict_engine import evaluate, load_config
from verdict_engine.core import apply_overrides
from verdict_engine.models import (
    AcceptedObjection,
    Dimension,
    Stability,
    Verdict,
    WhatIfOverrides,
)
from verdict_engine.rules import classify, weighted_score
from verdict_engine.sensitivity import least_confident, perturb_weights
from verdict_helpers import WORKED_EXAMPLE, make_request, uniform

CFG = load_config()
PORTFOLIO = CFG.weights[[g for g in CFG.weights if g.value == "portfolio"][0]]


# ---- Project.pdf 5.4 worked example, numbers re-derived by the engine -----------------------


def test_worked_example_step2_feasibility_weight_down_20_percent() -> None:
    shifted = perturb_weights(PORTFOLIO, Dimension.FEASIBILITY, 0.8)
    assert shifted[Dimension.FEASIBILITY] == pytest.approx(20)
    assert sum(shifted.values()) == pytest.approx(100)
    # the 5 freed points are shared over the others in proportion (x 80/75)
    assert shifted[Dimension.LEARNING] == pytest.approx(20 * 80 / 75)
    score = weighted_score(shifted, WORKED_EXAMPLE)
    assert score == pytest.approx(69.8667, abs=1e-3)  # PDF: "about 69.9"
    assert classify(score, WORKED_EXAMPLE, CFG.thresholds) == Verdict.PIVOT


def test_worked_example_card_says_go_borderline_and_names_the_flip() -> None:
    r = evaluate(make_request(WORKED_EXAMPLE), CFG)
    assert r.verdict == Verdict.GO
    assert r.stability == Stability.BORDERLINE
    assert r.sensitivity is not None
    assert r.sensitivity.runs == 14  # 6 weights x 2 directions + least confident score x 2
    flipped = {f.description for f in r.sensitivity.flips}
    assert "feasibility weight -20% (down)" in flipped
    assert "BORDERLINE" in r.reasons[-1]


def test_worked_example_step3_competition_2_to_3() -> None:
    better = {**WORKED_EXAMPLE, Dimension.COMPETITION: 3.0}
    assert weighted_score(PORTFOLIO, better) == pytest.approx(73.5)
    shifted = perturb_weights(PORTFOLIO, Dimension.FEASIBILITY, 0.8)
    assert weighted_score(shifted, better) == pytest.approx(73.0667, abs=1e-3)  # PDF: about 73.1
    assert classify(weighted_score(shifted, better), better, CFG.thresholds) == Verdict.GO

    # Full engine: all 14 sensitivity runs hold, so this is the PDF's "stable GO".
    for conf in (0.8, {d: 0.8 for d in WORKED_EXAMPLE} | {Dimension.RISK: 0.6}):
        r = evaluate(make_request(better, confidence=conf), CFG)
        assert r.score == 73.5
        assert r.verdict == Verdict.GO
        assert r.stability == Stability.STABLE


def test_what_would_make_go_for_worked_example_is_verified_and_stable() -> None:
    req = make_request(WORKED_EXAMPLE)
    base = evaluate(req, CFG)
    assert base.what_would_make_go, "expected at least one suggestion for GO, BORDERLINE"
    for option in base.what_would_make_go:
        again = evaluate(apply_overrides(req, option.overrides), CFG)
        assert again.verdict == Verdict.GO
        assert again.stability == Stability.STABLE
        assert (again.verdict, again.stability, again.score) == (
            option.new_verdict,
            option.new_stability,
            option.new_score,
        )
    deltas = [o.delta for o in base.what_would_make_go]
    assert deltas == sorted(deltas)


# ---- sensitivity details -------------------------------------------------------------------


def test_weight_perturbation_keeps_weights_summing_to_100() -> None:
    for dim in Dimension:
        for factor in (0.8, 1.2):
            assert sum(perturb_weights(PORTFOLIO, dim, factor).values()) == pytest.approx(100)


def test_stable_verdict_has_no_flips() -> None:
    r = evaluate(make_request(uniform(5.0)), CFG)
    assert r.verdict == Verdict.GO
    assert r.stability == Stability.STABLE
    assert r.sensitivity is not None and r.sensitivity.flipped == 0


def test_borderline_also_reported_for_pivot_and_no_go() -> None:
    r = evaluate(make_request(uniform(2.5)), CFG)  # exactly T_no -> PIVOT; any drop flips it
    assert r.verdict == Verdict.PIVOT
    assert r.stability == Stability.BORDERLINE


def test_least_confident_is_deterministic_with_ties() -> None:
    conf = {d: 0.7 for d in Dimension}
    assert least_confident(conf) == Dimension.DEMAND_PAIN  # canonical order breaks the tie
    conf[Dimension.RISK] = 0.2
    assert least_confident(conf) == Dimension.RISK


# ---- challenge ----------------------------------------------------------------------------


def _objection(dim: Dimension, evidence: list[str] | None = None) -> AcceptedObjection:
    return AcceptedObjection(
        dimension=dim, claim="c", evidence_ids=["card_9#c1"] if evidence is None else evidence
    )


def test_one_accepted_objection_lowers_score_and_confidence() -> None:
    req = make_request(WORKED_EXAMPLE, objections=[_objection(Dimension.DEMAND_PAIN)])
    r = evaluate(req, CFG)
    demand = next(s for s in r.scores if s.dimension == Dimension.DEMAND_PAIN)
    assert demand.score == pytest.approx(3.0)
    assert demand.confidence == pytest.approx(0.7)
    assert r.score == pytest.approx(70.5 - 15 * 0.5 / 5)  # 69.0 -> PIVOT
    assert r.verdict == Verdict.PIVOT


def test_objection_score_drop_capped_at_1_but_confidence_keeps_dropping() -> None:
    objs = [_objection(Dimension.RISK) for _ in range(3)]
    r = evaluate(make_request(WORKED_EXAMPLE, objections=objs), CFG)
    risk = next(s for s in r.scores if s.dimension == Dimension.RISK)
    assert risk.score == pytest.approx(2.5)  # 3.5 - 1.0 (cap), not 3.5 - 1.5
    assert risk.confidence == pytest.approx(0.5)  # 0.8 - 3 x 0.1


def test_objection_without_evidence_is_discarded() -> None:
    req = make_request(WORKED_EXAMPLE, objections=[_objection(Dimension.RISK, evidence=[])])
    r = evaluate(req, CFG)
    assert r.score == 70.5
    assert next(s for s in r.scores if s.dimension == Dimension.RISK).score == 3.5


def test_objection_cannot_push_score_below_zero() -> None:
    req = make_request(
        {**WORKED_EXAMPLE, Dimension.RISK: 0.5}, objections=[_objection(Dimension.RISK)] * 2
    )
    r = evaluate(req, CFG)
    assert next(s for s in r.scores if s.dimension == Dimension.RISK).score == 0.0


# ---- what would make this GO --------------------------------------------------------------


def test_what_if_for_pivot_reaches_go_with_smallest_step_first() -> None:
    req = make_request({**uniform(3.4), Dimension.RISK: 3.0})
    base = evaluate(req, CFG)
    assert base.verdict == Verdict.PIVOT
    options = base.what_would_make_go
    assert options
    assert all(o.new_verdict == Verdict.GO for o in options)
    assert [o.delta for o in options] == sorted(o.delta for o in options)
    best = options[0]
    # nothing smaller on the grid works: verify by trying one step less on the same dimension
    assert best.dimension is not None
    one_less = best.overrides.model_copy(deep=True)
    one_less.score_overrides[best.dimension] = best.overrides.score_overrides[best.dimension] - 0.5
    assert evaluate(apply_overrides(req, one_less), CFG).verdict != Verdict.GO


def test_what_if_stable_go_has_no_suggestions() -> None:
    assert evaluate(make_request(uniform(5.0)), CFG).what_would_make_go == []


def test_what_if_feasibility_gap_suggests_cutting_scope() -> None:
    req = make_request(uniform(4.5), effort=300)  # available 120 h
    base = evaluate(req, CFG)
    assert base.verdict == Verdict.NO_GO
    first = base.what_would_make_go[0]
    assert first.overrides.estimated_effort_hours == 120
    assert "Reduce scope" in first.change
    assert first.new_verdict == Verdict.GO


def test_what_if_duplicate_suggests_differentiating() -> None:
    req = make_request({**uniform(4.5), Dimension.DIFFERENTIATION: 2.0}, duplicates=["Trello"])
    base = evaluate(req, CFG)
    assert base.verdict == Verdict.NO_GO
    first = base.what_would_make_go[0]
    assert first.overrides.score_overrides[Dimension.DIFFERENTIATION] == 3
    assert first.new_verdict == Verdict.GO


def test_what_if_cannot_repair_evidence_or_risk() -> None:
    assert evaluate(make_request(uniform(4.5), n_sources=1), CFG).what_would_make_go == []
    assert evaluate(make_request(uniform(4.5), blockers=["x"]), CFG).what_would_make_go == []


def test_applying_option_creates_next_version_inputs_without_mutating_original() -> None:
    req = make_request({**uniform(3.4), Dimension.RISK: 3.0})
    before = req.model_dump_json()
    option = evaluate(req, CFG).what_would_make_go[0]
    apply_overrides(req, option.overrides)
    assert req.model_dump_json() == before
    assert isinstance(option.overrides, WhatIfOverrides)


def test_what_if_far_from_go_gives_no_single_change_suggestion() -> None:
    """The engine only proposes one-dimension changes; a PIVOT at 57 needs more than that."""
    req = make_request({**uniform(3.0), Dimension.COMPETITION: 2.0})
    base = evaluate(req, CFG)
    assert base.verdict == Verdict.PIVOT
    assert base.what_would_make_go == []
