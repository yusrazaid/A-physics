"""Authoritative Pearson Edexcel A-Level Physics (9PH0) & PMT syllabus taxonomy.

Mirrors the exact 13-topic structure, sub-topics, resource packs, and URLs on
https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SubtopicSpec:
    id: str
    topic_id: int
    name: str
    pmt_question_packs: tuple[str, ...]
    keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class TopicSpec:
    id: int
    name: str
    spec_range: str
    papers: tuple[int, ...]
    pmt_url: str
    pmt_notes: tuple[str, ...] = ("Definitions", "Key Points", "Detailed Notes")
    core_practicals: tuple[int, ...] = ()
    subtopics: tuple[SubtopicSpec, ...] = field(default_factory=tuple)
    keywords: tuple[str, ...] = ()
    suggested_sim: str | None = None


PMT_PORTAL_URL = "https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/"
PMT_PRACTICALS_URL = (
    "https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/practical-skills/"
)

PAPER_METADATA: dict[int, dict[str, object]] = {
    1: {
        "code": "9PH0/01",
        "title": "Paper 1: Advanced Physics I",
        "duration_minutes": 105,
        "marks": 90,
        "weight_pct": 30,
        "has_mcq": True,
        "topics": [1, 2, 3, 6, 7, 8],
    },
    2: {
        "code": "9PH0/02",
        "title": "Paper 2: Advanced Physics II",
        "duration_minutes": 105,
        "marks": 90,
        "weight_pct": 30,
        "has_mcq": True,
        "topics": [1, 4, 5, 9, 10, 11, 12, 13],
    },
    3: {
        "code": "9PH0/03",
        "title": "Paper 3: General and Practical Principles in Physics",
        "duration_minutes": 150,
        "marks": 120,
        "weight_pct": 40,
        "has_mcq": False,
        "topics": list(range(1, 14)),
    },
}


TOPICS: tuple[TopicSpec, ...] = (
    TopicSpec(
        id=1,
        name="Working as a Physicist",
        spec_range="1-8",
        papers=(1, 2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/working-as-physicist/",
        subtopics=(
            SubtopicSpec(
                id="1.1",
                topic_id=1,
                name="1. Working as a Physicist (SI Units, Estimation & Uncertainties)",
                pmt_question_packs=(
                    "Working as a Physicist (MCQ Only)",
                    "Working as a Physicist",
                ),
                keywords=(
                    "base unit",
                    "derived unit",
                    "homogeneous",
                    "prefix",
                    "uncertainty",
                    "resolution",
                    "precision",
                    "accuracy",
                    "systematic error",
                    "random error",
                    "parallax",
                    "zero error",
                    "estimation",
                ),
            ),
        ),
        keywords=(
            "si unit",
            "base unit",
            "derived unit",
            "prefix",
            "uncertainty",
            "resolution",
            "precision",
            "accuracy",
            "systematic",
            "random error",
            "significant figures",
        ),
        suggested_sim="lab_graph",
    ),
    TopicSpec(
        id=2,
        name="Mechanics",
        spec_range="9-30",
        papers=(1, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/mechanics/",
        core_practicals=(1,),
        subtopics=(
            SubtopicSpec(
                id="2.1",
                topic_id=2,
                name="2.1. Motion and Quantities",
                pmt_question_packs=(
                    "Motion and Kinematic Quantities MCQ",
                    "Motion and Kinematic Quantities",
                ),
                keywords=(
                    "suvat",
                    "projectile",
                    "velocity-time",
                    "displacement-time",
                    "acceleration",
                    "vector",
                    "scalar",
                    "resolving",
                    "free fall",
                ),
            ),
            SubtopicSpec(
                id="2.2",
                topic_id=2,
                name="2.2. Newton's Laws and Momentum",
                pmt_question_packs=(
                    "Newton's Laws and Momentum (MCQ Only)",
                    "Newton's Laws and Momentum",
                ),
                keywords=(
                    "newton",
                    "free-body",
                    "resultant force",
                    "momentum",
                    "conservation of momentum",
                    "weight",
                    "normal contact",
                ),
            ),
            SubtopicSpec(
                id="2.3",
                topic_id=2,
                name="2.3. Moments",
                pmt_question_packs=("Moments",),
                keywords=("moment", "pivot", "torque", "centre of gravity", "equilibrium"),
            ),
            SubtopicSpec(
                id="2.4",
                topic_id=2,
                name="2.4. Energy and Efficiency",
                pmt_question_packs=(
                    "Work, Energy and Power (MCQ Only)",
                    "Work, Energy and Power",
                ),
                keywords=(
                    "work done",
                    "kinetic energy",
                    "gravitational potential",
                    "power",
                    "efficiency",
                ),
            ),
        ),
        keywords=(
            "suvat",
            "projectile",
            "kinematic",
            "newton",
            "moment",
            "pivot",
            "work done",
            "efficiency",
            "free fall",
            "free-body",
            "momentum",
            "slope",
            "inclined plane",
        ),
        suggested_sim="projectile",
    ),
    TopicSpec(
        id=3,
        name="Electric Circuits",
        spec_range="31-46",
        papers=(1, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/electric-circuits/",
        core_practicals=(2, 3, 12),
        subtopics=(
            SubtopicSpec(
                id="3.1",
                topic_id=3,
                name="3.1. Electric Circuits",
                pmt_question_packs=(
                    "Electrical Circuits and Internal Resistance (MCQ Only)",
                    "Electrical Circuits and Internal Resistance",
                ),
                keywords=(
                    "kirchhoff",
                    "potential divider",
                    "internal resistance",
                    "emf",
                    "e.m.f",
                    "terminal p.d",
                    "lost volts",
                    "series",
                    "parallel",
                    "thermistor",
                    "ldr",
                ),
            ),
            SubtopicSpec(
                id="3.2",
                topic_id=3,
                name="3.2. Resistance and Resistivity",
                pmt_question_packs=(
                    "Electrical Quantities and Components (MCQ Only)",
                    "Electrical Quantities and Components",
                ),
                keywords=(
                    "resistivity",
                    "drift velocity",
                    "nqva",
                    "ohm",
                    "filament",
                    "diode",
                    "charge carrier",
                    "potential difference",
                    "power",
                ),
            ),
        ),
        keywords=(
            "circuit",
            "resistivity",
            "internal resistance",
            "emf",
            "e.m.f",
            "potential divider",
            "thermistor",
            "ldr",
            "kirchhoff",
            "drift velocity",
            "filament",
            "diode",
            "ohm",
            "ammeter",
            "voltmeter",
        ),
    ),
    TopicSpec(
        id=4,
        name="Materials",
        spec_range="47-58",
        papers=(2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/materials/",
        core_practicals=(4, 5),
        subtopics=(
            SubtopicSpec(
                id="4.1",
                topic_id=4,
                name="4.1. Fluids (Density, Upthrust, Viscosity & Stokes' Law)",
                pmt_question_packs=("Fluids",),
                keywords=(
                    "density",
                    "upthrust",
                    "archimedes",
                    "viscosity",
                    "stokes",
                    "laminar",
                    "turbulent",
                    "terminal velocity",
                    "drag",
                ),
            ),
            SubtopicSpec(
                id="4.2",
                topic_id=4,
                name="4.2. Solids (Hooke's Law, Stress, Strain & Young Modulus)",
                pmt_question_packs=("Solids (MCQ Only)", "Solids"),
                keywords=(
                    "hooke",
                    "young modulus",
                    "stress",
                    "strain",
                    "elastic",
                    "plastic",
                    "brittle",
                    "ductile",
                    "yield",
                    "spring constant",
                ),
            ),
        ),
        keywords=(
            "materials",
            "young modulus",
            "stress",
            "strain",
            "hooke",
            "stokes",
            "viscosity",
            "upthrust",
            "laminar",
            "turbulent",
            "density",
            "brittle",
            "ductile",
        ),
    ),
    TopicSpec(
        id=5,
        name="Waves and Particle Nature of Light",
        spec_range="59-96",
        papers=(2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/waves-and-particle-nature-of-light/",
        core_practicals=(6, 7, 8),
        subtopics=(
            SubtopicSpec(
                id="5.1",
                topic_id=5,
                name="5.1. Progressive and Stationary Waves",
                pmt_question_packs=(
                    "Wave Properties and Stationary Waves (MCQ Only)",
                    "Wave Properties and Stationary Waves",
                ),
                keywords=(
                    "stationary wave",
                    "standing wave",
                    "node",
                    "antinode",
                    "superposition",
                    "coherence",
                    "path difference",
                    "phase difference",
                    "transverse",
                    "longitudinal",
                    "polarisation",
                    "pulse-echo",
                ),
            ),
            SubtopicSpec(
                id="5.2",
                topic_id=5,
                name="5.2. TIR and Lenses",
                pmt_question_packs=(
                    "Reflection, Refraction and Lenses (MCQ Only)",
                    "Reflection, Refraction and Lenses",
                ),
                keywords=(
                    "refraction",
                    "refractive index",
                    "snell",
                    "critical angle",
                    "total internal reflection",
                    "lens",
                    "focal length",
                    "magnification",
                    "real image",
                    "virtual image",
                ),
            ),
            SubtopicSpec(
                id="5.3",
                topic_id=5,
                name="5.3. Diffraction and the Nature of Light",
                pmt_question_packs=(
                    "Interference and Diffraction (MCQ Only)",
                    "Interference and Diffraction",
                    "Particle Nature of Light and The Wave-Particle Duality (MCQ Only)",
                    "Particle Nature of Light and The Wave-Particle Duality",
                ),
                keywords=(
                    "diffraction grating",
                    "de broglie",
                    "photoelectric",
                    "work function",
                    "threshold frequency",
                    "photon",
                    "stopping potential",
                    "energy level",
                    "absorption spectrum",
                    "emission spectrum",
                ),
            ),
        ),
        keywords=(
            "wave",
            "standing wave",
            "stationary wave",
            "superposition",
            "diffraction",
            "refraction",
            "lens",
            "critical angle",
            "photoelectric",
            "photon",
            "work function",
            "threshold frequency",
            "de broglie",
            "polarisation",
            "energy level",
            "spectrum",
        ),
        suggested_sim="standing_waves",
    ),
    TopicSpec(
        id=6,
        name="Further Mechanics",
        spec_range="97-107",
        papers=(1, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/further-mechanics/",
        core_practicals=(9, 10),
        subtopics=(
            SubtopicSpec(
                id="6.1",
                topic_id=6,
                name="6.1. Impulse and Collisions in 2D",
                pmt_question_packs=("Impulse and Collisions in 2D",),
                keywords=(
                    "impulse",
                    "2d collision",
                    "elastic collision",
                    "inelastic collision",
                    "p^2/2m",
                    "change in momentum",
                ),
            ),
            SubtopicSpec(
                id="6.2",
                topic_id=6,
                name="6.2. Circular Motion",
                pmt_question_packs=("Circular Motion",),
                keywords=(
                    "circular motion",
                    "centripetal",
                    "angular velocity",
                    "radian",
                    "conical pendulum",
                    "banked track",
                ),
            ),
        ),
        keywords=(
            "impulse",
            "circular motion",
            "centripetal",
            "angular velocity",
            "conical pendulum",
            "2d collision",
            "inelastic",
            "radian",
        ),
    ),
    TopicSpec(
        id=7,
        name="Electric and Magnetic Fields",
        spec_range="108-129",
        papers=(1, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/electric-magnetic-fields/",
        core_practicals=(11,),
        subtopics=(
            SubtopicSpec(
                id="7.1",
                topic_id=7,
                name="7.1. Electric Fields",
                pmt_question_packs=("Electric Fields (MCQ Only)", "Electric Fields"),
                keywords=(
                    "coulomb",
                    "electric field",
                    "radial field",
                    "parallel plates",
                    "electric potential",
                    "equipotential",
                    "permittivity",
                ),
            ),
            SubtopicSpec(
                id="7.2",
                topic_id=7,
                name="7.2. Capacitors",
                pmt_question_packs=("Capacitance",),
                keywords=(
                    "capacitor",
                    "capacitance",
                    "time constant",
                    "rc",
                    "exponential discharge",
                    "charging",
                ),
            ),
            SubtopicSpec(
                id="7.3",
                topic_id=7,
                name="7.3. Magnetic Fields",
                pmt_question_packs=(
                    "Magnetic Fields and Alternating Current (MCQ Only)",
                    "Magnetic Fields and Alternating Current",
                ),
                keywords=(
                    "magnetic flux",
                    "flux linkage",
                    "faraday",
                    "lenz",
                    "fleming",
                    "induced emf",
                    "alternating current",
                    "rms",
                    "bqv",
                    "bil",
                ),
            ),
        ),
        keywords=(
            "coulomb",
            "electric field",
            "electric potential",
            "capacitor",
            "capacitance",
            "time constant",
            "magnetic",
            "flux linkage",
            "faraday",
            "lenz",
            "rms",
            "alternating current",
        ),
    ),
    TopicSpec(
        id=8,
        name="Nuclear and Particle Physics",
        spec_range="130-143",
        papers=(1, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/nuclear-particle-physics/",
        subtopics=(
            SubtopicSpec(
                id="8.1",
                topic_id=8,
                name="8.1. Nuclear Physics (Rutherford, Accelerators & Detectors)",
                pmt_question_packs=("Nuclear Structure and Particle Accelerators",),
                keywords=(
                    "rutherford",
                    "thermionic",
                    "linac",
                    "cyclotron",
                    "synchrotron",
                    "bubble chamber",
                    "deep inelastic",
                    "nucleon",
                    "time dilation",
                ),
            ),
            SubtopicSpec(
                id="8.2",
                topic_id=8,
                name="8.2. Particle Physics (Standard Model & Conservation Laws)",
                pmt_question_packs=(
                    "Particle Physics and The Standard Model (MCQ Only)",
                    "Particle Physics and The Standard Model",
                ),
                keywords=(
                    "quark",
                    "lepton",
                    "baryon",
                    "meson",
                    "pion",
                    "muon",
                    "neutrino",
                    "antiparticle",
                    "annihilation",
                    "pair production",
                    "mev/c",
                    "strangeness",
                ),
            ),
        ),
        keywords=(
            "rutherford",
            "linac",
            "cyclotron",
            "quark",
            "lepton",
            "baryon",
            "meson",
            "pion",
            "muon",
            "annihilation",
            "pair production",
            "thermionic",
            "mev/c",
            "standard model",
        ),
    ),
    TopicSpec(
        id=9,
        name="Thermodynamics",
        spec_range="144-154",
        papers=(2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/thermodynamics/",
        core_practicals=(12, 13, 14),
        subtopics=(
            SubtopicSpec(
                id="9.1",
                topic_id=9,
                name="9.1. Thermal Physics (SHC, Latent Heat & Blackbody Radiation)",
                pmt_question_packs=(
                    "Thermal Energy Transfer and Temperature",
                    "Blackbody Radiation",
                ),
                keywords=(
                    "specific heat capacity",
                    "latent heat",
                    "internal energy",
                    "kelvin",
                    "absolute zero",
                    "stefan-boltzmann",
                    "wien",
                    "blackbody",
                    "black-body",
                ),
            ),
            SubtopicSpec(
                id="9.2",
                topic_id=9,
                name="9.2. Gas Laws (Ideal Gas & Kinetic Theory)",
                pmt_question_packs=("Kinetic Theory and Ideal Gases",),
                keywords=(
                    "boyle",
                    "charles",
                    "ideal gas",
                    "pv=nkt",
                    "kinetic theory",
                    "rms speed",
                    "boltzmann",
                ),
            ),
        ),
        keywords=(
            "thermodynamics",
            "specific heat",
            "latent heat",
            "ideal gas",
            "boyle",
            "kinetic theory",
            "kelvin",
            "absolute zero",
            "stefan-boltzmann",
            "wien",
            "blackbody",
        ),
    ),
    TopicSpec(
        id=10,
        name="Space",
        spec_range="155-163",
        papers=(2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/space/",
        subtopics=(
            SubtopicSpec(
                id="10.1",
                topic_id=10,
                name="10.1. Space Distances and Stars",
                pmt_question_packs=("Astronomical Distances and Stars",),
                keywords=(
                    "parallax",
                    "standard candle",
                    "cepheid",
                    "supernova",
                    "hertzsprung",
                    "h-r diagram",
                    "main sequence",
                    "red giant",
                    "white dwarf",
                    "luminosity",
                    "flux",
                ),
            ),
            SubtopicSpec(
                id="10.2",
                topic_id=10,
                name="10.2. Red Shift and the Universe",
                pmt_question_packs=("Doppler Effect, Redshift and Hubble's Law",),
                keywords=(
                    "redshift",
                    "doppler",
                    "hubble",
                    "age of the universe",
                    "big bang",
                    "cmbr",
                    "dark matter",
                    "dark energy",
                    "critical density",
                ),
            ),
        ),
        keywords=(
            "space",
            "star",
            "parallax",
            "standard candle",
            "h-r diagram",
            "luminosity",
            "redshift",
            "hubble",
            "dark matter",
            "dark energy",
            "supernova",
            "white dwarf",
        ),
    ),
    TopicSpec(
        id=11,
        name="Nuclear Radiation",
        spec_range="164-173",
        papers=(2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/nuclear-radiation/",
        core_practicals=(15,),
        subtopics=(
            SubtopicSpec(
                id="11.1",
                topic_id=11,
                name="11.1. Nuclear Radiation (Alpha, Beta, Gamma & Decay)",
                pmt_question_packs=("Nuclear Radiation and Radioactive Decay",),
                keywords=(
                    "alpha",
                    "beta",
                    "gamma",
                    "background count",
                    "half-life",
                    "decay constant",
                    "activity",
                    "random",
                    "spontaneous",
                    "gm tube",
                ),
            ),
            SubtopicSpec(
                id="11.2",
                topic_id=11,
                name="11.2. Nuclear Energy (Binding Energy, Fission & Fusion)",
                pmt_question_packs=("Nuclear Binding Energy, Fission and Fusion",),
                keywords=(
                    "binding energy",
                    "mass defect",
                    "atomic mass unit",
                    "fission",
                    "fusion",
                    "strong nuclear",
                ),
            ),
        ),
        keywords=(
            "radioactive",
            "half-life",
            "decay constant",
            "activity",
            "binding energy",
            "mass defect",
            "fission",
            "fusion",
            "gamma",
            "alpha",
            "beta",
            "background",
            "spontaneous",
        ),
    ),
    TopicSpec(
        id=12,
        name="Gravitational Fields",
        spec_range="174-178",
        papers=(2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/gravitational-fields/",
        subtopics=(
            SubtopicSpec(
                id="12.1",
                topic_id=12,
                name="12. Gravitational Fields (Newton's Law, Potential & Orbits)",
                pmt_question_packs=("Gravitational Fields",),
                keywords=(
                    "universal gravitation",
                    "gravitational field",
                    "gravitational potential",
                    "kepler",
                    "geostationary",
                    "satellite",
                    "orbit",
                    "escape",
                ),
            ),
        ),
        keywords=(
            "gravitational",
            "orbit",
            "satellite",
            "geostationary",
            "kepler",
            "planet",
            "gm/r",
            "gravitational potential",
        ),
    ),
    TopicSpec(
        id=13,
        name="Oscillations",
        spec_range="179-191",
        papers=(2, 3),
        pmt_url="https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/oscillations/",
        core_practicals=(16,),
        subtopics=(
            SubtopicSpec(
                id="13.1",
                topic_id=13,
                name="13. Oscillations (SHM, Resonance & Damping)",
                pmt_question_packs=("Oscillations (MCQ Only)", "Oscillations"),
                keywords=(
                    "shm",
                    "simple harmonic",
                    "pendulum",
                    "mass-spring",
                    "resonance",
                    "natural frequency",
                    "driving frequency",
                    "damping",
                    "critical damping",
                    "amplitude",
                    "phase",
                ),
            ),
        ),
        keywords=(
            "oscillation",
            "shm",
            "simple harmonic",
            "pendulum",
            "resonance",
            "damping",
            "natural frequency",
            "mass-spring",
        ),
        suggested_sim="shm_oscillator",
    ),
)

TOPICS_BY_ID: dict[int, TopicSpec] = {t.id: t for t in TOPICS}
SUBTOPICS_BY_ID: dict[str, SubtopicSpec] = {
    st.id: st for t in TOPICS for st in t.subtopics
}


def get_topic(topic_id: int) -> TopicSpec | None:
    return TOPICS_BY_ID.get(topic_id)


def get_topics_by_paper(paper: int) -> list[TopicSpec]:
    return [t for t in TOPICS if paper in t.papers]


def infer_topic_from_text(text: str) -> tuple[int | None, str | None]:
    """Infer best-matching (topic_id, subtopic_id) from free text using domain keywords."""
    lowered = text.lower()
    best_topic: int | None = None
    best_topic_score = 0
    for topic in TOPICS:
        score = 0
        if f"topic {topic.id}" in lowered or topic.name.lower() in lowered:
            score += 5
        for kw in topic.keywords:
            if kw in lowered:
                score += 2 if " " in kw else 1
        if score > best_topic_score:
            best_topic_score = score
            best_topic = topic.id

    if best_topic is None or best_topic_score == 0:
        return None, None

    topic_spec = TOPICS_BY_ID[best_topic]
    best_sub = topic_spec.subtopics[0].id if topic_spec.subtopics else None
    best_sub_score = 0
    for st in topic_spec.subtopics:
        st_score = sum(2 if " " in kw else 1 for kw in st.keywords if kw in lowered)
        if st_score > best_sub_score:
            best_sub_score = st_score
            best_sub = st.id
    return best_topic, best_sub
