"""Deterministic Paper 3 graph analysis tool (best-fit line, worst-fit lines, gradient & intercept uncertainty)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DataPoint:
    x: float
    y: float
    y_err: float = 0.0
    x_err: float = 0.0


@dataclass(frozen=True)
class GraphAnalysisResult:
    best_gradient: float
    best_intercept: float
    steepest_gradient: float
    steepest_intercept: float
    shallowest_gradient: float
    shallowest_intercept: float
    gradient_abs_uncertainty: float
    gradient_pct_uncertainty: float
    intercept_abs_uncertainty: float
    r_squared: float
    notes: list[str]


def analyze_linear_graph(points: list[DataPoint]) -> GraphAnalysisResult:
    """Compute OLS line of best fit plus Edexcel steepest/shallowest worst-fit lines through y error bars."""
    if len(points) < 2:
        raise ValueError("At least 2 data points are required for graph analysis.")

    ordered = sorted(points, key=lambda p: p.x)
    n = len(ordered)
    xs = [p.x for p in ordered]
    ys = [p.y for p in ordered]

    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("All x-values are identical; cannot compute gradient.")
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
    m_best = sxy / sxx
    c_best = mean_y - m_best * mean_x

    # R^2 goodness of fit
    ss_tot = sum((y - mean_y) ** 2 for y in ys)
    ss_res = sum((y - (m_best * x + c_best)) ** 2 for x, y in zip(xs, ys, strict=True))
    r_sq = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0

    # Edexcel worst-fit lines from extreme error-bar corners of first & last points
    # Steepest: bottom of first point -> top of last point
    # Shallowest: top of first point -> bottom of last point
    p0, p1 = ordered[0], ordered[-1]
    dx = p1.x - p0.x

    y0_low = p0.y - abs(p0.y_err)
    y0_high = p0.y + abs(p0.y_err)
    y1_low = p1.y - abs(p1.y_err)
    y1_high = p1.y + abs(p1.y_err)

    m_steep = (y1_high - y0_low) / dx
    c_steep = y0_low - m_steep * p0.x

    m_shallow = (y1_low - y0_high) / dx
    c_shallow = y0_high - m_shallow * p0.x

    grad_abs_u = abs(m_steep - m_shallow) / 2.0
    grad_pct_u = (grad_abs_u / abs(m_best)) * 100.0 if m_best != 0 else 0.0
    intercept_abs_u = abs(c_shallow - c_steep) / 2.0

    notes = [
        f"Best-fit line: y = {m_best:.4g}x + {c_best:.4g} (R^2 = {r_sq:.4f}).",
        f"Steepest line through extreme error bars: m_max = {m_steep:.4g}, c = {c_steep:.4g}.",
        f"Shallowest line through extreme error bars: m_min = {m_shallow:.4g}, c = {c_shallow:.4g}.",
        f"Gradient uncertainty (half-range): +/- {grad_abs_u:.3g} (%U = {grad_pct_u:.2f}%).",
        "Paper 3 check: ensure plotted points span >50% of both axes, use a large gradient triangle (>50% of drawn line), and label axes as 'quantity / unit'.",
    ]

    return GraphAnalysisResult(
        best_gradient=m_best,
        best_intercept=c_best,
        steepest_gradient=m_steep,
        steepest_intercept=c_steep,
        shallowest_gradient=m_shallow,
        shallowest_intercept=c_shallow,
        gradient_abs_uncertainty=grad_abs_u,
        gradient_pct_uncertainty=grad_pct_u,
        intercept_abs_uncertainty=intercept_abs_u,
        r_squared=r_sq,
        notes=notes,
    )
