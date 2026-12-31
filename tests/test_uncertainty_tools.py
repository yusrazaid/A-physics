"""Automated tests verifying Edexcel 9PH0 Appendix 10 uncertainty propagation and Paper 3 graph analysis."""

from __future__ import annotations

import math

import pytest

from agent.tools.graph_analysis import DataPoint, analyze_linear_graph
from agent.tools.uncertainty import MeasurementInput, propagate_uncertainty


def test_summer_2024_paper3_coin_volume_and_density_uncertainty():
    """Reproduces official 9PH0/03 Summer 2024 Q2(a): V = pi*(d/2)^2*t and density vs pure gold."""
    # Volume V = (pi/4) * d^2 * t
    vol_res = propagate_uncertainty(
        operation="monomial",
        constant_multiplier=math.pi / 4.0,
        measurements=[
            MeasurementInput(name="d", value=22.16e-3, resolution=0.01e-3, unit="m", power=2.0),
            MeasurementInput(name="t", value=1.54e-3, resolution=0.01e-3, unit="m", power=1.0),
        ],
    )
    assert vol_res.value == pytest.approx(5.94e-7, rel=1e-2)
    assert vol_res.pct_uncertainty == pytest.approx(0.37, abs=0.03)
    assert vol_res.dominant_source == "t"

    # Density rho = m / V against pure gold (1.93e4 kg m^-3)
    rho_res = propagate_uncertainty(
        operation="monomial",
        constant_multiplier=4.0 / math.pi,
        measurements=[
            MeasurementInput(name="m", value=11.2e-3, resolution=0.1e-3, unit="kg", power=1.0),
            MeasurementInput(name="d", value=22.16e-3, resolution=0.01e-3, unit="m", power=-2.0),
            MeasurementInput(name="t", value=1.54e-3, resolution=0.01e-3, unit="m", power=-1.0),
        ],
        accepted_value=1.93e4,
    )
    assert rho_res.value == pytest.approx(1.89e4, rel=1e-2)
    assert rho_res.pct_uncertainty == pytest.approx(0.82, abs=0.04)
    assert rho_res.is_consistent is False  # Max density ~1.90e4 < 1.93e4 -> not pure gold


def test_two_end_ruler_and_repeated_readings_and_identical_fallback():
    # Two-end ruler: 2 * 0.5 mm = +/- 1.0 mm
    sub_res = propagate_uncertainty(
        operation="subtract",
        measurements=[
            MeasurementInput(name="x2", value=35.0, resolution=0.5, unit="degC"),
            MeasurementInput(name="x1", value=21.0, resolution=0.5, unit="degC"),
        ],
    )
    assert sub_res.value == pytest.approx(14.0)
    assert sub_res.abs_uncertainty == pytest.approx(0.5)  # 0.25 + 0.25

    # Repeated readings half-range & identical-repeats fallback to half-resolution
    rep_res = propagate_uncertainty(
        operation="divide",
        measurements=[
            MeasurementInput(name="L", readings=[64.0, 64.0, 64.0], resolution=1.0, two_end_reading=True, unit="mm"),
            MeasurementInput(name="t", readings=[2.00, 2.08, 2.04], resolution=0.01, unit="s"),
        ],
    )
    # L identical -> falls back to 2 * 0.5 mm = 1.0 mm -> 1.5625%
    # t half-range -> (2.08 - 2.00)/2 = 0.04 s on mean 2.04 -> 1.9608%
    assert rep_res.pct_uncertainty == pytest.approx(1.5625 + 1.9608, abs=0.02)
    assert rep_res.dominant_source == "t"


def test_paper3_graph_best_fit_and_worst_fit_uncertainty():
    points = [
        DataPoint(x=0.2, y=0.40, y_err=0.04),
        DataPoint(x=0.4, y=0.80, y_err=0.04),
        DataPoint(x=0.6, y=1.20, y_err=0.04),
        DataPoint(x=0.8, y=1.60, y_err=0.04),
        DataPoint(x=1.0, y=2.00, y_err=0.04),
    ]
    res = analyze_linear_graph(points)
    assert res.best_gradient == pytest.approx(2.0, abs=1e-6)
    assert res.best_intercept == pytest.approx(0.0, abs=1e-6)
    assert res.steepest_gradient == pytest.approx((2.04 - 0.36) / 0.8, abs=1e-6)
    assert res.shallowest_gradient == pytest.approx((1.96 - 0.44) / 0.8, abs=1e-6)
    assert res.gradient_abs_uncertainty == pytest.approx(0.10, abs=1e-6)
    assert res.gradient_pct_uncertainty == pytest.approx(5.0, abs=1e-4)
