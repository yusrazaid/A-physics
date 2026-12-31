"""Edexcel 9PH0 Appendix 7 Command Words, 6-mark rubric, and Examiner Report red-flag phrases."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandWordSpec:
    word: str
    definition: str
    examiner_expectations: str
    requires_conclusion: bool = False
    requires_units_if_numeric: bool = False
    is_show_that: bool = False


COMMAND_WORDS: dict[str, CommandWordSpec] = {
    "State": CommandWordSpec(
        word="State",
        definition="Express in clear, concise terms; recall a fact, law, quantity, or single-step answer.",
        examiner_expectations="Concise 1-mark recall; no explanation required.",
    ),
    "Define": CommandWordSpec(
        word="Define",
        definition="State the exact formal meaning of a physical term or quantity.",
        examiner_expectations="Exact specification wording. Mandatory underlined terms must appear; if giving a formula, define EVERY symbol in words.",
    ),
    "Describe": CommandWordSpec(
        word="Describe",
        definition="Give an account of what happens, a graph/data trend, or experimental procedure (no 'why' required).",
        examiner_expectations="Quote key graph features/data or name specific measuring apparatus and quantities measured.",
    ),
    "Explain": CommandWordSpec(
        word="Explain",
        definition="Give scientific reasoning, mechanism, or justification for why or how something happens.",
        examiner_expectations="Logical cause -> physics principle/equation -> effect chain explicitly tied to the question's context.",
    ),
    "Calculate": CommandWordSpec(
        word="Calculate",
        definition="Obtain a numerical answer showing relevant working. Units MUST be included if the quantity has units.",
        examiner_expectations="Formula -> substitution -> decimal answer (never fractions/surds) + SI unit + sensible s.f. matching data.",
        requires_units_if_numeric=True,
    ),
    "Deduce": CommandWordSpec(
        word="Deduce",
        definition="Draw a logical conclusion from given information, calculations, or experimental data.",
        examiner_expectations="Must show supporting calculation/comparison AND write an explicit final conclusion statement.",
        requires_conclusion=True,
        requires_units_if_numeric=True,
    ),
    "Show that": CommandWordSpec(
        word="Show that",
        definition="Verify a numerical value or algebraic statement given in the question via full step-by-step working.",
        examiner_expectations="Full working mandatory (bald answer = 0). Must state calculated value to AT LEAST 1 MORE significant figure than the quoted target value.",
        is_show_that=True,
    ),
    "Determine": CommandWordSpec(
        word="Determine",
        definition="Obtain a numerical or qualitative answer using multi-step reasoning, graph measurements, or experimental data.",
        examiner_expectations="Show graph constructions (large triangle / tangent), conversions, final value, and SI unit.",
        requires_units_if_numeric=True,
    ),
    "Discuss": CommandWordSpec(
        word="Discuss",
        definition="Identify the issue/situation, explore multiple aspects/factors, and investigate by structured reasoning.",
        examiner_expectations="Cover all sides/aspects requested in the prompt with linked physics reasoning and a clear judgement if prompted.",
        requires_conclusion=True,
    ),
    "Evaluate": CommandWordSpec(
        word="Evaluate",
        definition="Review evidence, strengths, weaknesses, and uncertainties to reach a supported judgement in context.",
        examiner_expectations="Cite quantitative evidence (e.g. %D vs %U, resolution/range of named apparatus) and state an explicit verdict.",
        requires_conclusion=True,
    ),
    "Assess": CommandWordSpec(
        word="Assess",
        definition="Weigh relevant factors/data and reach an explicit supported conclusion.",
        examiner_expectations="Compare calculated/observed evidence against the claim and end with a clear conclusion.",
        requires_conclusion=True,
    ),
    "Derive": CommandWordSpec(
        word="Derive",
        definition="Obtain a required equation starting from fundamental definitions/booklet formulae.",
        examiner_expectations="Write both starting equations explicitly before equating; state any assumptions (e.g. small-angle approximation).",
    ),
    "Suggest": CommandWordSpec(
        word="Suggest",
        definition="Apply physics principles to an unfamiliar scenario to propose a plausible explanation or improvement.",
        examiner_expectations="Tie the suggestion specifically to the scenario; name specific apparatus/modifications for lab improvements.",
    ),
}


# Official Pearson Edexcel 9PH0 6-mark (*) IC + Linkage table:
# Maps ic_points_hit (0..6) -> (ic_mark, max_linkage_mark, max_final_mark)
SIX_MARK_RUBRIC_TABLE: dict[int, tuple[int, int, int]] = {
    6: (4, 2, 6),
    5: (3, 2, 5),
    4: (3, 1, 4),
    3: (2, 1, 3),
    2: (2, 0, 2),
    1: (1, 0, 1),
    0: (0, 0, 0),
}


@dataclass(frozen=True)
class RedFlagPattern:
    code: str
    category: str
    pattern: str
    warning: str
    exam_english_fix: str
    topic_hints: tuple[int, ...] = ()


EXAMINER_RED_FLAGS: tuple[RedFlagPattern, ...] = (
    RedFlagPattern(
        code="superimpose",
        category="vague_explain",
        pattern=r"\bsuperimpos(?:e|ed|es|ing|ition)\b",
        warning="Examiner Report (9PH0/02 June 2024 Q15a): 'superimpose' is NOT credited for wave interference.",
        exam_english_fix="Use 'superpose' / 'superposition' (resultant displacement equals vector sum of individual displacements).",
        topic_hints=(5,),
    ),
    RedFlagPattern(
        code="reduce_random_errors_directly",
        category="uncertainty",
        pattern=r"\breduc(?:e|es|ing)\s+random\s+errors?\b(?!\s+effect)",
        warning="Examiner Report (9PH0/03 June 2019 Q3b): Repeating readings does NOT reduce random errors themselves.",
        exam_english_fix="State 'reduces the EFFECT of random errors' (by calculating a mean).",
        topic_hints=(1,),
    ),
    RedFlagPattern(
        code="gravity_as_force_label",
        category="conceptual",
        pattern=r"\b(?:force\s+of\s+gravity|labelled?\s+['\"]?gravity['\"]?|downward\s+force\s+is\s+gravity)\b",
        warning="Examiner Report (9PH0/01 June 2022 Q12a): Do not label the downward force as 'gravity' on free-body diagrams.",
        exam_english_fix="Use 'weight' (or 'gravitational force exerted by Earth on the object').",
        topic_hints=(2, 6, 12),
    ),
    RedFlagPattern(
        code="output_voltage_instead_of_terminal_pd",
        category="vague_explain",
        pattern=r"\boutput\s+voltage\b",
        warning="Examiner Report (9PH0/01 June 2022 Q18b): 'output voltage' is too imprecise for internal resistance questions.",
        exam_english_fix="Use official specification terminology: 'terminal potential difference (V)'.",
        topic_hints=(3,),
    ),
    RedFlagPattern(
        code="opposes_flux_not_change",
        category="conceptual",
        pattern=r"\boppos(?:e|es|ing)\s+(?:the\s+)?magnetic\s+flux\b(?!\s+change)",
        warning="Examiner Report (9PH0/01 June 2022 Q16a): Lenz's law opposes the CHANGE in magnetic flux, not the flux itself.",
        exam_english_fix="State 'opposes the CHANGE in magnetic flux (linkage) that produced it'.",
        topic_hints=(7,),
    ),
    RedFlagPattern(
        code="measure_background_radiation",
        category="uncertainty",
        pattern=r"\b(?:measure|record)\s+(?:the\s+)?background\s+radiation\b",
        warning="Examiner Report (9PH0/02 June 2024 Q19b): 'measure background radiation' is insufficient.",
        exam_english_fix="Specify 'measure the background COUNT RATE (counts per second/minute) with the source removed and subtract it'.",
        topic_hints=(11,),
    ),
    RedFlagPattern(
        code="stretched_wavelength",
        category="vague_explain",
        pattern=r"\b(?:wavelength|wave|light)\s+(?:is\s+|gets\s+)?stretch(?:ed|es|ing)\b",
        warning="Examiner Report (9PH0/02 June 2024 Q18c): Saying waves are 'stretched' is insufficient for redshift marks.",
        exam_english_fix="State explicitly 'the observed wavelength INCREASES (frequency decreases) because the source is receding'.",
        topic_hints=(10,),
    ),
    RedFlagPattern(
        code="vague_better_equipment",
        category="uncertainty",
        pattern=r"\buse\s+(?:better|more\s+accurate|more\s+precise)\s+(?:equipment|apparatus|instruments?|rulers?)\b",
        warning="Examiner Report (9PH0/03): Generic improvements like 'use better/more accurate equipment' score 0 marks.",
        exam_english_fix="Name a specific instrument, its resolution (e.g. micrometer +/- 0.005 mm), and why it lowers percentage uncertainty.",
        topic_hints=(1,),
    ),
)


def get_command_word(word: str) -> CommandWordSpec:
    normalized = word.strip()
    for key, spec in COMMAND_WORDS.items():
        if key.lower() == normalized.lower():
            return spec
    return COMMAND_WORDS["Explain"]
