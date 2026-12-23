"""Regression contracts for independent V3-A audit fixes.

These tests must run against the real train capsule. Do not monkeypatch decode_capsule.
"""
import math

import pytest

from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.research_capsule import run_training_analysis
from xtrust.domain.research_planner import plan
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_capsule import create_capsule


def test_temporal_numeric_utc_axis_runs_training_spectrum():
    data = Dataset(
        ("utc_seconds", "signal", "target"),
        tuple((i / 2, math.sin(2 * math.pi * i / 8), i + 1) for i in range(80)),
        (Role.TIME, Role.FEATURE, Role.TARGET),
    )
    kinds = (Kind.FLOAT, Kind.FLOAT, Kind.INTEGER)
    split = generate_split(data, kinds, method="temporal")
    raw, sha = create_capsule(data, kinds, split)
    result = run_training_analysis(
        raw, sha, plan("spectral_profile", sha, {"sampling_hz": 2}),
        {"values": "signal"},
    )
    assert result["payload"]["scope"] == "TRAIN_CAPSULE_INTERNAL"
    assert result["payload"]["result"]["sampling_hz"] == pytest.approx(2)
    assert result["payload"]["authorization"] is False


def test_temporal_numeric_axis_rejects_sampling_frequency_mismatch():
    data = Dataset(
        ("utc_seconds", "signal", "target"),
        tuple((float(i), math.sin(i), i + 1) for i in range(40)),
        (Role.TIME, Role.FEATURE, Role.TARGET),
    )
    kinds = (Kind.FLOAT, Kind.FLOAT, Kind.INTEGER)
    raw, sha = create_capsule(data, kinds, generate_split(data, kinds, method="temporal"))
    with pytest.raises(ValueError, match="Sampling frequency inconsistent"):
        run_training_analysis(
            raw, sha, plan("spectral_profile", sha, {"sampling_hz": 2}),
            {"values": "signal"},
        )


def test_logrank_nominal_groups_from_real_training_capsule():
    data = Dataset(
        ("duration", "event", "cohort"),
        tuple((i + 1, int(i % 3 != 0), "treatment" if i % 2 else "control")
              for i in range(60)),
        (Role.FEATURE, Role.TARGET, Role.FEATURE),
    )
    kinds = (Kind.INTEGER, Kind.INTEGER, Kind.CATEGORY)
    raw, sha = create_capsule(data, kinds, generate_split(data, kinds, method="random"))
    result = run_training_analysis(
        raw, sha, plan("logrank_two_sample", sha, {}),
        {"durations": "duration", "events": "event", "groups": "cohort"},
    )
    statistic = result["payload"]["result"]["statistic"]
    assert math.isfinite(statistic)
    assert statistic >= 0
    assert 0 <= result["payload"]["result"]["p_value"] <= 1
    assert result["payload"]["authorization"] is False


def test_logrank_rejects_one_nominal_group():
    data = Dataset(
        ("duration", "event", "cohort"),
        tuple((i + 1, int(i % 3 != 0), "one_group") for i in range(40)),
        (Role.FEATURE, Role.TARGET, Role.FEATURE),
    )
    kinds = (Kind.INTEGER, Kind.INTEGER, Kind.CATEGORY)
    raw, sha = create_capsule(data, kinds, generate_split(data, kinds, method="random"))
    with pytest.raises(ValueError, match="Exactly two log-rank groups"):
        run_training_analysis(
            raw, sha, plan("logrank_two_sample", sha, {}),
            {"durations": "duration", "events": "event", "groups": "cohort"},
        )
