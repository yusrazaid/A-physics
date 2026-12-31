/**
 * Interactive HiDPI HTML5 Canvas Physics Labs for Edexcel 9PH0:
 *  1. Projectile Motion (Topic 2 — Mechanics)
 *  2. SHM Oscillator & x/v/a Graphs (Topic 13 — Oscillations)
 *  3. Wave Superposition & Standing Waves (Topic 5 / CP 07)
 *  4. Paper 3 Error Bars, Best-Fit/Worst-Fit Lines & Uncertainty Calculator
 */

const G_EDEXCEL = 9.81;

export class PhysicsLabController {
  constructor(canvas, controlsEl, readoutEl) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.controlsEl = controlsEl;
    this.readoutEl = readoutEl;
    this.activeSim = "projectile";
    this.rafId = null;
    this.t = 0;

    this.state = {
      projectile: { speed: 24, angle: 42, height: 0, drag: false },
      shm_oscillator: { mass: 0.5, k: 20, amplitude: 0.12, damping: 0.0 },
      standing_waves: { harmonic: 2, tension: 18, length: 1.2, mu: 0.0025 },
      lab_graph: {
        points: [
          { x: 0.2, y: 0.042, y_err: 0.005 },
          { x: 0.4, y: 0.083, y_err: 0.006 },
          { x: 0.6, y: 0.121, y_err: 0.007 },
          { x: 0.8, y: 0.165, y_err: 0.008 },
          { x: 1.0, y: 0.203, y_err: 0.009 },
        ],
        analysis: null,
      },
    };
    this._setupHiDPI();
  }

  _setupHiDPI() {
    const dpr = window.devicePixelRatio || 1;
    const cssW = 840;
    const cssH = 440;
    this.canvas.width = Math.round(cssW * dpr);
    this.canvas.height = Math.round(cssH * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.w = cssW;
    this.h = cssH;
  }

  select(simName) {
    this.activeSim = simName;
    this.t = 0;
    if (this.rafId) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
    this._renderControls();
    if (simName === "lab_graph") {
      this._runGraphAnalysis();
    } else {
      this._startLoop();
    }
  }

  _startLoop() {
    let last = performance.now();
    const tick = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      this.t += dt;
      if (this.activeSim === "projectile") this._drawProjectile();
      else if (this.activeSim === "shm_oscillator") this._drawSHM();
      else if (this.activeSim === "standing_waves") this._drawStandingWaves();
      this.rafId = requestAnimationFrame(tick);
    };
    this.rafId = requestAnimationFrame(tick);
  }

  _renderControls() {
    const el = this.controlsEl;
    el.innerHTML = "";

    if (this.activeSim === "projectile") {
      const p = this.state.projectile;
      el.innerHTML = `
        <h3 style="margin:0;font-size:0.95rem;">Topic 2: Projectile Motion ($g = 9.81\\text{ m s}^{-2}$)</h3>
        <div class="slider-row">
          <label>Launch speed $u$ <span id="val-u">${p.speed} m s^-1</span></label>
          <input type="range" id="ctrl-u" min="8" max="45" step="1" value="${p.speed}" />
        </div>
        <div class="slider-row">
          <label>Launch angle $\\theta$ <span id="val-ang">${p.angle}&deg;</span></label>
          <input type="range" id="ctrl-ang" min="10" max="80" step="1" value="${p.angle}" />
        </div>
        <div class="slider-row">
          <label>Initial height $h_0$ <span id="val-h0">${p.height} m</span></label>
          <input type="range" id="ctrl-h0" min="0" max="20" step="1" value="${p.height}" />
        </div>
        <label class="checkbox-inline">
          <input type="checkbox" id="ctrl-drag" ${p.drag ? "checked" : ""} />
          <span>Compare with quadratic air resistance</span>
        </label>
        <p class="hint-text">Horizontal component $u_x = u\\cos\\theta$ is constant (no drag); vertical motion obeys $s_y = u_y t - \\frac{1}{2}gt^2$.</p>
      `;
      el.querySelector("#ctrl-u").addEventListener("input", (e) => {
        p.speed = Number(e.target.value);
        el.querySelector("#val-u").textContent = `${p.speed} m s^-1`;
        this.t = 0;
      });
      el.querySelector("#ctrl-ang").addEventListener("input", (e) => {
        p.angle = Number(e.target.value);
        el.querySelector("#val-ang").textContent = `${p.angle}°`;
        this.t = 0;
      });
      el.querySelector("#ctrl-h0").addEventListener("input", (e) => {
        p.height = Number(e.target.value);
        el.querySelector("#val-h0").textContent = `${p.height} m`;
        this.t = 0;
      });
      el.querySelector("#ctrl-drag").addEventListener("change", (e) => {
        p.drag = e.target.checked;
      });
    } else if (this.activeSim === "shm_oscillator") {
      const s = this.state.shm_oscillator;
      el.innerHTML = `
        <h3 style="margin:0;font-size:0.95rem;">Topic 13: SHM Mass&ndash;Spring System</h3>
        <div class="slider-row">
          <label>Mass $m$ <span id="val-m">${s.mass.toFixed(2)} kg</span></label>
          <input type="range" id="ctrl-m" min="0.1" max="2.0" step="0.05" value="${s.mass}" />
        </div>
        <div class="slider-row">
          <label>Spring constant $k$ <span id="val-k">${s.k} N m^-1</span></label>
          <input type="range" id="ctrl-k" min="5" max="60" step="1" value="${s.k}" />
        </div>
        <div class="slider-row">
          <label>Amplitude $A$ <span id="val-a">${(s.amplitude * 100).toFixed(0)} cm</span></label>
          <input type="range" id="ctrl-a" min="0.04" max="0.20" step="0.01" value="${s.amplitude}" />
        </div>
        <div class="slider-row">
          <label>Damping factor <span id="val-d">${s.damping.toFixed(2)}</span></label>
          <input type="range" id="ctrl-d" min="0" max="0.6" step="0.05" value="${s.damping}" />
        </div>
        <p class="hint-text">Blue: displacement $x(t)$, Green: velocity $v(t)$ ($\\frac{\\pi}{2}$ ahead), Coral: acceleration $a = -\\omega^2 x$ (antiphase).</p>
      `;
      el.querySelector("#ctrl-m").addEventListener("input", (e) => {
        s.mass = Number(e.target.value);
        el.querySelector("#val-m").textContent = `${s.mass.toFixed(2)} kg`;
      });
      el.querySelector("#ctrl-k").addEventListener("input", (e) => {
        s.k = Number(e.target.value);
        el.querySelector("#val-k").textContent = `${s.k} N m^-1`;
      });
      el.querySelector("#ctrl-a").addEventListener("input", (e) => {
        s.amplitude = Number(e.target.value);
        el.querySelector("#val-a").textContent = `${(s.amplitude * 100).toFixed(0)} cm`;
      });
      el.querySelector("#ctrl-d").addEventListener("input", (e) => {
        s.damping = Number(e.target.value);
        el.querySelector("#val-d").textContent = s.damping.toFixed(2);
        this.t = 0;
      });
    } else if (this.activeSim === "standing_waves") {
      const w = this.state.standing_waves;
      el.innerHTML = `
        <h3 style="margin:0;font-size:0.95rem;">Topic 5 / CP 07: Stationary Waves on a String</h3>
        <div class="slider-row">
          <label>Harmonic $n$ (loops) <span id="val-n">${w.harmonic}</span></label>
          <input type="range" id="ctrl-n" min="1" max="5" step="1" value="${w.harmonic}" />
        </div>
        <div class="slider-row">
          <label>Tension $T$ <span id="val-T">${w.tension} N</span></label>
          <input type="range" id="ctrl-T" min="4" max="50" step="1" value="${w.tension}" />
        </div>
        <div class="slider-row">
          <label>Length $L$ <span id="val-L">${w.length.toFixed(2)} m</span></label>
          <input type="range" id="ctrl-L" min="0.6" max="2.4" step="0.1" value="${w.length}" />
        </div>
        <p class="hint-text">Dashed lines show counter-propagating travelling waves superposing into a stationary wave ($v = \\sqrt{T/\\mu}$, $f_n = \\frac{nv}{2L}$).</p>
      `;
      el.querySelector("#ctrl-n").addEventListener("input", (e) => {
        w.harmonic = Number(e.target.value);
        el.querySelector("#val-n").textContent = String(w.harmonic);
      });
      el.querySelector("#ctrl-T").addEventListener("input", (e) => {
        w.tension = Number(e.target.value);
        el.querySelector("#val-T").textContent = `${w.tension} N`;
      });
      el.querySelector("#ctrl-L").addEventListener("input", (e) => {
        w.length = Number(e.target.value);
        el.querySelector("#val-L").textContent = `${w.length.toFixed(2)} m`;
      });
    } else if (this.activeSim === "lab_graph") {
      const ptsText = this.state.lab_graph.points
        .map((p) => `${p.x}, ${p.y}, ${p.y_err}`)
        .join("\n");
      el.innerHTML = `
        <h3 style="margin:0;font-size:0.95rem;">Paper 3: Error Bars &amp; Worst-Fit Gradient Lab</h3>
        <label class="field-label">Data Points (<code>x, y, y_err</code> per line)</label>
        <textarea id="graph-pts-input" class="input-control" rows="6" style="font-family:JetBrains Mono,monospace;font-size:0.8rem;">${ptsText}</textarea>
        <button id="graph-recalc-btn" class="btn btn-primary btn-sm" type="button">Plot &amp; Compute Worst-Fit Uncertainty</button>
        <hr style="border:none;border-top:1px solid var(--border);margin:4px 0;" />
        <h4 style="margin:0;font-size:0.86rem;">Quick Appendix 10 Uncertainty Check (CP 02 $\\rho = \\frac{R\\pi d^2}{4l}$)</h4>
        <button id="unc-demo-btn" class="btn btn-soft btn-sm" type="button">Run CP 02 Uncertainty Propagation</button>
        <div id="unc-demo-out" class="hint-text" style="font-family:JetBrains Mono,monospace;white-space:pre-line;"></div>
      `;
      el.querySelector("#graph-recalc-btn").addEventListener("click", () => {
        const lines = el.querySelector("#graph-pts-input").value.trim().split("\n");
        const parsed = [];
        for (const line of lines) {
          const parts = line.split(",").map((s) => Number(s.trim()));
          if (parts.length >= 2 && !Number.isNaN(parts[0]) && !Number.isNaN(parts[1])) {
            parsed.push({ x: parts[0], y: parts[1], y_err: Number.isNaN(parts[2]) ? 0.005 : parts[2] });
          }
        }
        if (parsed.length >= 2) {
          this.state.lab_graph.points = parsed;
          this._runGraphAnalysis();
        }
      });
      el.querySelector("#unc-demo-btn").addEventListener("click", async () => {
        const resp = await fetch("/api/practicals/uncertainty", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            operation: "monomial",
            constant_multiplier: Math.PI / 4,
            measurements: [
              { name: "R", value: 4.82, resolution: 0.01, unit: "Ohm", power: 1 },
              { name: "d", readings: [0.00036, 0.00038, 0.00037], resolution: 0.00001, unit: "m", power: 2 },
              { name: "l", value: 0.85, resolution: 0.001, two_end_reading: true, unit: "m", power: -1 },
            ],
            accepted_value: 4.9e-7,
          }),
        });
        const data = await resp.json();
        el.querySelector("#unc-demo-out").textContent =
          `rho = ${data.value.toExponential(3)} +/- ${data.abs_uncertainty.toExponential(1)} Ohm m\n` +
          `%U = ${data.pct_uncertainty_rounded}% | Dominant: ${data.dominant_source}\n` +
          `${data.validity_statement || ""}`;
      });
    }

    if (window.renderMathInElement) {
      window.renderMathInElement(el, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false },
        ],
        throwOnError: false,
      });
    }
  }

  _drawGrid(pad = 50) {
    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.w, this.h);
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, this.w, this.h);
    ctx.strokeStyle = "rgba(148,163,184,0.14)";
    ctx.lineWidth = 1;
    for (let x = pad; x < this.w - 20; x += 40) {
      ctx.beginPath();
      ctx.moveTo(x, 20);
      ctx.lineTo(x, this.h - pad);
      ctx.stroke();
    }
    for (let y = 20; y < this.h - pad; y += 40) {
      ctx.beginPath();
      ctx.moveTo(pad, y);
      ctx.lineTo(this.w - 20, y);
      ctx.stroke();
    }
    // Axes
    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(pad, 20);
    ctx.lineTo(pad, this.h - pad);
    ctx.lineTo(this.w - 20, this.h - pad);
    ctx.stroke();
  }

  _drawProjectile() {
    const { speed: u, angle, height: h0, drag } = this.state.projectile;
    const rad = (angle * Math.PI) / 180;
    const ux = u * Math.cos(rad);
    const uy = u * Math.sin(rad);
    const tFlight = (uy + Math.sqrt(uy * uy + 2 * G_EDEXCEL * h0)) / G_EDEXCEL;
    const range = ux * tFlight;
    const maxH = h0 + (uy * uy) / (2 * G_EDEXCEL);

    const pad = 50;
    this._drawGrid(pad);
    const ctx = this.ctx;

    const maxX = Math.max(40, range * 1.12);
    const maxY = Math.max(20, maxH * 1.22);
    const sx = (this.w - pad - 30) / maxX;
    const sy = (this.h - pad - 30) / maxY;
    const toX = (x) => pad + x * sx;
    const toY = (y) => this.h - pad - y * sy;

    // Ideal parabolic trajectory
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    for (let i = 0; i <= 100; i++) {
      const ti = (tFlight * i) / 100;
      const x = ux * ti;
      const y = h0 + uy * ti - 0.5 * G_EDEXCEL * ti * ti;
      if (i === 0) ctx.moveTo(toX(x), toY(y));
      else ctx.lineTo(toX(x), toY(y));
    }
    ctx.stroke();

    // Optional air drag curve (Euler integration)
    if (drag) {
      ctx.strokeStyle = "#f97316";
      ctx.setLineDash([6, 4]);
      ctx.lineWidth = 2;
      ctx.beginPath();
      let dx = 0, dy = h0, vx = ux, vy = uy;
      const kDrag = 0.014;
      ctx.moveTo(toX(dx), toY(dy));
      for (let step = 0; step < 600 && dy >= 0; step++) {
        const dt = 0.015;
        const vMag = Math.hypot(vx, vy);
        vx += -kDrag * vMag * vx * dt;
        vy += (-G_EDEXCEL - kDrag * vMag * vy) * dt;
        dx += vx * dt;
        dy += vy * dt;
        if (dy >= 0) ctx.lineTo(toX(dx), toY(dy));
      }
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Animated projectile dot + velocity vectors
    const tCurr = (this.t % (tFlight + 0.8));
    const tc = Math.min(tCurr, tFlight);
    const px = ux * tc;
    const py = Math.max(0, h0 + uy * tc - 0.5 * G_EDEXCEL * tc * tc);
    const vyNow = uy - G_EDEXCEL * tc;

    // vx vector (green)
    ctx.strokeStyle = "#34d399";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(toX(px), toY(py));
    ctx.lineTo(toX(px) + ux * 2.2, toY(py));
    ctx.stroke();

    // vy vector (amber)
    ctx.strokeStyle = "#fbbf24";
    ctx.beginPath();
    ctx.moveTo(toX(px), toY(py));
    ctx.lineTo(toX(px), toY(py) - vyNow * 2.2);
    ctx.stroke();

    // Ball
    ctx.fillStyle = "#f8fafc";
    ctx.beginPath();
    ctx.arc(toX(px), toY(py), 6, 0, Math.PI * 2);
    ctx.fill();

    // Axis labels
    ctx.fillStyle = "#94a3b8";
    ctx.font = "12px JetBrains Mono, monospace";
    ctx.fillText("s_x / m", this.w - 85, this.h - 18);
    ctx.fillText("s_y / m", 10, 26);

    this.readoutEl.innerHTML = `
      <span>t_flight = ${tFlight.toFixed(2)} s</span>
      <span>Range = ${range.toFixed(2)} m</span>
      <span>Max height = ${maxH.toFixed(2)} m</span>
      <span>u_x = ${ux.toFixed(2)} m s^-1</span>
      <span>u_y = ${uy.toFixed(2)} m s^-1</span>
    `;
  }

  _drawSHM() {
    const { mass, k, amplitude, damping } = this.state.shm_oscillator;
    const omega = Math.sqrt(k / mass);
    const T = (2 * Math.PI) / omega;
    const decay = Math.exp(-damping * this.t);
    const xNow = amplitude * decay * Math.cos(omega * this.t);
    const vNow = -amplitude * omega * decay * Math.sin(omega * this.t);
    const aNow = -omega * omega * xNow;

    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.w, this.h);
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, this.w, this.h);

    // Left: Vertical Mass-Spring Oscillator
    const cx = 130;
    const eqY = 220;
    const scalePx = 560;
    const massY = eqY - xNow * scalePx;

    // Ceiling
    ctx.strokeStyle = "#94a3b8";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(75, 45);
    ctx.lineTo(185, 45);
    ctx.stroke();

    // Spring zig-zag
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx, 45);
    const coils = 12;
    const span = Math.max(30, massY - 22 - 45);
    for (let i = 1; i <= coils; i++) {
      const y = 45 + (span * i) / coils;
      const xOff = i === coils ? 0 : (i % 2 === 0 ? -16 : 16);
      ctx.lineTo(cx + xOff, y);
    }
    ctx.stroke();

    // Equilibrium dashed line
    ctx.strokeStyle = "rgba(148,163,184,0.35)";
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(45, eqY);
    ctx.lineTo(this.w - 25, eqY);
    ctx.stroke();
    ctx.setLineDash([]);

    // Mass block
    ctx.fillStyle = "#2563eb";
    ctx.fillRect(cx - 24, massY - 20, 48, 40);
    ctx.strokeStyle = "#93c5fd";
    ctx.strokeRect(cx - 24, massY - 20, 48, 40);
    ctx.fillStyle = "#fff";
    ctx.font = "12px JetBrains Mono, monospace";
    ctx.fillText(`${mass.toFixed(1)}kg`, cx - 18, massY + 4);

    // Right: x(t), v(t), a(t) live waveforms
    const gx0 = 260;
    const gw = this.w - gx0 - 30;
    const plotCurve = (color, fn) => {
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = 0; i <= 180; i++) {
        const dt = (i / 180) * 3.0;
        const ts = this.t - dt;
        const px = gx0 + (1 - i / 180) * gw;
        const val = ts >= 0 ? fn(ts) : 0;
        const py = eqY - val * 125;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
    };
    plotCurve("#38bdf8", (ts) => Math.exp(-damping * ts) * Math.cos(omega * ts));
    plotCurve("#34d399", (ts) => -Math.exp(-damping * ts) * Math.sin(omega * ts));
    plotCurve("#fb7185", (ts) => -Math.exp(-damping * ts) * Math.cos(omega * ts));

    ctx.fillStyle = "#38bdf8";
    ctx.fillText("x(t) displacement", gx0, 32);
    ctx.fillStyle = "#34d399";
    ctx.fillText("v(t) velocity", gx0 + 165, 32);
    ctx.fillStyle = "#fb7185";
    ctx.fillText("a(t) = -w^2 x", gx0 + 300, 32);

    this.readoutEl.innerHTML = `
      <span>T = ${T.toFixed(3)} s</span>
      <span>w = ${omega.toFixed(2)} rad s^-1</span>
      <span>v_max = ${(omega * amplitude).toFixed(2)} m s^-1</span>
      <span>a_max = ${(omega * omega * amplitude).toFixed(2)} m s^-2</span>
      <span>x = ${(xNow * 100).toFixed(1)} cm</span>
    `;
  }

  _drawStandingWaves() {
    const { harmonic: n, tension: T, length: L, mu } = this.state.standing_waves;
    const v = Math.sqrt(T / mu);
    const lambda = (2 * L) / n;
    const f = v / lambda;

    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.w, this.h);
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, this.w, this.h);

    const x0 = 60;
    const x1 = this.w - 60;
    const span = x1 - x0;
    const midY = this.h / 2;
    const amp = 85;
    const omegaVis = 2 * Math.PI * (0.6 + 0.25 * n);

    // Equilibrium string line
    ctx.strokeStyle = "rgba(148,163,184,0.3)";
    ctx.beginPath();
    ctx.moveTo(x0, midY);
    ctx.lineTo(x1, midY);
    ctx.stroke();

    // Forward & reflected travelling waves (dashed)
    const drawWave = (color, dash, yFn) => {
      ctx.strokeStyle = color;
      ctx.lineWidth = dash.length ? 1.5 : 3;
      ctx.setLineDash(dash);
      ctx.beginPath();
      for (let i = 0; i <= 220; i++) {
        const frac = i / 220;
        const px = x0 + frac * span;
        const py = midY - yFn(frac);
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
      ctx.setLineDash([]);
    };

    const kL = n * Math.PI;
    drawWave("rgba(56,189,248,0.45)", [5, 5], (fX) => 0.5 * amp * Math.sin(kL * fX - omegaVis * this.t));
    drawWave("rgba(251,191,36,0.45)", [5, 5], (fX) => 0.5 * amp * Math.sin(kL * fX + omegaVis * this.t));
    // Resultant standing wave
    drawWave("#34d399", [], (fX) => amp * Math.sin(kL * fX) * Math.cos(omegaVis * this.t));

    // Mark Nodes (N) and Antinodes (A)
    ctx.font = "bold 12px JetBrains Mono, monospace";
    for (let j = 0; j <= n; j++) {
      const nx = x0 + (j / n) * span;
      ctx.fillStyle = "#f43f5e";
      ctx.beginPath();
      ctx.arc(nx, midY, 5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillText("N", nx - 4, midY + 24);
      if (j < n) {
        const ax = x0 + ((j + 0.5) / n) * span;
        ctx.fillStyle = "#34d399";
        ctx.fillText("A", ax - 4, midY - amp - 12);
      }
    }

    this.readoutEl.innerHTML = `
      <span>v = sqrt(T/mu) = ${v.toFixed(1)} m s^-1</span>
      <span>lambda_${n} = ${lambda.toFixed(3)} m</span>
      <span>f_${n} = ${f.toFixed(1)} Hz</span>
      <span>Nodes = ${n + 1} | Antinodes = ${n}</span>
    `;
  }

  async _runGraphAnalysis() {
    const pts = this.state.lab_graph.points;
    try {
      const resp = await fetch("/api/practicals/graph-analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ points: pts }),
      });
      if (resp.ok) {
        this.state.lab_graph.analysis = await resp.json();
      }
    } catch {
      this.state.lab_graph.analysis = null;
    }
    this._drawLabGraph();
  }

  _drawLabGraph() {
    const pts = this.state.lab_graph.points;
    const analysis = this.state.lab_graph.analysis;
    const pad = 56;
    this._drawGrid(pad);
    const ctx = this.ctx;

    const maxX = Math.max(...pts.map((p) => p.x)) * 1.15;
    const maxY = Math.max(...pts.map((p) => p.y + p.y_err)) * 1.18;
    const sx = (this.w - pad - 30) / (maxX || 1);
    const sy = (this.h - pad - 30) / (maxY || 1);
    const toX = (x) => pad + x * sx;
    const toY = (y) => this.h - pad - y * sy;

    if (analysis) {
      const drawLine = (m, c, color, dash = []) => {
        ctx.strokeStyle = color;
        ctx.lineWidth = dash.length ? 1.8 : 2.5;
        ctx.setLineDash(dash);
        ctx.beginPath();
        ctx.moveTo(toX(0), toY(c));
        ctx.lineTo(toX(maxX), toY(m * maxX + c));
        ctx.stroke();
        ctx.setLineDash([]);
      };
      drawLine(analysis.steepest_gradient, analysis.steepest_intercept, "#f97316", [6, 4]);
      drawLine(analysis.shallowest_gradient, analysis.shallowest_intercept, "#a78bfa", [6, 4]);
      drawLine(analysis.best_gradient, analysis.best_intercept, "#38bdf8");
    }

    // Error bars + points
    for (const p of pts) {
      const px = toX(p.x);
      const py = toY(p.y);
      const pyTop = toY(p.y + p.y_err);
      const pyBot = toY(p.y - p.y_err);
      ctx.strokeStyle = "#fbbf24";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(px, pyTop);
      ctx.lineTo(px, pyBot);
      ctx.moveTo(px - 6, pyTop);
      ctx.lineTo(px + 6, pyTop);
      ctx.moveTo(px - 6, pyBot);
      ctx.lineTo(px + 6, pyBot);
      ctx.stroke();

      ctx.fillStyle = "#f8fafc";
      ctx.beginPath();
      ctx.arc(px, py, 4.5, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.fillStyle = "#38bdf8";
    ctx.font = "12px JetBrains Mono, monospace";
    ctx.fillText("Best-fit line", pad + 14, 34);
    ctx.fillStyle = "#f97316";
    ctx.fillText("Steepest worst-fit", pad + 130, 34);
    ctx.fillStyle = "#a78bfa";
    ctx.fillText("Shallowest worst-fit", pad + 290, 34);

    if (analysis) {
      this.readoutEl.innerHTML = `
        <span>m_best = ${analysis.best_gradient.toFixed(4)}</span>
        <span>m_steep = ${analysis.steepest_gradient.toFixed(4)}</span>
        <span>m_shallow = ${analysis.shallowest_gradient.toFixed(4)}</span>
        <span>Delta m = +/- ${analysis.gradient_abs_uncertainty.toFixed(4)} (%U = ${analysis.gradient_pct_uncertainty.toFixed(1)}%)</span>
      `;
    }
  }
}
