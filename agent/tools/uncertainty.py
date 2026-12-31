"""Deterministic Pearson Edexcel 9PH0 Appendix 10 Uncertainty Propagation Engine."""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class MeasurementInput:
    """Represents a single measured quantity (either single reading or repeated readings)."""

    name: str
    unit: str = ""
    value: float | None = None
    readings: list[float] = field(default_factory=list)
    resolution: float | None = None
    abs_uncertainty: float | None = None
    two_end_reading: bool = False  # True for rulers/burettes: uncertainty = 2 * (0.5 * resolution)
    power: float = 1.0  # Exponent in monomial product/quotient formula (negative for division)


@dataclass(frozen=True)
class QuantityUncertainty:
    name: str
    value: float
    abs_uncertainty: float
    pct_uncertainty: float
    unit: str
    method: str
    contribution_pct: float


@dataclass(frozen=True)
class UncertaintyResult:
    operation: str
    value: float
    abs_uncertainty: float
    pct_uncertainty: float
    pct_uncertainty_rounded: float
    lower_bound: float
    upper_bound: float
    dominant_source: str | None
    quantities: list[QuantityUncertainty]
    steps: list[str]
    accepted_value: float | None = None
    pct_difference: float | None = None
    is_consistent: bool | None = None
    validity_statement: str | None = None


def round_to_sf(value: float, sf: int = 2) -> float:
    if value == 0:
        return 0.0
    digits = sf - int(math.floor(math.log10(abs(value)))) - 1
    return round(value, digits)


def single_quantity_uncertainty(m: MeasurementInput) -> tuple[float, float, float, str]:
    """Resolve (mean_value, abs_uncertainty, pct_uncertainty, method_note) per Edexcel App. 10."""
    if m.readings:
        val = sum(m.readings) / len(m.readings)
        spread = max(m.readings) - min(m.readings)
        if spread > 0:
            abs_u = spread / 2.0
            method = f"Half-range of {len(m.readings)} repeats: ({max(m.readings)} - {min(m.readings)}) / 2 = +/- {abs_u:.4g}"
        elif m.abs_uncertainty is not None:
            abs_u = abs(m.abs_uncertainty)
            method = "Identical repeats (range = 0); fell back to supplied absolute uncertainty"
        elif m.resolution is not None:
            factor = 2.0 if m.two_end_reading else 1.0
            abs_u = factor * 0.5 * abs(m.resolution)
            method = (
                "Identical repeats (range = 0); fell back to "
                f"{'two-end (2 x 0.5)' if m.two_end_reading else 'half'} instrument resolution (+/- {abs_u:.4g})"
            )
        else:
            raise ValueError(
                f"Measurement '{m.name}' has identical repeats; provide resolution or abs_uncertainty."
            )
    else:
        if m.value is None:
            raise ValueError(f"Measurement '{m.name}' must provide either 'value' or 'readings'.")
        val = float(m.value)
        if m.abs_uncertainty is not None:
            abs_u = abs(m.abs_uncertainty)
            method = f"Supplied absolute uncertainty +/- {abs_u:.4g}"
        elif m.resolution is not None:
            if m.two_end_reading:
                abs_u = abs(m.resolution)  # 2 * (0.5 * resolution)
                method = f"Two-end scale reading: 2 x (0.5 x {m.resolution}) = +/- {abs_u:.4g}"
            else:
                abs_u = 0.5 * abs(m.resolution)
                method = f"Single reading half-resolution: 0.5 x {m.resolution} = +/- {abs_u:.4g}"
        else:
            abs_u = 0.0
            method = "Exact constant (0% uncertainty)"

    pct_u = (abs_u / abs(val)) * 100.0 if val != 0 else 0.0
    return val, abs_u, pct_u, method


