"""Official Pearson Edexcel 9PH0 List of Data, Formulae and Relationships (Issue 3, Nov 2022)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PhysicalConstant:
    name: str
    symbol: str
    value: float
    display_value: str
    unit: str
    notes: str = ""


OFFICIAL_CONSTANTS: tuple[PhysicalConstant, ...] = (
    PhysicalConstant("Acceleration of free fall", "g", 9.81, "9.81", "m s^-2", "Close to Earth's surface (never use 10)"),
    PhysicalConstant("Boltzmann constant", "k", 1.38e-23, "1.38 x 10^-23", "J K^-1"),
    PhysicalConstant("Coulomb law constant", "k = 1/(4*pi*eps_0)", 8.99e9, "8.99 x 10^9", "N m^2 C^-2"),
    PhysicalConstant("Electron charge", "e", -1.60e-19, "-1.60 x 10^-19", "C"),
    PhysicalConstant("Electron mass", "m_e", 9.11e-31, "9.11 x 10^-31", "kg"),
    PhysicalConstant("Electronvolt", "1 eV", 1.60e-19, "1.60 x 10^-19", "J"),
    PhysicalConstant("Gravitational constant", "G", 6.67e-11, "6.67 x 10^-11", "N m^2 kg^-2"),
    PhysicalConstant("Gravitational field strength", "g", 9.81, "9.81", "N kg^-1", "Close to Earth's surface"),
    PhysicalConstant("Permittivity of free space", "epsilon_0", 8.85e-12, "8.85 x 10^-12", "F m^-1"),
    PhysicalConstant("Planck constant", "h", 6.63e-34, "6.63 x 10^-34", "J s"),
    PhysicalConstant("Proton mass", "m_p", 1.67e-27, "1.67 x 10^-27", "kg", "Distinct from 1 u = 1.66 x 10^-27 kg"),
    PhysicalConstant("Speed of light in a vacuum", "c", 3.00e8, "3.00 x 10^8", "m s^-1"),
    PhysicalConstant("Stefan-Boltzmann constant", "sigma", 5.67e-8, "5.67 x 10^-8", "W m^-2 K^-4"),
    PhysicalConstant("Unified atomic mass unit", "u", 1.66e-27, "1.66 x 10^-27", "kg"),
)


BOOKLET_FORMULAE_BY_TOPIC: dict[int, list[dict[str, str]]] = {
    2: [
        {"name": "Kinematic equations (SUVAT)", "latex": r"s = \frac{(u+v)t}{2},\; v = u + at,\; s = ut + \frac{1}{2}at^2,\; v^2 = u^2 + 2as"},
        {"name": "Forces & weight", "latex": r"\sum F = ma,\; g = \frac{F}{m},\; W = mg,\; \text{moment} = Fx"},
        {"name": "Momentum", "latex": r"p = mv"},
        {"name": "Work, energy, power", "latex": r"\Delta W = F\Delta s,\; E_k = \frac{1}{2}mv^2,\; \Delta E_{\text{grav}} = mg\Delta h,\; P = \frac{E}{t} = \frac{W}{t}"},
        {"name": "Efficiency", "latex": r"\text{efficiency} = \frac{\text{useful energy/power out}}{\text{total energy/power in}}"},
    ],
    3: [
        {"name": "Potential difference & resistance", "latex": r"V = \frac{W}{Q},\; R = \frac{V}{I}"},
        {"name": "Electrical power & energy", "latex": r"P = VI = I^2R = \frac{V^2}{R},\; W = VIt"},
        {"name": "Resistivity", "latex": r"R = \frac{\rho l}{A}"},
        {"name": "Current & drift velocity", "latex": r"I = \frac{\Delta Q}{\Delta t},\; I = nqvA"},
    ],
    4: [
        {"name": "Density & Stokes' law", "latex": r"\rho = \frac{m}{V},\; F = 6\pi\eta rv"},
        {"name": "Hooke's law & strain energy", "latex": r"\Delta F = k\Delta x,\; \Delta E_{\text{el}} = \frac{1}{2}F\Delta x"},
        {"name": "Young modulus", "latex": r"\sigma = \frac{F}{A},\; \varepsilon = \frac{\Delta x}{x},\; E = \frac{\sigma}{\varepsilon}"},
    ],
    5: [
        {"name": "Wave speed & string speed", "latex": r"v = f\lambda,\; v = \sqrt{\frac{T}{\mu}},\; I = \frac{P}{A}"},
        {"name": "Lenses", "latex": r"P = \frac{1}{f},\; \frac{1}{u} + \frac{1}{v} = \frac{1}{f},\; m = \frac{v}{u}"},
        {"name": "Diffraction & refraction", "latex": r"n\lambda = d\sin\theta,\; n_1\sin\theta_1 = n_2\sin\theta_2,\; n = \frac{c}{v},\; \sin C = \frac{1}{n}"},
        {"name": "Quantum & de Broglie", "latex": r"E = hf,\; hf = \phi + \frac{1}{2}mv_{\max}^2,\; \lambda = \frac{h}{p}"},
    ],
    6: [
        {"name": "Impulse & non-relativistic KE", "latex": r"F\Delta t = \Delta p,\; E_k = \frac{p^2}{2m}"},
        {"name": "Circular motion", "latex": r"v = \omega r,\; T = \frac{2\pi}{\omega},\; a = \frac{v^2}{r} = r\omega^2,\; F = ma = \frac{mv^2}{r} = mr\omega^2"},
    ],
    7: [
        {"name": "Electric fields & potential", "latex": r"F = \frac{Q_1Q_2}{4\pi\varepsilon_0 r^2},\; E = \frac{F}{Q} = k\frac{Q}{r^2} = \frac{V}{d},\; V = k\frac{Q}{r}"},
        {"name": "Capacitance & energy", "latex": r"C = \frac{Q}{V},\; W = \frac{1}{2}QV = \frac{1}{2}CV^2 = \frac{1}{2}\frac{Q^2}{C}"},
        {"name": "Capacitor discharge", "latex": r"Q = Q_0e^{-t/RC},\; V = V_0e^{-t/RC},\; \ln V = \ln V_0 - \frac{t}{RC}"},
        {"name": "Magnetic fields & induction", "latex": r"F = BIl\sin\theta,\; F = Bqv\sin\theta,\; \varepsilon = -\frac{d(N\phi)}{dt}"},
        {"name": "AC RMS values", "latex": r"V_{\text{rms}} = \frac{V_0}{\sqrt{2}},\; I_{\text{rms}} = \frac{I_0}{\sqrt{2}}"},
    ],
    8: [
        {"name": "Charged particle curvature", "latex": r"r = \frac{p}{BQ}"},
    ],
    9: [
        {"name": "Heating & latent heat", "latex": r"\Delta E = mc\Delta\theta,\; \Delta E = L\Delta m"},
        {"name": "Ideal gas & kinetic theory", "latex": r"pV = NkT,\; pV = \frac{1}{3}Nm\langle c^2\rangle,\; \frac{1}{2}m\langle c^2\rangle = \frac{3}{2}kT"},
        {"name": "Black-body radiation", "latex": r"L = \sigma AT^4 = 4\pi r^2\sigma T^4,\; \lambda_{\max}T = 2.898\times 10^{-3}\text{ m K}"},
    ],
    10: [
        {"name": "Inverse square law", "latex": r"I = \frac{L}{4\pi d^2}"},
        {"name": "Redshift & Hubble's law", "latex": r"z = \frac{\Delta\lambda}{\lambda} \approx \frac{\Delta f}{f} \approx \frac{v}{c},\; v = H_0 d"},
    ],
    11: [
        {"name": "Mass-energy equivalence", "latex": r"\Delta E = c^2\Delta m"},
        {"name": "Radioactive decay", "latex": r"A = \lambda N,\; \frac{dN}{dt} = -\lambda N,\; \lambda = \frac{\ln 2}{t_{1/2}},\; N = N_0e^{-\lambda t},\; A = A_0e^{-\lambda t}"},
    ],
    12: [
        {"name": "Gravitation & potential", "latex": r"F = \frac{Gm_1m_2}{r^2},\; g = \frac{Gm}{r^2},\; V_{\text{grav}} = -\frac{Gm}{r}"},
    ],
    13: [
        {"name": "SHM kinematics", "latex": r"F = -kx,\; a = -\omega^2 x,\; x = A\cos\omega t,\; v = -A\omega\sin\omega t,\; a = -A\omega^2\cos\omega t"},
        {"name": "SHM oscillators", "latex": r"T = \frac{1}{f} = \frac{2\pi}{\omega},\; \omega = 2\pi f,\; T = 2\pi\sqrt{\frac{m}{k}},\; T = 2\pi\sqrt{\frac{l}{g}}"},
    ],
}


NON_BOOKLET_MUST_KNOW: dict[int, list[dict[str, str]]] = {
    3: [
        {"name": "EMF & internal resistance", "latex": r"\varepsilon = V + Ir \iff V = \varepsilon - Ir"},
        {"name": "Resistors in series / parallel", "latex": r"R_T = R_1 + R_2,\quad \frac{1}{R_T} = \frac{1}{R_1} + \frac{1}{R_2}"},
        {"name": "Potential divider", "latex": r"V_{\text{out}} = V_{\text{in}}\frac{R_2}{R_1 + R_2}"},
    ],
    4: [
        {"name": "Upthrust (Archimedes)", "latex": r"U = \rho_{\text{fluid}} V g"},
        {"name": "Sphere volume & circle area", "latex": r"V = \frac{4}{3}\pi r^3,\quad A = \pi r^2 = \frac{\pi d^2}{4}"},
    ],
    5: [
        {"name": "Grating spacing from lines/m", "latex": r"d = \frac{1}{N}"},
        {"name": "Work function & photon transitions", "latex": r"\phi = hf_0,\quad \Delta E = E_2 - E_1 = hf,\quad eV_s = \frac{1}{2}mv_{\max}^2"},
    ],
    7: [
        {"name": "Magnetic flux & linkage", "latex": r"\Phi = BA,\quad N\Phi = BAN\cos\theta"},
        {"name": "Time constant & half-life", "latex": r"\tau = RC,\quad t_{1/2} = RC\ln 2"},
        {"name": "Mean AC power", "latex": r"P_{\text{mean}} = I_{\text{rms}}V_{\text{rms}} = \frac{1}{2}I_0V_0"},
    ],
    9: [
        {"name": "Kelvin conversion", "latex": r"T/\text{K} = \theta/^\circ\text{C} + 273"},
    ],
    10: [
        {"name": "Age of the Universe", "latex": r"t_{\text{universe}} \approx \frac{1}{H_0}"},
    ],
    12: [
        {"name": "Gravitational potential energy", "latex": r"E_{\text{grav}} = -\frac{GMm}{r} = mV_{\text{grav}}"},
        {"name": "Kepler's 3rd law (derive from F_g = F_c)", "latex": r"T^2 = \frac{4\pi^2 r^3}{GM},\quad v_{\text{orbit}} = \sqrt{\frac{GM}{r}}"},
    ],
    13: [
        {"name": "Maximum SHM speed & acceleration", "latex": r"v_{\max} = \omega A,\quad a_{\max} = \omega^2 A"},
        {"name": "Total SHM energy", "latex": r"E_{\text{total}} = \frac{1}{2}kA^2 = \frac{1}{2}m\omega^2 A^2"},
    ],
}
