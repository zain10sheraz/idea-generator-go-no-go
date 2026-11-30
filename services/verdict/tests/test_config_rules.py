import copy
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError
from verdict_engine.config import DEFAULT_CONFIG_PATH, EngineConfig, load_config
from verdict_engine.models import DIMENSION_ORDER, Goal


def test_default_config_loads_and_matches_pdf_presets() -> None:
    cfg = load_config()
    w = cfg.weights
    order = DIMENSION_ORDER
    assert [w[Goal.STARTUP][d] for d in order] == [25, 20, 20, 15, 15, 5]
    assert [w[Goal.PORTFOLIO][d] for d in order] == [15, 15, 15, 25, 10, 20]
    assert [w[Goal.COURSE_PROJECT][d] for d in order] == [10, 10, 15, 35, 10, 20]
    assert (cfg.thresholds.T_go, cfg.thresholds.T_no, cfg.thresholds.floor) == (70, 50, 1.5)
    assert cfg.min_sources == 3 and cfg.min_platforms == 2
    assert cfg.min_confidence == 0.5


def _raw() -> dict[str, object]:
    with DEFAULT_CONFIG_PATH.open(encoding="utf-8") as handle:
        data: dict[str, object] = yaml.safe_load(handle)
    return copy.deepcopy(data)


def test_weights_must_sum_to_100() -> None:
    raw = _raw()
    raw["weights"]["startup"]["demand_pain"] = 24  # type: ignore[index]
    with pytest.raises(ValidationError, match="sum to 100"):
        EngineConfig.model_validate(raw)


def test_thresholds_must_be_ordered() -> None:
    raw = _raw()
    raw["thresholds"] = {"T_go": 40, "T_no": 50, "floor": 1.5}
    with pytest.raises(ValidationError):
        EngineConfig.model_validate(raw)


def test_missing_goal_rejected() -> None:
    raw = _raw()
    del raw["weights"]["startup"]  # type: ignore[attr-defined]
    with pytest.raises(ValidationError, match="missing weights"):
        EngineConfig.model_validate(raw)


def test_config_path_from_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw = _raw()
    raw["engine_version"] = "m11@test"
    target = tmp_path / "v.yaml"
    target.write_text(yaml.safe_dump(raw), encoding="utf-8")
    monkeypatch.setenv("VERDICT_CONFIG_PATH", str(target))
    assert load_config().engine_version == "m11@test"
