/* global React, TopoBg, Placeholder, Reveal, SectionHead, Coord */
/* ============================================================
   Thesis — two-worldviews parallel typography
   Signature comparison module
   ============================================================ */

const { useState: useStateT, useEffect: useEffectT, useRef: useRefT } = React;

/* ===========================================================
   THESIS: The two geometries, parallel columns
   =========================================================== */
function Thesis() {
  return (
    <section id="thesis" style={{ padding: "120px 0 100px", position: "relative" }}>
      <div className="wrap">
        <SectionHead num="02" kicker="Chapter · The thesis" title="Two ways of being in the land" anchor="thesis-head" />

        <Reveal>
          <p className="lede" style={{ maxWidth: 820, marginBottom: 80 }}>
            Two ways of being in the land sat side-by-side on the Alberta plains for more than two centuries, and they left two different kinds of marks. The ground remembers both.
          </p>
        </Reveal>

        {/* Parallel columns: enclosure vs adaptation */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr auto 1fr", gap: 0, alignItems: "stretch", marginTop: 24 }}>
          {/* LEFT — Enclosure */}
          <Reveal>
            <div style={{ padding: "32px 36px 32px 0" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 28 }}>
                {/* hard square accent */}
                <svg width="44" height="44" viewBox="0 0 44 44">
                  <rect x="6" y="6" width="32" height="32" stroke="var(--ink)" strokeWidth="1.5" fill="none" />
                  <rect x="12" y="12" width="20" height="20" stroke="var(--ink)" strokeWidth="1" fill="none" />
                  <line x1="22" y1="2" x2="22" y2="10" stroke="var(--ink)" strokeWidth="1" />
                  <line x1="22" y1="34" x2="22" y2="42" stroke="var(--ink)" strokeWidth="1" />
                  <line x1="2" y1="22" x2="10" y2="22" stroke="var(--ink)" strokeWidth="1" />
                  <line x1="34" y1="22" x2="42" y2="22" stroke="var(--ink)" strokeWidth="1" />
                </svg>
                <div>
                  <div className="mono-up" style={{ color: "var(--ink)", fontSize: 10 }}>The colonial geometry</div>
                  <div style={{ fontFamily: "var(--sans)", fontSize: 36, fontWeight: 600, letterSpacing: "-0.01em", lineHeight: 1 }}>
                    ENCLOSURE
                  </div>
                </div>
              </div>
              <p className="body-prose" style={{ textAlign: "justify", hyphens: "auto" }}>
                The Hudson's Bay Company arrived with a worldview built on enclosure. Forts were squares. Palisades met at right angles. Bastions pointed to the cardinal directions. A clerk in London could read a fur post's footprint the same way he read a ledger.
              </p>
              <p className="body-prose" style={{ textAlign: "justify", hyphens: "auto" }}>
                That geometry was the company's culture made physical — and once you cut a square corner into the prairie, the ground remembers. Centuries after the timber rotted and the cellars caved in, the rectangle is still there, a faint scar a few centimetres deep.
              </p>
              <div className="mono" style={{ marginTop: 28, color: "var(--ink-mute)", fontSize: 11, letterSpacing: "0.06em" }}>
                <span style={{ color: "var(--ochre)" }}>▮ </span>1670 — present · 4 overlapping forts at Rocky Mountain House alone
              </div>
            </div>
          </Reveal>

          {/* Center divider — a literal vertical rule with the date "1800" */}
          <div style={{ position: "relative", width: 1, background: "var(--ink)", margin: "0 0px" }}>
            <div style={{
              position: "absolute", top: "50%", left: "50%", transform: "translate(-50%, -50%) rotate(-90deg)",
              fontFamily: "var(--mono)", fontSize: 10, letterSpacing: "0.3em", background: "var(--bg)", padding: "0 12px",
              color: "var(--ink-mute)",
              whiteSpace: "nowrap",
            }}>
              CIRCA 1800 · CONTACT
            </div>
          </div>

          {/* RIGHT — Adaptation */}
          <Reveal delay={120}>
            <div style={{ padding: "32px 0 32px 36px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 28 }}>
                {/* radial circle accent */}
                <svg width="44" height="44" viewBox="0 0 44 44">
                  <circle cx="22" cy="22" r="16" stroke="var(--ochre-deep)" strokeWidth="1.5" fill="none" />
                  <circle cx="22" cy="22" r="3" fill="var(--ochre-deep)" />
                  {Array.from({ length: 12 }).map((_, i) => {
                    const a = (i / 12) * Math.PI * 2;
                    return (
                      <line key={i}
                        x1={22 + Math.cos(a) * 6} y1={22 + Math.sin(a) * 6}
                        x2={22 + Math.cos(a) * 16} y2={22 + Math.sin(a) * 16}
                        stroke="var(--ochre-deep)" strokeWidth="1" />
                    );
                  })}
                </svg>
                <div>
                  <div className="mono-up" style={{ color: "var(--ochre-deep)", fontSize: 10 }}>The Indigenous geometry</div>
                  <div style={{ fontFamily: "var(--serif)", fontStyle: "italic", fontSize: 40, fontWeight: 400, letterSpacing: "-0.015em", lineHeight: 1, color: "var(--ochre-deep)" }}>
                    Adaptation
                  </div>
                </div>
              </div>
              <p className="body-prose" style={{ lineHeight: 1.65 }}>
                Niitsitapi, Nehiyawak, Tsuut'ina, and Stoney peoples were building too — but to a different rule. Tipi rings followed wind and drainage, not a grid. Bison drive lanes curved across kilometres of coulee to deliver a herd to the one cliff edge that would do the work. Medicine wheels radiated.
              </p>
              <p className="body-prose" style={{ lineHeight: 1.65 }}>
                The geometry was circular, adaptive, conversational with the landform — and it also remembers, in the form of low cobble rings, cairn lines, and worn paths a contour map misses but a LiDAR hillshade catches.
              </p>
              <div className="mono" style={{ marginTop: 28, color: "var(--ink-mute)", fontSize: 11, letterSpacing: "0.06em" }}>
                <span style={{ color: "var(--ochre)" }}>◯ </span>~3000 BCE — present · 8,000+ recorded stone-circle sites in Alberta
              </div>
            </div>
          </Reveal>
        </div>

        {/* unifying line */}
        <Reveal>
          <div style={{ marginTop: 100, paddingTop: 32, borderTop: "1px solid var(--rule)", display: "grid", gridTemplateColumns: "200px 1fr", gap: 40 }}>
            <div className="mono-up" style={{ color: "var(--ink)", paddingTop: 4 }}>The premise</div>
            <p className="display" style={{ margin: 0, fontSize: "clamp(24px, 2.6vw, 34px)", lineHeight: 1.25, maxWidth: 820 }}>
              Pull free, sub-metre Canadian LiDAR. Look at a known site. Ask whether the cultural signature is really legible in the dirt. Then render it as a film, so anyone — not just an archaeologist — can see what the ground is saying.
            </p>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

/* ===========================================================
   SIGNATURE — visual comparison of the two geometries
   side-by-side hillshade tiles with toggle overlay
   =========================================================== */
function Signature() {
  const [overlay, setOverlay] = useStateT(true);
  const [hover, setHover] = useStateT(null);

  // Synthetic hillshade renders drawn in SVG
  return (
    <section id="signature" style={{ padding: "120px 0 100px", background: "var(--bg-warm)", position: "relative", borderTop: "1px solid var(--rule)", borderBottom: "1px solid var(--rule)" }}>
      <TopoBg tone="slate" opacity={0.05} density={20} seed={9} />
      <div className="wrap" style={{ position: "relative", zIndex: 1 }}>
        <SectionHead num="04" kicker="Chapter · The signature" title="What the surface remembers" anchor="signature-head" />

        <div style={{ display: "grid", gridTemplateColumns: "1fr auto", gap: 40, alignItems: "end", marginBottom: 36 }}>
          <p className="lede" style={{ maxWidth: 700, margin: 0 }}>
            Two synthetic hillshades, lit from the northwest at 35° elevation. Same exaggeration. Same scale bar. Toggle the overlay to see the geometric extraction the pipeline is being tuned to produce.
          </p>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <button className={`chip ${overlay ? "is-active" : ""}`} onClick={() => setOverlay(!overlay)}>
              {overlay ? "● Overlay on" : "○ Overlay off"}
            </button>
            <span className="mono" style={{ color: "var(--ink-mute)", fontSize: 11 }}>Z exag. 2×</span>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 32 }}>
          <HillshadeTile kind="rect" overlay={overlay} onHover={setHover} />
          <HillshadeTile kind="radial" overlay={overlay} onHover={setHover} />
        </div>

        {/* legend / measurement bar */}
        <div style={{ marginTop: 28, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 32 }}>
          <Legend kind="rect" />
          <Legend kind="radial" />
        </div>

        <div style={{ marginTop: 56, paddingTop: 24, borderTop: "1px solid var(--rule)", display: "grid", gridTemplateColumns: "200px 1fr 1fr", gap: 32 }}>
          <div className="mono-up" style={{ color: "var(--ink)" }}>Caption</div>
          <p className="body-sans" style={{ margin: 0, color: "var(--ink-soft)" }}>
            Left: synthetic hillshade of a 110 × 110 m HBC fur-post footprint. Right angles dominate every spatial-frequency bin from 5–50 m. The cellar depressions read as four squared pits.
          </p>
          <p className="body-sans" style={{ margin: 0, color: "var(--ink-soft)" }}>
            Right: synthetic hillshade of a 27 m radial cobble feature with 28 spokes and a 9 m central cairn. The signature is rotation-symmetric. No cardinal alignment is required for the form to read.
          </p>
        </div>
      </div>
    </section>
  );
}

function HillshadeTile({ kind, overlay }) {
  // Build a deterministic field of hillshade-ish shading via SVG
  const W = 600, H = 600;
  return (
    <figure style={{ margin: 0 }}>
      <div style={{ position: "relative", aspectRatio: "1/1", background: "#2a221a", overflow: "hidden", border: "1px solid var(--ink)" }}>
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="xMidYMid slice" style={{ width: "100%", height: "100%", display: "block" }}>
          <defs>
            <linearGradient id={`shade-${kind}`} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#4a3a2a" />
              <stop offset="0.5" stopColor="#8a6d3d" />
              <stop offset="1" stopColor="#cba26a" />
            </linearGradient>
            <radialGradient id={`vignette-${kind}`} cx="0.5" cy="0.5" r="0.7">
              <stop offset="0.6" stopColor="rgba(0,0,0,0)" />
              <stop offset="1" stopColor="rgba(0,0,0,0.55)" />
            </radialGradient>
          </defs>
          {/* base shaded relief */}
          <rect width={W} height={H} fill={`url(#shade-${kind})`} />
          {/* random noise / ridges as contour band */}
          <ContourField seed={kind === "rect" ? 7 : 23} />
          {/* feature */}
          {kind === "rect" ? <RectFeature /> : <RadialFeature />}
          {/* vignette */}
          <rect width={W} height={H} fill={`url(#vignette-${kind})`} />
          {/* overlay extraction */}
          {overlay && (kind === "rect" ? <RectOverlay /> : <RadialOverlay />)}
          {/* north arrow */}
          <g transform={`translate(${W - 60}, 50)`}>
            <line x1="0" y1="0" x2="0" y2="-24" stroke="#faf6ec" strokeWidth="1.2" />
            <polygon points="0,-28 -5,-18 5,-18" fill="#faf6ec" />
            <text x="0" y="14" fill="#faf6ec" fontFamily="IBM Plex Mono" fontSize="10" textAnchor="middle">N</text>
          </g>
          {/* scale bar */}
          <g transform={`translate(40, ${H - 40})`}>
            <rect x="0" y="0" width="80" height="3" fill="#faf6ec" />
            <rect x="80" y="0" width="80" height="3" fill="#1c1814" stroke="#faf6ec" strokeWidth="0.5" />
            <text x="0" y="18" fill="#faf6ec" fontFamily="IBM Plex Mono" fontSize="10">0</text>
            <text x="160" y="18" fill="#faf6ec" fontFamily="IBM Plex Mono" fontSize="10" textAnchor="end">50 m</text>
          </g>
        </svg>
        {/* label */}
        <div style={{ position: "absolute", left: 14, top: 14, color: "#faf6ec" }}>
          <div className="mono-up" style={{ fontSize: 10, color: "rgba(250,246,236,0.6)", letterSpacing: "0.18em" }}>
            {kind === "rect" ? "Hillshade · synthetic" : "Hillshade · synthetic"}
          </div>
          <div style={{ fontFamily: "var(--serif)", fontSize: 22, fontWeight: 400, marginTop: 2 }}>
            {kind === "rect" ? "Fur-post footprint" : "Medicine wheel"}
          </div>
          <div className="mono" style={{ marginTop: 2, color: "rgba(250,246,236,0.55)", fontSize: 10 }}>
            {kind === "rect" ? "52.3793° N · 114.9183° W" : "50.5852° N · 112.4106° W"}
          </div>
        </div>
      </div>
    </figure>
  );
}

function ContourField({ seed = 1 }) {
  // generate squiggly contour lines deterministically
  const paths = useMemo(() => {
    let s = seed * 1000;
    const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
    const out = [];
    for (let i = 0; i < 28; i++) {
      const y0 = i * 22 + (rnd() - 0.5) * 10;
      let d = `M -10 ${y0}`;
      for (let x = 0; x <= 620; x += 14) {
        const yy = y0 + Math.sin(x * 0.02 + i * 0.7 + seed) * (4 + rnd() * 6) + (rnd() - 0.5) * 2;
        d += ` L ${x} ${yy.toFixed(1)}`;
      }
      out.push(d);
    }
    return out;
  }, [seed]);
  return (
    <g opacity="0.5">
      {paths.map((d, i) => (
        <path key={i} d={d} stroke="#3a2a1a" strokeWidth="0.6" fill="none" />
      ))}
    </g>
  );
}

function RectFeature() {
  // a rectangular palisade with bastions and four cellar pits
  return (
    <g transform="translate(300 300)">
      <g opacity="0.95">
        {/* outer palisade shadow */}
        <rect x="-130" y="-100" width="260" height="200" fill="#1c1410" opacity="0.35" />
        {/* palisade berm — bright on NW edge */}
        <path d="M -130 -100 L 130 -100 L 130 100 L -130 100 Z"
          fill="none" stroke="#f0d59a" strokeWidth="3" />
        <path d="M -130 -100 L 130 -100 L 130 100" stroke="#fff1cd" strokeWidth="4" fill="none" opacity="0.7" />
        {/* bastions at corners */}
        {[[-130, -100], [130, -100], [130, 100], [-130, 100]].map(([x, y], i) => (
          <rect key={i} x={x - 12} y={y - 12} width="24" height="24" fill="#1c1410" stroke="#f0d59a" strokeWidth="1.5" />
        ))}
        {/* cellar pits — dark squares inside */}
        {[[-70, -45], [40, -45], [-70, 35], [40, 35]].map(([x, y], i) => (
          <g key={i}>
            <rect x={x} y={y} width="30" height="20" fill="#0c0805" />
            <rect x={x + 1} y={y + 1} width="30" height="20" fill="none" stroke="#f0d59a" strokeWidth="0.6" opacity="0.7" />
          </g>
        ))}
        {/* gate opening */}
        <rect x="-8" y="98" width="16" height="6" fill="#cba26a" />
      </g>
    </g>
  );
}

function RectOverlay() {
  // geometric extraction in cyan/ochre overlay
  return (
    <g transform="translate(300 300)">
      <rect x="-130" y="-100" width="260" height="200" stroke="#b8722a" strokeWidth="1.2" fill="rgba(184,114,42,0.08)" strokeDasharray="4 3" />
      {/* axis arrows */}
      <line x1="-160" y1="0" x2="160" y2="0" stroke="#b8722a" strokeWidth="0.8" strokeDasharray="2 3" />
      <line x1="0" y1="-130" x2="0" y2="130" stroke="#b8722a" strokeWidth="0.8" strokeDasharray="2 3" />
      <text x="138" y="-2" fontFamily="IBM Plex Mono" fontSize="10" fill="#b8722a">90.0°</text>
      <text x="-128" y="-104" fontFamily="IBM Plex Mono" fontSize="10" fill="#b8722a">NW</text>
      <text x="-128" y="-90" fontFamily="IBM Plex Mono" fontSize="9" fill="#faf6ec" opacity="0.7">260 × 200 m</text>
    </g>
  );
}

function RadialFeature() {
  const cx = 300, cy = 300, R = 120, spokes = 28;
  return (
    <g>
      {/* outer ring of cobbles */}
      {Array.from({ length: 64 }).map((_, i) => {
        const a = (i / 64) * Math.PI * 2;
        const r = R + Math.sin(i * 1.3) * 3;
        return (
          <circle key={i} cx={cx + Math.cos(a) * r} cy={cy + Math.sin(a) * r} r="3" fill="#f0d59a" opacity="0.9" />
        );
      })}
      {/* spokes — lines of stones */}
      {Array.from({ length: spokes }).map((_, i) => {
        const a = (i / spokes) * Math.PI * 2;
        const stones = 8 + (i % 3);
        return Array.from({ length: stones }).map((__, j) => {
          const r = 18 + (j / stones) * (R - 22);
          return (
            <circle key={`${i}-${j}`} cx={cx + Math.cos(a) * r} cy={cy + Math.sin(a) * r} r="1.6" fill="#e8c585" opacity={0.75 + (j / stones) * 0.2} />
          );
        });
      })}
      {/* central cairn */}
      <circle cx={cx} cy={cy} r="22" fill="#1c1410" />
      <circle cx={cx} cy={cy} r="22" fill="none" stroke="#fff1cd" strokeWidth="2" />
      {/* iniskim scatter outside */}
      {Array.from({ length: 24 }).map((_, i) => {
        const a = ((i * 71) % 360) * Math.PI / 180;
        const r = R + 30 + (i % 5) * 12;
        return <circle key={`s${i}`} cx={cx + Math.cos(a) * r} cy={cy + Math.sin(a) * r} r="1.2" fill="#f0d59a" opacity="0.5" />;
      })}
    </g>
  );
}

function RadialOverlay() {
  const cx = 300, cy = 300, R = 120, spokes = 28;
  return (
    <g>
      <circle cx={cx} cy={cy} r={R} stroke="#b8722a" strokeWidth="1.2" fill="rgba(184,114,42,0.08)" strokeDasharray="4 3" />
      <circle cx={cx} cy={cy} r="22" stroke="#b8722a" strokeWidth="1" fill="none" strokeDasharray="2 2" />
      {Array.from({ length: spokes }).map((_, i) => {
        const a = (i / spokes) * Math.PI * 2;
        return (
          <line key={i}
            x1={cx + Math.cos(a) * 22} y1={cy + Math.sin(a) * 22}
            x2={cx + Math.cos(a) * R} y2={cy + Math.sin(a) * R}
            stroke="#b8722a" strokeWidth="0.5" opacity="0.6" />
        );
      })}
      <text x={cx + R + 8} y={cy} fontFamily="IBM Plex Mono" fontSize="10" fill="#b8722a">r = 13.5 m</text>
      <text x={cx} y={cy - R - 8} fontFamily="IBM Plex Mono" fontSize="10" fill="#b8722a" textAnchor="middle">28 spokes</text>
    </g>
  );
}

const { useMemo } = React;

function Legend({ kind }) {
  const isRect = kind === "rect";
  return (
    <div style={{ display: "grid", gridTemplateColumns: "auto 1fr auto", gap: 16, alignItems: "center", padding: "12px 16px", border: "1px solid var(--rule)", background: "var(--paper)" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        {isRect ? (
          <svg width="22" height="22"><rect x="3" y="3" width="16" height="16" stroke="var(--ink)" strokeWidth="1.5" fill="none" /></svg>
        ) : (
          <svg width="22" height="22"><circle cx="11" cy="11" r="8" stroke="var(--ochre-deep)" strokeWidth="1.5" fill="none" /><circle cx="11" cy="11" r="2" fill="var(--ochre-deep)" /></svg>
        )}
        <div className="mono-up" style={{ fontSize: 10, color: "var(--ink)" }}>{isRect ? "Rectilinear" : "Radial"}</div>
      </div>
      <div className="mono" style={{ fontSize: 11, color: "var(--ink-soft)" }}>
        {isRect ? "Mean angle of contiguous edges: 90.0° ± 0.4° · 4 corners detected" : "Rotational symmetry order: 28 · Σ angular variance: 0.4°"}
      </div>
      <div className="mono" style={{ fontSize: 11, color: "var(--ink-mute)" }}>
        {isRect ? "5–50 m freq. band" : "rotation-invariant"}
      </div>
    </div>
  );
}

Object.assign(window, { Thesis, Signature });
