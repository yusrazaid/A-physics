"""Deterministic Edexcel 9PH0 audit engine for units, significant figures, g=9.81, and red-flag phrases."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from agent.domain.command_words import EXAMINER_RED_FLAGS, get_command_word

# Common physics units recognised in student answers (including negative-index and slash notation)
_SI_UNIT_BASE = (
    r"(?:k|M|G|T|m|c|d|u|μ|µ|n|p|f)?"
    r"(?:m|s|kg|g|N|J|W|V|A|C|F|T|Hz|Pa|K|Ω|ohm|ohms|eV|Bq|Wb|rad|deg|mol|ly|pc|AU|u|h|min|yr|V/m|N/C)"
)
_UNIT_EXPR_RE = re.compile(
    rf"^\s*(?:°\s*C|°|%|rad(?:\s*s\s*(?:\^?-?1|/s))?|"
    rf"(?:{_SI_UNIT_BASE})(?:(?:\s*\^?\s*-?\d+)|(?:\s*/\s*(?:{_SI_UNIT_BASE}|c\^?2)(?:\^?\s*-?\d+)?)|(?:\s+(?:{_SI_UNIT_BASE})(?:\^?\s*-?\d+)?))*)\b"
)

# Number token including scientific notation like 1.60 x 10^-19, 1.60 × 10-19, 1.60e-19
_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?P<sign>[+-]?)"
    r"(?P<mantissa>\d+(?:\.\d+)?)"
    r"(?:\s*(?:[x×\*]\s*10\s*\^?\s*\{?\s*(?P<exp1>[+-]?\d+)\s*\}?|[eE](?P<exp2>[+-]?\d+)))?"
    r"(?![A-Za-z0-9_])"
)

_DIMENSIONLESS_HINTS = (
    "strain",
    "refractive index",
    "magnification",
    "ratio",
    "redshift",
    "order",
    "number of",
    "how many",
    "nucleon",
    "proton number",
    "baryon number",
    "lepton number",
    "strangeness",
    "charge number",
)

_CONCLUSION_MARKERS = (
    "therefore",
    "thus",
    "hence",
    "so the",
    "so it",
    "conclude",
    "conclusion",
    "consistent",
    "not consistent",
    "inconsistent",
    "correct",
    "incorrect",
    "valid",
    "invalid",
    "true",
    "false",
    "meets",
    "does not meet",
    "safe",
    "unsafe",
    "not pure",
    "is pure",
    "greater than",
    "less than",
    "smaller than",
    "larger than",
    "exceeds",
    "sufficient",
    "insufficient",
    "supports",
    "contradicts",
    "claim is",
    "student is",
)


@dataclass(frozen=True)
class AuditFlag:
    code: str
    category: str
    severity: str  # "penalty" | "warning"
    message: str
    fix: str


@dataclass
class DeterministicAuditReport:
    flags: list[AuditFlag] = field(default_factory=list)
    detected_final_number: str | None = None
    detected_final_sf: int | None = None
    detected_final_unit: str | None = None
    question_min_sf: int | None = None
    show_that_target: str | None = None
    show_that_target_sf: int | None = None

    @property
    def penalty_count(self) -> int:
        return sum(1 for f in self.flags if f.severity == "penalty")

    @property
    def categories(self) -> list[str]:
        seen: list[str] = []
        for f in self.flags:
            if f.category not in seen:
                seen.append(f.category)
        return seen


def count_significant_figures(mantissa: str) -> int:
    """Count significant figures of a decimal/integer mantissa string."""
    cleaned = mantissa.strip().lstrip("+-")
    if not cleaned:
        return 0
    if "." in cleaned:
        # Remove decimal point, strip leading zeros; trailing zeros after decimal ARE significant
        digits = cleaned.replace(".", "").lstrip("0")
        return len(digits) if digits else 1
    # Integer without decimal point: strip leading and trailing zeros (conservative Edexcel check)
    stripped = cleaned.lstrip("0")
    if not stripped:
        return 1
    no_trailing = stripped.rstrip("0")
    return len(no_trailing) if no_trailing else 1


def _extract_measurements(text: str) -> list[tuple[str, str, int, str | None, int]]:
    """Return list of (full_match, mantissa, sf, unit_or_none, end_pos) found in text."""
    results: list[tuple[str, str, int, str | None, int]] = []
    # Strip markdown/LaTeX command noise lightly for unit detection
    for match in _NUMBER_RE.finditer(text):
        full = match.group(0)
        mantissa = match.group("mantissa")
        sf = count_significant_figures(mantissa)
        tail = text[match.end() : match.end() + 32]
        # Remove common LaTeX wrappers like \text{...}, $, \,
        tail_clean = re.sub(r"\\text\{([^}]*)\}", r"\1", tail)
        tail_clean = tail_clean.replace("$", "").replace("\\,", " ").replace("\\;", " ")
        tail_clean = tail_clean.replace("{", "").replace("}", "")
        unit_match = _UNIT_EXPR_RE.match(tail_clean)
        unit = unit_match.group(0).strip() if unit_match else None
        # Avoid falsely treating English words like 'm' in 'more' or 's' in 'so' as units
        if unit and len(unit) == 1 and unit.isalpha():
            # Verify next char in original tail isn't continuing an English word
            after_unit_idx = tail_clean.find(unit) + len(unit)
            if after_unit_idx < len(tail_clean) and tail_clean[after_unit_idx].isalpha():
                unit = None
        results.append((full, mantissa, sf, unit, match.end()))
    return results


def _detect_show_that_target(question: str) -> tuple[str | None, int | None]:
    """Extract the target number in a 'Show that ... is about 2.4 V' question."""
    patterns = [
        r"(?:about|approximately|approx\.?|roughly|around|is|equals?|=|of)\s+(\d+(?:\.\d+)?(?:\s*[x×\*]\s*10\s*\^?\s*[+-]?\d+)?)",
        r"show\s+that[^.?\n]{0,120}?(\d+(?:\.\d+)?(?:\s*[x×\*]\s*10\s*\^?\s*[+-]?\d+)?)",
    ]
    for pat in patterns:
        matches = list(re.finditer(pat, question, re.IGNORECASE))
        if matches:
            target = matches[-1].group(1)
            m = _NUMBER_RE.match(target)
            if m:
                return target, count_significant_figures(m.group("mantissa"))
    return None, None


def _is_dimensionless_question(question: str) -> bool:
    lowered = question.lower()
    if any(hint in lowered for hint in _DIMENSIONLESS_HINTS):
        # Percentage efficiency DOES have a '%' unit unless requested as a decimal
        if "efficiency" in lowered and "%" in lowered:
            return False
        return True
    return False


def audit_student_answer(
    question: str,
    student_answer: str,
    command_word: str = "Calculate",
    is_six_marker: bool = False,
) -> DeterministicAuditReport:
    """Run deterministic Edexcel 9PH0 Examiner checks on a student's written response."""
    report = DeterministicAuditReport()
    cw_spec = get_command_word(command_word)
    answer_stripped = student_answer.strip()

    # 1. Check for g = 10 penalty (official 9PH0 MS note 3.4)
    if re.search(r"\bg\s*=\s*10(?:\.0)?\b|[*×x]\s*10\s*(?:m\s*s\^?-?2|m/s\^?2|N\s*kg\^?-?1)", answer_stripped):
        report.flags.append(
            AuditFlag(
                code="g_ten_penalty",
                category="sig_fig",
                severity="penalty",
                message="Used g = 10 m s^-2 instead of official 9PH0 constant g = 9.81 m s^-2 (MS note 3.4 deducts 1 mark).",
                fix="Always substitute g = 9.81 m s^-2 (or 9.81 N kg^-1) from the official Data & Formulae booklet.",
            )
        )

    # 2. Check Examiner Report red-flag phrases
    for rf in EXAMINER_RED_FLAGS:
        if re.search(rf.pattern, answer_stripped, re.IGNORECASE):
            report.flags.append(
                AuditFlag(
                    code=rf.code,
                    category=rf.category,
                    severity="warning",
                    message=rf.warning,
                    fix=rf.exam_english_fix,
                )
            )

    # 3. Extract numerical data from question and student answer
    q_measurements = _extract_measurements(question)
    # Ignore small bare integers like "2 marks" or "3 loops" when computing input data s.f.
    data_sfs = [sf for _, mant, sf, unit, _ in q_measurements if unit is not None or "." in mant]
    if data_sfs:
        report.question_min_sf = min(data_sfs)

    a_measurements = _extract_measurements(answer_stripped)
    if a_measurements:
        # Focus on the final line / final calculated quantity in the student's response
        final_full, final_mantissa, final_sf, final_unit, _ = a_measurements[-1]
        report.detected_final_number = final_full
        report.detected_final_sf = final_sf
        report.detected_final_unit = final_unit

        # 3a. Missing unit check (for numerical command words, excluding 'Show that' and dimensionless)
        dimensionless = _is_dimensionless_question(question)
        if (
            cw_spec.requires_units_if_numeric
            and not cw_spec.is_show_that
            and not dimensionless
            and final_unit is None
        ):
            report.flags.append(
                AuditFlag(
                    code="missing_unit",
                    category="missing_unit",
                    severity="penalty",
                    message=(
                        f"Missing SI unit on final numerical answer '{final_full}'. "
                        "Per 9PH0 Mark Scheme Note 2.1, an omitted unit forfeits the final calculation mark."
                    ),
                    fix="Always state the final numerical value with correct negative-index SI units (e.g. m s^-2, N, J, W).",
                )
            )

        # 3b. Unevaluated fraction / surd on final line
        final_line = answer_stripped.splitlines()[-1]
        if (
            (cw_spec.requires_units_if_numeric or cw_spec.is_show_that)
            and (
                re.search(r"=\s*\d+\s*/\s*\d+\s*(?:[A-Za-z%°]|$)", final_line)
                or re.search(r"=\s*[^=\n]*(?:√|\\sqrt)", final_line)
            )
        ):
            report.flags.append(
                AuditFlag(
                    code="unevaluated_fraction_or_surd",
                    category="sig_fig",
                    severity="penalty",
                    message="Final answer appears to be left as an unevaluated fraction or surd (Examiner Report 9PH0/01 & 02).",
                    fix="Evaluate fractions and surds to decimal/standard form to sensible significant figures.",
                )
            )

        # 3c. 'Show that' +1 significant figure check (MS Note 3.2)
        if cw_spec.is_show_that:
            target_str, target_sf = _detect_show_that_target(question)
            report.show_that_target = target_str
            report.show_that_target_sf = target_sf
            # Also check for bald answer (no working shown)
            has_working = bool(
                re.search(r"[=×x*/+-]|\\frac", answer_stripped) and len(a_measurements) >= 2
            )
            if not has_working:
                report.flags.append(
                    AuditFlag(
                        code="show_that_no_working",
                        category="command_word",
                        severity="penalty",
                        message="In a 'Show that' question, bald answers without full substitution and working score 0 marks (MS Note 4.1).",
                        fix="Write the formula, substitute all values clearly, and evaluate step-by-step.",
                    )
                )
            if target_sf is not None and final_sf <= target_sf:
                report.flags.append(
                    AuditFlag(
                        code="show_that_insufficient_sf",
                        category="show_that_sf",
                        severity="penalty",
                        message=(
                            f"'Show that' target '{target_str}' is given to {target_sf} s.f., "
                            f"but student's answer '{final_full}' only shows {final_sf} s.f. "
                            f"Edexcel MS Note 3.2 requires AT LEAST {target_sf + 1} s.f."
                        ),
                        fix=f"Show your calculated value to at least {target_sf + 1} s.f. before rounding to {target_str}.",
                    )
                )

        # 3d. Premature 1 s.f. rounding when input data has >= 2 s.f.
        elif (
            cw_spec.requires_units_if_numeric
            and report.question_min_sf is not None
            and report.question_min_sf >= 2
            and final_sf == 1
        ):
            report.flags.append(
                AuditFlag(
                    code="too_few_sf",
                    category="sig_fig",
                    severity="penalty",
                    message=(
                        f"Final answer '{final_full}' is rounded to only 1 s.f., whereas question data is given to "
                        f"{report.question_min_sf} s.f. (MS Note 3.3 / Examiner Report warning)."
                    ),
                    fix=f"Give your final numerical answer to {report.question_min_sf} significant figures.",
                )
            )

    # 4. Explicit conclusion check for Deduce / Evaluate / Assess / Discuss
    if cw_spec.requires_conclusion and not is_six_marker:
        lowered_ans = answer_stripped.lower()
        if not any(marker in lowered_ans for marker in _CONCLUSION_MARKERS):
            report.flags.append(
                AuditFlag(
                    code="missing_conclusion",
                    category="command_word",
                    severity="penalty",
                    message=(
                        f"Command word '{cw_spec.word}' requires an explicit final conclusion/judgement comparing "
                        "your evidence against the claim or value in the question."
                    ),
                    fix="End with a clear concluding sentence (e.g. 'Therefore, since X < Y, the claim is not supported').",
                )
            )

    return report
