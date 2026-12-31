"""Exact Pearson Edexcel 9PH0 6-mark (*) extended response rubric calculator."""

from __future__ import annotations

from dataclasses import dataclass

from agent.domain.command_words import SIX_MARK_RUBRIC_TABLE


@dataclass(frozen=True)
class SixMarkResult:
    ic_points_hit: int
    ic_mark: int
    max_linkage_allowed: int
    linkage_mark_awarded: int
    total_mark: int
    explanation: str


def calculate_six_mark_score(ic_points_hit: int, proposed_linkage_mark: int) -> SixMarkResult:
    """Apply the official Edexcel 9PH0 IC + Linkage cap table deterministically.

    Official Pearson Edexcel 9PH0 table:
      6 IC -> 4 IC + max 2 linkage = max 6
      5 IC -> 3 IC + max 2 linkage = max 5
      4 IC -> 3 IC + max 1 linkage = max 4
      3 IC -> 2 IC + max 1 linkage = max 3
      2 IC -> 2 IC + max 0 linkage = max 2
      1 IC -> 1 IC + max 0 linkage = max 1
      0 IC -> 0 IC + max 0 linkage = max 0
    """
    clamped_ic_points = max(0, min(6, int(ic_points_hit)))
    ic_mark, max_linkage, max_final = SIX_MARK_RUBRIC_TABLE[clamped_ic_points]
    linkage_awarded = max(0, min(max_linkage, int(proposed_linkage_mark)))
    total = min(max_final, ic_mark + linkage_awarded)

    if proposed_linkage_mark > max_linkage:
        note = (
            f"Linkage mark capped from {proposed_linkage_mark} to {max_linkage} "
            f"because {clamped_ic_points} IC points permit at most {max_linkage} linkage mark(s)."
        )
    else:
        note = (
            f"{clamped_ic_points} IC points -> {ic_mark}/4 IC marks + "
            f"{linkage_awarded}/{max_linkage} linkage marks = {total}/6."
        )

    return SixMarkResult(
        ic_points_hit=clamped_ic_points,
        ic_mark=ic_mark,
        max_linkage_allowed=max_linkage,
        linkage_mark_awarded=linkage_awarded,
        total_mark=total,
        explanation=note,
    )
