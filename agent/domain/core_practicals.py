"""Structured reference data for all 16 Edexcel 9PH0 Core Practicals (CP 01 - CP 16)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from agent.domain.syllabus import PMT_PRACTICALS_URL


@dataclass(frozen=True)
class CorePracticalSpec:
    id: int
    code: str
    title: str
    topic_id: int
    apparatus: tuple[str, ...]
    governing_equation: str
    linear_graph: str
    gradient_meaning: str
    intercept_meaning: str
    systematic_errors: tuple[str, ...]
    random_errors: tuple[str, ...]
    improvements: tuple[str, ...]
    safety: tuple[str, ...]
    pmt_url: str = PMT_PRACTICALS_URL


CORE_PRACTICALS: tuple[CorePracticalSpec, ...] = (
    CorePracticalSpec(
        id=1,
        code="CP 01",
        title="Determine the acceleration of a freely-falling object",
        topic_id=2,
        apparatus=(
            "Electromagnet or mechanical clamp release",
            "Dense steel sphere or dowel with interrupt card",
            "Trapdoor switch or two light gates + data logger",
            "Metre rule, plumb line, set square",
        ),
        governing_equation=r"h = \frac{1}{2}gt^2 \quad \text{or} \quad v^2 = 2gh",
        linear_graph=r"Plot $t^2$ (y-axis) against $h$ (x-axis), or $v^2$ against $h$",
        gradient_meaning=r"$\text{gradient} = \frac{2}{g}$ (for $t^2$ vs $h$) or $2g$ (for $v^2$ vs $h$)",
        intercept_meaning="Should pass through origin; non-zero intercept indicates timing delay (e.g. residual magnetism) or ruler zero offset",
        systematic_errors=(
            "Residual magnetism delays release from electromagnet (overestimates t, underestimates g)",
            "Air resistance reduces acceleration below 9.81 m s^-2",
            "Metre rule not vertical (overestimates measured h)",
        ),
        random_errors=(
            "Parallax error when reading drop height h",
            "Slight variation in drop alignment through light gate",
        ),
        improvements=(
            "Use two light gates to eliminate electromagnet release delay",
            "Use a small dense steel sphere to minimise air resistance",
            "Check rule is vertical with a plumb line and read at eye level with a set square",
            "Repeat timing 3 times at >= 6 heights and calculate a mean to reduce the effect of random errors",
        ),
        safety=("Place a soft catch pad or sand tray beneath the falling sphere to protect feet and floor",),
    ),
    CorePracticalSpec(
        id=2,
        code="CP 02",
        title="Determine the electrical resistivity of a material",
        topic_id=3,
        apparatus=(
            "Constantan or nichrome resistance wire taped along a metre rule",
            "Micrometer screw gauge (0.01 mm resolution)",
            "DC power supply, ammeter, voltmeter, variable resistor, flying lead/jockey",
        ),
        governing_equation=r"R = \frac{\rho l}{A}, \quad A = \frac{\pi d^2}{4}",
        linear_graph=r"Plot $R$ (y-axis) against $l$ (x-axis)",
        gradient_meaning=r"$\text{gradient} = \frac{\rho}{A} \Rightarrow \rho = \text{gradient} \times \frac{\pi d^2}{4}$",
        intercept_meaning="Positive y-intercept represents contact resistance of clips/leads (eliminated by using gradient)",
        systematic_errors=(
            "Zero error on micrometer screw gauge",
            "Joule heating raises wire temperature and resistivity",
            "Contact resistance at crocodile clips",
        ),
        random_errors=(
            "Non-uniform wire diameter along its length",
            "Parallax when reading length l on metre rule",
        ),
        improvements=(
            "Check and subtract micrometer zero error",
            "Measure diameter d at >= 3 positions and perpendicular orientations (d is squared so %U doubles)",
            "Use low current and switch off circuit between readings to prevent heating",
        ),
        safety=("Keep current low so wire does not become hot and cause burns",),
    ),
    CorePracticalSpec(
        id=3,
        code="CP 03",
        title="Determine the e.m.f. and internal resistance of an electrical cell",
        topic_id=3,
        apparatus=(
            "1.5 V dry cell (optionally with hidden series resistor)",
            "Variable resistor (rheostat)",
            "Digital ammeter, high-resistance digital voltmeter, switch, connecting leads",
        ),
        governing_equation=r"V = \varepsilon - Ir",
        linear_graph=r"Plot terminal p.d. $V$ (y-axis) against current $I$ (x-axis)",
        gradient_meaning=r"$\text{gradient} = -r$ (negative internal resistance)",
        intercept_meaning=r"$y$-intercept $= \varepsilon$ (e.m.f. of cell when $I = 0$)",
        systematic_errors=(
            "Voltmeter has finite resistance and draws tiny current",
            "Cell discharges and heats up during readings, shifting e.m.f. and internal resistance",
        ),
        random_errors=(
            "Small meter fluctuations and variable-resistor contact jitter",
        ),
        improvements=(
            "Open the switch between readings to prevent cell depletion and heating",
            "Take a wide spread of currents to minimise extrapolation uncertainty in the y-intercept",
            "Include a protective fixed resistor in series to prevent short-circuit overheating",
        ),
        safety=("Avoid short-circuiting the cell to prevent battery overheating or leakage",),
    ),
    CorePracticalSpec(
        id=4,
        code="CP 04",
        title="Use a falling-ball method to determine the viscosity of a liquid",
        topic_id=4,
        apparatus=(
            "Tall wide measuring cylinder filled with viscous liquid (e.g. glycerol)",
            "Steel ball bearings of several diameters",
            "Micrometer screw gauge, top-pan balance, metre rule, rubber bands, stopwatch or camera, magnet",
        ),
        governing_equation=r"W = U + 6\pi\eta r v \Rightarrow \eta = \frac{2r^2 g(\rho_s - \rho_f)}{9v}",
        linear_graph=r"Plot terminal velocity $v$ (y-axis) against $r^2$ (x-axis)",
        gradient_meaning=r"$\text{gradient} = \frac{2g(\rho_s - \rho_f)}{9\eta}$",
        intercept_meaning="Should pass through origin if laminar Stokes flow holds",
        systematic_errors=(
            "Ball has not reached terminal velocity before passing the upper marker",
            "Wall drag effects in a narrow cylinder (non-laminar/turbulent eddies)",
            "Liquid temperature changes during experiment (viscosity is strongly temperature-dependent)",
        ),
        random_errors=(
            "Human reaction time on stopwatch",
            "Parallax error judging when ball crosses rubber bands",
        ),
        improvements=(
            "Place three equally spaced markers well below surface to verify constant terminal speed",
            "Use a wide cylinder and film against a vertical scale to eliminate reaction-time and parallax errors",
            "Monitor and keep fluid temperature constant",
        ),
        safety=("Clean up any glycerol spills immediately to prevent slipping hazards",),
    ),
    CorePracticalSpec(
        id=5,
        code="CP 05",
        title="Determine the Young modulus of a material",
        topic_id=4,
        apparatus=(
            "Long thin metal wire (~2 m) clamped at bench end passing over pulley",
            "Slotted masses (100 g increments), paper marker / Vernier scale or travelling microscope",
            "Micrometer screw gauge, metre rule, G-clamp, safety goggles, sand tray",
        ),
        governing_equation=r"E = \frac{\sigma}{\varepsilon} = \frac{Fl}{A\Delta x}",
        linear_graph=r"Plot tensile stress $\sigma$ (y-axis) against strain $\varepsilon$ (x-axis), or $F$ vs $\Delta x$",
        gradient_meaning=r"$\text{gradient} = E$ (for $\sigma$ vs $\varepsilon$) or $\frac{EA}{l}$ (for $F$ vs $\Delta x$)",
        intercept_meaning="Origin for straight elastic region; initial non-linear toe arises from kinks straightening",
        systematic_errors=(
            "Wire slips at clamped end (overestimates extension)",
            "Initial kinks in wire or bench flexing",
            "Exceeding elastic limit causes permanent plastic deformation",
        ),
        random_errors=(
            "Small extension readings give high %U",
            "Non-uniform cross-sectional diameter along wire (d^2 doubles %U)",
        ),
        improvements=(
            "Use a long, thin wire so extension Delta x is larger, reducing %U",
            "Apply a small initial tensioning load to remove kinks before zeroing marker",
            "Take loading AND unloading readings to verify no plastic deformation occurred",
            "Measure d at multiple points and perpendicular orientations with a micrometer",
        ),
        safety=(
            "Wear safety goggles at all times in case the tensioned wire snaps and whips back",
            "Place a sand tray or cushioned mat directly under the hanging masses",
        ),
    ),
    CorePracticalSpec(
        id=6,
        code="CP 06",
        title="Determine the speed of sound in air using a 2-beam oscilloscope, signal generator, speaker and microphone",
        topic_id=5,
        apparatus=(
            "Signal generator, loudspeaker, microphone on sliding track",
            "Two-beam cathode-ray oscilloscope (CRO), metre rule",
        ),
        governing_equation=r"v = f\lambda, \quad f = \frac{1}{T}",
        linear_graph=r"Plot distance moved $d$ against number of wavelengths $n$ (or $\lambda$ vs $1/f$)",
        gradient_meaning=r"$\text{gradient} = \lambda$ (for $d$ vs $n$), or $v$ (for $\lambda$ vs $1/f$)",
        intercept_meaning="Initial microphone separation offset",
        systematic_errors=(
            "Uncalibrated signal generator frequency dial or CRO time-base",
            "Sound reflections from bench or walls interfering with direct progressive wave",
        ),
        random_errors=(
            "Judging exact in-phase peak alignment of the two CRO traces",
            "Parallax reading microphone position on metre rule",
        ),
        improvements=(
            "Move microphone across n full wavelengths (e.g. 5 lambda) and divide total distance by n to reduce %U",
            "Determine frequency directly from the CRO time-base rather than relying on the dial",
            "Orient speaker into open space or line bench with acoustic foam to reduce reflections",
        ),
        safety=("Keep loudspeaker volume at a comfortable level to avoid hearing damage",),
    ),
    CorePracticalSpec(
        id=7,
        code="CP 07",
        title="Investigate the effects of length, tension and mass per unit length on the frequency of a vibrating string or wire",
        topic_id=5,
        apparatus=(
            "Vibration generator + signal generator",
            "String/wire over pulley attached to slotted masses, wooden bridge/prism",
            "Metre rule, top-pan balance",
        ),
        governing_equation=r"f_1 = \frac{1}{2l}\sqrt{\frac{T}{\mu}}, \quad v = \sqrt{\frac{T}{\mu}}",
        linear_graph=r"Plot $f$ vs $1/l$, $f^2$ vs $T$, or $f$ vs $1/\sqrt{\mu}$",
        gradient_meaning=r"For $f$ vs $1/l$: $\text{grad} = \frac{1}{2}\sqrt{T/\mu}$; for $f^2$ vs $T$: $\text{grad} = \frac{1}{4l^2\mu}$",
        intercept_meaning="Origin",
        systematic_errors=(
            "Friction at the pulley means tension T != mg",
            "Wire stretches slightly under high tension, reducing mass per unit length mu",
            "Signal generator frequency calibration offset",
        ),
        random_errors=(
            "Judging exact resonant frequency for maximum antinode amplitude",
            "Parallax measuring vibrating length l between bridge and pulley",
        ),
        improvements=(
            "Measure mass of a very long length of string before cutting to reduce %U in mu = m/l",
            "Verify multiple harmonics (n loops) and check with a stroboscope if available",
        ),
        safety=("Wear safety goggles when stretching thin metal wires under large tensions",),
    ),
    CorePracticalSpec(
        id=8,
        code="CP 08",
        title="Determine the wavelength of light from a laser or other light source using a diffraction grating",
        topic_id=5,
        apparatus=(
            "Class 2 laser (e.g. diode/He-Ne)",
            "Diffraction grating (known lines per mm N -> d = 1/N)",
            "Matte viewing screen, metre rule / tape measure, set square",
        ),
        governing_equation=r"n\lambda = d\sin\theta, \quad \tan\theta = \frac{x}{D}",
        linear_graph=r"Plot $\sin\theta$ (y-axis) against order $n$ (x-axis)",
        gradient_meaning=r"$\text{gradient} = \frac{\lambda}{d} \Rightarrow \lambda = d \times \text{gradient}$",
        intercept_meaning="Origin",
        systematic_errors=(
            "Grating not perpendicular to laser beam (causes asymmetric left/right orders)",
            "Confusing N (lines per m) with grating spacing d = 1/N",
            "Distance D not measured perpendicularly to screen",
        ),
        random_errors=(
            "Judging the exact centre of finite-width bright maxima on screen",
            "Ruler resolution error on small fringe distances",
        ),
        improvements=(
            "Measure distance 2x between matching -n and +n orders on both sides and halve (halves %U and checks symmetry)",
            "Use a large grating-to-screen distance D (>= 1.5 m) to increase x and reduce %U",
            "Darken the room so higher-order maxima are clearly visible",
        ),
        safety=(
            "Use Class 2 laser only; never look directly into beam or shiny specular reflections",
            "Display laser warning sign, keep beam below eye level, and terminate on a matte screen",
        ),
    ),
    CorePracticalSpec(
        id=9,
        code="CP 09",
        title="Investigate the relationship between the force exerted on an object and its change of momentum",
        topic_id=6,
        apparatus=(
            "Air track or dynamics trolley on runway",
            "Slotted masses on hanger over low-friction pulley",
            "Interrupt card, light gate(s) + data logger, top-pan balance, Vernier calipers",
        ),
        governing_equation=r"F\Delta t = \Delta p = m(v - u)",
        linear_graph=r"Plot $\Delta p$ against $F\Delta t$ (or $v$ against $t$ for constant $F$)",
        gradient_meaning=r"$\text{gradient} = 1$ (for $\Delta p$ vs $F\Delta t$) or $F/m_{\text{total}}$ (for $v$ vs $t$)",
        intercept_meaning="Origin (non-zero intercept indicates uncompensated friction)",
        systematic_errors=(
            "Runway friction opposing trolley motion",
            "Forgetting to include mass of falling hanger in total accelerating mass (M + m)",
            "Pulley friction reducing string tension",
        ),
        random_errors=(
            "Interrupt card passing through light gate slightly tilted",
            "Inconsistent release point",
        ),
        improvements=(
            "Friction-compensate the runway (or use an air track)",
            "Transfer masses from trolley to hanger so total accelerating mass stays constant",
            "Measure interrupt card width with Vernier calipers",
        ),
        safety=("Place a catch tray/cushion beneath the falling slotted masses",),
    ),
    CorePracticalSpec(
        id=10,
        code="CP 10",
        title="Use ICT to analyse collisions between small spheres, e.g. ball bearings on a table top",
        topic_id=6,
        apparatus=(
            "Smooth level horizontal surface (glass plate/tabletop)",
            "Steel or glass ball bearings, launch ramp",
            "High-fps overhead video camera + calibration ruler + tracking software (e.g. Tracker)",
        ),
        governing_equation=r"\sum \vec{p}_{\text{before}} = \sum \vec{p}_{\text{after}} \quad (\text{in } x \text{ and } y \text{ independently})",
        linear_graph="Vector momentum diagram or x(t), y(t) position-time traces from video tracker",
        gradient_meaning="Gradient of x(t) and y(t) before/after collision gives velocity components v_x, v_y",
        intercept_meaning="Initial ball coordinates",
        systematic_errors=(
            "Camera not mounted directly vertically overhead (parallax/perspective distortion)",
            "Tabletop not completely horizontal (gravity component changes momentum)",
            "Rolling friction and rotational kinetic energy not included in translational KE",
        ),
        random_errors=(
            "Motion blur between video frames",
            "Uncertainty locating exact centre of each sphere per frame",
        ),
        improvements=(
            "Level the surface in two perpendicular axes with a spirit level",
            "Mount camera rigidly directly overhead and place calibration ruler at sphere-centre height",
            "Use high frame rate and bright illumination to minimise motion blur",
        ),
        safety=("Use a low rim around the table to stop ball bearings rolling onto the floor (slip hazard)",),
    ),
    CorePracticalSpec(
        id=11,
        code="CP 11",
        title="Use an oscilloscope or data logger to display and analyse the potential difference (p.d.) across a capacitor as it charges and discharges through a resistor",
        topic_id=7,
        apparatus=(
            "Electrolytic capacitor (e.g. 470-4700 uF), high-value resistor (10-100 kOhm)",
            "DC power supply, two-way (SPDT) switch",
            "Voltage sensor + data logger (or high-resistance voltmeter + stopwatch / CRO)",
        ),
        governing_equation=r"V = V_0 e^{-t/RC} \Rightarrow \ln V = \ln V_0 - \frac{t}{RC}",
        linear_graph=r"Plot $\ln(V / \text{V})$ (y-axis) against $t / \text{s}$ (x-axis)",
        gradient_meaning=r"$\text{gradient} = -\frac{1}{RC} = -\frac{1}{\tau}$",
        intercept_meaning=r"$y$-intercept $= \ln V_0$",
        systematic_errors=(
            "Finite voltmeter resistance in parallel with R lowers effective discharge resistance",
            "Capacitor tolerance (typically +/- 20%) differs from printed nominal value",
            "Zero offset on voltage sensor",
        ),
        random_errors=(
            "Simultaneous reading of stopwatch and voltmeter (eliminated by data logger)",
        ),
        improvements=(
            "Use a data logger with high sampling rate to eliminate reaction-time and simultaneous-reading errors",
            "Choose R and C so time constant RC ~ 20-60 s if logging manually",
        ),
        safety=(
            "Connect electrolytic capacitors with strictly correct polarity and never exceed rated working voltage (risk of bursting/venting)",
        ),
    ),
    CorePracticalSpec(
        id=12,
        code="CP 12",
        title="Calibrate a thermistor in a potential divider circuit as a thermostat",
        topic_id=9,
        apparatus=(
            "Waterproofed NTC thermistor, fixed resistor R",
            "DC power supply, digital voltmeter",
            "Beaker of water/ice, heater/water bath, thermometer/temperature probe, stirrer",
        ),
        governing_equation=r"V_{\text{out}} = V_{\text{in}}\frac{R}{R + R_{\text{th}}}",
        linear_graph=r"Plot calibration curve of $V_{\text{out}}$ (y-axis) against temperature $\theta$ (x-axis)",
        gradient_meaning=r"Gradient $\frac{\Delta V_{\text{out}}}{\Delta \theta}$ gives sensitivity (V K^-1) of thermostat",
        intercept_meaning="Output p.d. at 0 deg C",
        systematic_errors=(
            "Self-heating of thermistor if supply voltage/current is too large",
            "Thermal lag between thermometer and thermistor if water heated too fast",
            "Non-uniform temperature in unstirred water bath",
        ),
        random_errors=(
            "Parallax reading liquid-in-glass thermometer",
            "Voltmeter digit fluctuation",
        ),
        improvements=(
            "Stir water continuously and heat/cool slowly so thermistor and thermometer stay in thermal equilibrium",
            "Keep supply voltage low to minimise ohmic self-heating of thermistor",
            "Choose fixed resistor R approximately equal to R_th at the target operating temperature to maximise sensitivity",
        ),
        safety=("Handle hot water and heating apparatus carefully to prevent scalds; keep electrical supply clear of water",),
    ),
    CorePracticalSpec(
        id=13,
        code="CP 13",
        title="Determine the specific latent heat of a phase change",
        topic_id=9,
        apparatus=(
            "Crushed ice at 0 deg C in funnel over beaker + identical control funnel without heater",
            "Low-voltage immersion heater, ammeter, voltmeter (or joulemeter), stopwatch, top-pan balance",
        ),
        governing_equation=r"VIt = \Delta m\, L, \quad \Delta m = m_{\text{heated}} - m_{\text{control}}",
        linear_graph=r"Plot electrical energy supplied $E = VIt$ against corrected mass melted $\Delta m$",
        gradient_meaning=r"$\text{gradient} = L$ (specific latent heat)",
        intercept_meaning="Zero when thermal energy from surroundings is corrected via control funnel",
        systematic_errors=(
            "Thermal energy transferred FROM room surroundings melts extra ice (underestimates L_fusion if uncorrected)",
            "Thermal energy lost TO surroundings during boiling (overestimates L_vaporisation)",
            "Ice initially below 0 deg C (some energy heats ice before melting)",
            "Melted water trapped/clinging to crushed ice",
        ),
        random_errors=(
            "Fluctuations in V and I during heating",
            "Inconsistent dripping rate at start/end of timing",
        ),
        improvements=(
            "Run an identical control funnel (unpowered heater) for the same time t and subtract m_control",
            "Wait until ice is dripping steadily (confirming 0 deg C) before placing dry weighed beakers underneath",
            "Fully submerge immersion heater coil in finely crushed ice and insulate apparatus",
        ),
        safety=("Switch off immersion heater before removing from ice/water so it does not overheat and burn",),
    ),
    CorePracticalSpec(
        id=14,
        code="CP 14",
        title="Investigate the relationship between pressure and volume of a gas at fixed temperature",
        topic_id=9,
        apparatus=(
            "Boyle's law apparatus (sealed glass tube of trapped dry air over oil column)",
            "Bourdon pressure gauge, foot/hand pump, release valve, volume scale",
        ),
        governing_equation=r"pV = \text{constant} \quad (\text{at constant } N, T)",
        linear_graph=r"Plot pressure $p$ (y-axis) against $1/V$ (x-axis)",
        gradient_meaning=r"$\text{gradient} = pV = NkT$ (constant at fixed temperature)",
        intercept_meaning="Origin (non-zero intercept can indicate dead volume in gauge/tubing or gauge zero error)",
        systematic_errors=(
            "Compressing gas too quickly heats trapped air (violates constant T assumption)",
            "Dead volume in connecting tube / Bourdon gauge",
            "Non-uniform bore of glass tube",
        ),
        random_errors=(
            "Parallax error reading oil meniscus level against scale",
            "Limited resolution of analogue Bourdon gauge",
        ),
        improvements=(
            "Wait 1-2 minutes after each pressure change for air temperature to equalise with room temperature",
            "Read bottom of oil meniscus at eye level to avoid parallax",
            "Take readings during both increasing and decreasing pressure",
        ),
        safety=(
            "Wear safety goggles and never exceed the maximum rated pressure of the glass tube",
        ),
    ),
    CorePracticalSpec(
        id=15,
        code="CP 15",
        title="Investigate the absorption of gamma radiation by lead",
        topic_id=11,
        apparatus=(
            "Sealed gamma source (e.g. Co-60 or Cs-137)",
            "Geiger-Muller (GM) tube + digital counter/ratemeter",
            "Lead absorber sheets of varying thickness, micrometer/Vernier calipers, metre rule, long handling tongs",
        ),
        governing_equation=r"C = C_0 e^{-\mu x} \Rightarrow \ln C = \ln C_0 - \mu x, \quad C = C_{\text{raw}} - C_{\text{bg}}",
        linear_graph=r"Plot $\ln C$ (y-axis) against lead thickness $x$ (x-axis)",
        gradient_meaning=r"$\text{gradient} = -\mu$ (linear attenuation coefficient); half-value thickness $x_{1/2} = \frac{\ln 2}{\mu}$",
        intercept_meaning=r"$y$-intercept $= \ln C_0$ (unattenuated corrected count rate)",
        systematic_errors=(
            "Failing to measure and subtract background count rate C_bg",
            "Source-to-GM tube distance changing as lead sheets are added",
            "GM tube dead time at very high count rates",
        ),
        random_errors=(
            "Intrinsic random nature of radioactive decay (count fluctuation ~ sqrt(N))",
            "Slight non-uniformity in lead sheet thickness",
        ),
        improvements=(
            "Measure background count rate over a long duration (e.g. 5-10 min) with source removed and subtract from every reading",
            "Count for a long enough period at each thickness so total count N is large (reduces fractional uncertainty)",
            "Measure each lead sheet thickness at multiple points with a micrometer and keep source-detector distance fixed",
        ),
        safety=(
            "Handle radioactive source ONLY with long tongs; never point at anyone",
            "Maximise distance, minimise exposure time, wash hands afterwards, and return source to locked lead-lined box immediately",
        ),
    ),
    CorePracticalSpec(
        id=16,
        code="CP 16",
        title="Determine the value of an unknown mass using the resonant frequencies of the oscillation of known masses",
        topic_id=13,
        apparatus=(
            "Helical spring suspended from clamp/vibration generator",
            "Known slotted masses + unknown mass, signal generator (or stopwatch + fiducial marker)",
            "Metre rule / vertical scale, top-pan balance",
        ),
        governing_equation=r"T = 2\pi\sqrt{\frac{m}{k}} \Rightarrow T^2 = \frac{4\pi^2}{k}m \quad \text{or} \quad \frac{1}{f_0^2} = \frac{4\pi^2}{k}m",
        linear_graph=r"Plot $T^2$ (or $1/f_0^2$) on y-axis against known mass $m$ on x-axis, then read unknown mass from line",
        gradient_meaning=r"$\text{gradient} = \frac{4\pi^2}{k}$",
        intercept_meaning=r"Positive y-intercept $= \frac{4\pi^2 m_{\text{eff}}}{k}$ due to effective mass of the spring/hanger",
        systematic_errors=(
            "Effective mass of spring and mass hanger shifts intercept",
            "Damping shifts resonant peak slightly below natural frequency f_0",
            "Exceeding elastic limit alters spring constant k",
        ),
        random_errors=(
            "Judging exact resonant frequency for peak amplitude",
            "Human reaction time if timing free oscillations manually",
        ),
        improvements=(
            "Scan frequency in fine steps near resonance and measure amplitude against a vertical ruler",
            "If timing free oscillations, time 10-20 complete oscillations past a fiducial marker at equilibrium (highest speed reduces timing uncertainty) and allow oscillations to settle first",
        ),
        safety=("Keep oscillations small and clamp retort stand firmly to bench; wear goggles when loading springs",),
    ),
)

CORE_PRACTICALS_BY_ID: dict[int, CorePracticalSpec] = {cp.id: cp for cp in CORE_PRACTICALS}


def get_core_practical(cp_id: int) -> CorePracticalSpec | None:
    return CORE_PRACTICALS_BY_ID.get(cp_id)


def infer_core_practical_from_text(text: str) -> int | None:
    """Detect explicit CP references (e.g. 'CP 08', 'Core Practical 15') or experiment keywords."""
    match = re.search(r"\b(?:cp|core\s+practical)\s*0?(\d{1,2})\b", text, re.IGNORECASE)
    if match:
        cp_num = int(match.group(1))
        if 1 <= cp_num <= 16:
            return cp_num

    lowered = text.lower()
    cp_hints: dict[int, tuple[str, ...]] = {
        1: ("freely-falling", "free fall", "trapdoor", "electromagnet"),
        2: ("resistivity", "constantan", "nichrome", "flying lead"),
        3: ("internal resistance", "e.m.f", "rheostat"),
        4: ("falling-ball", "falling ball", "viscosity", "glycerol", "stokes"),
        5: ("young modulus", "young's modulus", "travelling microscope"),
        6: ("speed of sound", "2-beam", "two-beam", "oscilloscope", "microphone"),
        7: ("vibrating string", "vibration generator", "mass per unit length"),
        8: ("diffraction grating", "laser", "wavelength of light"),
        9: ("change of momentum", "air track", "trolley", "impulse"),
        10: ("ict", "ball bearings on a table", "video", "tracker", "2d collision"),
        11: ("charging and discharging", "capacitor discharge", "time constant", "ln v"),
        12: ("calibrate a thermistor", "thermostat"),
        13: ("latent heat", "control funnel", "crushed ice"),
        14: ("boyle", "pressure and volume", "bourdon", "trapped air"),
        15: ("gamma radiation by lead", "lead absorber", "gm tube", "attenuation"),
        16: ("unknown mass", "resonant frequencies", "fiducial marker"),
    }
    best_id: int | None = None
    best_hits = 0
    for cp_id, phrases in cp_hints.items():
        hits = sum(1 for p in phrases if p in lowered)
        if hits > best_hits:
            best_hits = hits
            best_id = cp_id
    return best_id if best_hits > 0 else None