def propagate_uncertainty(
    operation: str,
    measurements: list[MeasurementInput],
    constant_multiplier: float = 1.0,
    accepted_value: float | None = None,
) -> UncertaintyResult:
    """Propagate uncertainties using official Pearson Edexcel Appendix 10 rules.

    Supported operations:
      - 'add': y = sum(x_i)  -> add absolute uncertainties
      - 'subtract': y = x_0 - sum(x_1..) -> add absolute uncertainties
      - 'multiply': y = k * prod(x_i^power_i) -> sum |power_i| * %U(x_i)
      - 'divide': y = k * x_0 / prod(x_1..) -> sum %U(x_i)
      - 'power' / 'monomial': y = k * prod(x_i^power_i) -> sum |power_i| * %U(x_i)
    """
    if not measurements:
        raise ValueError("At least one measurement is required.")

    op = operation.strip().lower()
    steps: list[str] = []
    resolved: list[tuple[MeasurementInput, float, float, float, str]] = []

    for m in measurements:
        val, abs_u, pct_u, method = single_quantity_uncertainty(m)
        resolved.append((m, val, abs_u, pct_u, method))
        steps.append(f"{m.name} = {val:.4g} {m.unit} (+/- {abs_u:.3g}, %U = {pct_u:.2f}%) [{method}]")

    quantities: list[QuantityUncertainty] = []
    dominant_source: str | None = None

    if op in ("add", "subtract"):
        if op == "add":
            result_val = sum(r[1] for r in resolved)
            steps.append(f"Sum value = {result_val:.4g}")
        else:
            result_val = resolved[0][1] - sum(r[1] for r in resolved[1:])
            steps.append(f"Difference value = {result_val:.4g}")

        total_abs = sum(r[2] for r in resolved)
        total_pct = (total_abs / abs(result_val)) * 100.0 if result_val != 0 else 0.0
        steps.append(f"Add absolute uncertainties: Delta y = +/- {total_abs:.3g} (%U = {total_pct:.2f}%)")

        max_abs = -1.0
        for m, val, abs_u, pct_u, method in resolved:
            contrib = (abs_u / total_abs * 100.0) if total_abs > 0 else 0.0
            quantities.append(
                QuantityUncertainty(m.name, val, abs_u, pct_u, m.unit, method, round(contrib, 1))
            )
            if abs_u > max_abs:
                max_abs = abs_u
                dominant_source = m.name

    elif op in ("multiply", "divide", "power", "monomial"):
        result_val = float(constant_multiplier)
        total_pct = 0.0
        contributions: list[tuple[str, float]] = []

        for idx, (m, val, _abs_u, pct_u, _method) in enumerate(resolved):
            if op == "divide":
                exp = 1.0 if idx == 0 else -1.0
            else:
                exp = m.power
            if exp < 0 and val == 0:
                raise ZeroDivisionError(f"Cannot divide by zero in '{m.name}'.")
            result_val *= val**exp
            weighted_pct = abs(exp) * pct_u
            total_pct += weighted_pct
            contributions.append((m.name, weighted_pct))
            if abs(exp) != 1.0:
                steps.append(
                    f"Power rule for {m.name}^{exp:g}: |{exp:g}| x {pct_u:.2f}% = {weighted_pct:.2f}%"
                )

        total_abs = abs(result_val) * (total_pct / 100.0)
        steps.append(
            f"Combined value = {result_val:.4g}; total %U = {total_pct:.2f}% "
            f"(rounded: {round_to_sf(total_pct, 2):g}%), Delta y = +/- {total_abs:.3g}"
        )

        max_w = -1.0
        for (m, val, abs_u, pct_u, method), (_, w_pct) in zip(resolved, contributions, strict=True):
            share = (w_pct / total_pct * 100.0) if total_pct > 0 else 0.0
            quantities.append(
                QuantityUncertainty(m.name, val, abs_u, pct_u, m.unit, method, round(share, 1))
            )
            if w_pct > max_w:
                max_w = w_pct
                dominant_source = m.name
    else:
        raise ValueError(f"Unsupported operation '{operation}'. Use add, subtract, multiply, divide, or monomial.")

    lower = result_val - total_abs
    upper = result_val + total_abs
    rounded_pct = round_to_sf(total_pct, 2)

    pct_diff: float | None = None
    is_consistent: bool | None = None
    validity_statement: str | None = None
    if accepted_value is not None and accepted_value != 0:
        pct_diff = abs(result_val - accepted_value) / abs(accepted_value) * 100.0
        is_consistent = pct_diff <= total_pct or (lower <= accepted_value <= upper)
        if is_consistent:
            validity_statement = (
                f"%D = {pct_diff:.2f}% <= %U = {total_pct:.2f}% (accepted value {accepted_value:.4g} lies "
                f"within experimental range [{lower:.4g}, {upper:.4g}]). Result is CONSISTENT / accurate within experimental uncertainty."
            )
        else:
            validity_statement = (
                f"%D = {pct_diff:.2f}% > %U = {total_pct:.2f}% (accepted value {accepted_value:.4g} lies "
                f"OUTSIDE experimental range [{lower:.4g}, {upper:.4g}]). Result is NOT consistent — a systematic error is likely present."
            )
        steps.append(validity_statement)

    return UncertaintyResult(
        operation=op,
        value=result_val,
        abs_uncertainty=total_abs,
        pct_uncertainty=total_pct,
        pct_uncertainty_rounded=rounded_pct,
        lower_bound=lower,
        upper_bound=upper,
        dominant_source=dominant_source,
        quantities=quantities,
        steps=steps,
        accepted_value=accepted_value,
        pct_difference=pct_diff,
        is_consistent=is_consistent,
        validity_statement=validity_statement,
    )
