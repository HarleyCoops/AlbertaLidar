/* global React, TopoBg, Reveal, SectionHead */
/* ============================================================
   Point Cloud Viewer mockup + Pipeline + Quick Start + Roadmap + Respect
   ============================================================ */

const { useState: useStateV, useEffect: useEffectV, useRef: useRefV } = React;

/* ============================================================
   POINT CLOUD VIEWER — animated rotating point cloud
   ============================================================ */
function Viewer() {
  const canvasRef = useRefV(null);
  const [exag, setExag] = useStateV(2.0);
  const [angle, setAngle] = useStateV(35);
  const [playing, setPlaying] = useStateV(true);
  const [feature, setFeature] = useStateV("rect"); // rect | radial

  useEffectV(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const resize = () => {
      const r = canvas.getBoundingClientRect();
      canvas.width = r.width * dpr;
      canvas.height = r.height * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    // Build point cloud: heightfield + feature
    const points = [];
    const N = 70;
    for (let i = 0; i < N; i++) {
      for (let j = 0; j < N; j++) {
        const u = (i / N - 0.5) * 2;
        const v = (j / N - 0.5) * 2;
        // base undulating terrain
        let h = Math.sin(u * 3) * 0.08 + Math.cos(v * 2.4) * 0.06 + (Math.sin(u * 8 + v * 7) * 0.03);
        // feature contribution
        if (feature === "rect") {
          // a rectangular palisade ridge
          const inRect = Math.abs(u) < 0.42 && Math.abs(v) < 0.32;
          const onEdge = inRect && (Math.abs(Math.abs(u) - 0.42) < 0.02 || Math.abs(Math.abs(v) - 0.32) < 0.02);
          if (onEdge) h += 0.16;
          // cellar pits
          const px = u > 0 ? 0.2 : -0.2;
          const py = v > 0 ? 0.15 : -0.15;
          if (Math.abs(u - px) < 0.07 && Math.abs(v - py) < 0.05) h -= 0.12;
        } else {
          // radial wheel
          const r = Math.sqrt(u * u + v * v);
          if (Math.abs(r - 0.45) < 0.02) h += 0.15;
          if (r < 0.06) h += 0.18; // central cairn
          // spokes
          const theta = Math.atan2(v, u);
          const spokeMod = (theta + Math.PI) / (Math.PI * 2) * 28;
          const onSpoke = Math.abs(spokeMod - Math.round(spokeMod)) < 0.07;
          if (onSpoke && r < 0.45 && r > 0.06) h += 0.08;
        }
        points.push([u, v, h]);
      }
    }

    let rot = 0;
    let raf;
    const draw = () => {
      const W = canvas.width / dpr, H = canvas.height / dpr;
      // bg
      ctx.fillStyle = "#0e0a07";
      ctx.fillRect(0, 0, W, H);
      // subtle grid floor
      ctx.strokeStyle = "rgba(180,140,90,0.05)";
      ctx.lineWidth = 0.5;
      for (let i = 0; i <= 20; i++) {
        const t = i / 20;
        ctx.beginPath();
        ctx.moveTo(t * W, 0);
        ctx.lineTo(t * W, H);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(0, t * H);
        ctx.lineTo(W, t * H);
        ctx.stroke();
      }
      // crosshair
      ctx.strokeStyle = "rgba(212,160,74,0.18)";
      ctx.lineWidth = 0.6;
      ctx.beginPath();
      ctx.moveTo(W / 2, 0); ctx.lineTo(W / 2, H);
      ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2);
      ctx.stroke();

      // project
      const tilt = (angle * Math.PI) / 180;
      const cx = W / 2, cy = H / 2 + 30;
      const scale = Math.min(W, H) * 0.42;
      const cosR = Math.cos(rot), sinR = Math.sin(rot);
      const cosT = Math.cos(tilt), sinT = Math.sin(tilt);

      // sort by depth
      const projected = points.map(([u, v, h]) => {
        const x1 = u * cosR - v * sinR;
        const z1 = u * sinR + v * cosR;
        const y1 = -h * exag;
        const yT = y1 * cosT - z1 * sinT;
        const zT = y1 * sinT + z1 * cosT;
        return { x: cx + x1 * scale, y: cy + yT * scale, depth: zT, h };
      });
      projected.sort((a, b) => a.depth - b.depth);

      for (const p of projected) {
        // color by elevation — ochre ramp on dark
        const hh = p.h * exag;
        const t = Math.max(0, Math.min(1, (hh + 0.15) / 0.4));
        const r = Math.round(60 + t * 200);
        const g = Math.round(40 + t * 140);
        const b = Math.round(20 + t * 50);
        const sz = 0.9 + (1 - (p.depth + 1) / 2) * 0.8;
        ctx.fillStyle = `rgba(${r}, ${g}, ${b}, ${0.55 + t * 0.4})`;
        ctx.fillRect(p.x, p.y, sz, sz);
      }

      // bounding box wireframe
      ctx.strokeStyle = "rgba(212,160,74,0.35)";
      ctx.lineWidth = 0.8;
      const box = [];
      const corners = [[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]];
      const proj = ([u, v, h]) => {
        const x1 = u * cosR - v * sinR;
        const z1 = u * sinR + v * cosR;
        const y1 = -h * exag;
        const yT = y1 * cosT - z1 * sinT;
        const zT = y1 * sinT + z1 * cosT;
        return { x: cx + x1 * scale, y: cy + yT * scale, depth: zT };
      };
      const projC = corners.map(proj);
      ctx.beginPath();
      projC.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
      ctx.closePath();
      ctx.stroke();

      if (playing) rot += 0.006;
      raf = requestAnimationFrame(draw);
    };
    draw();
    return () => { cancelAnimationFrame(raf); window.removeEventListener("resize", resize); };
  }, [exag, angle, playing, feature]);

  return (
    <section id="viewer" style={{ padding: "120px 0 100px", background: "#1c1814", color: "#f3ecdc", position: "relative", borderTop: "1px solid var(--ink)" }}>
      <div className="wrap">
        <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", gap: 32, alignItems: "baseline", paddingTop: 28, marginBottom: 36, borderTop: "1px solid rgba(243,236,220,0.2)" }}>
          <div className="mono" style={{ fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", color: "var(--gold)", paddingTop: 8 }}>
            <span style={{ color: "var(--gold)", marginRight: 12 }}>05</span>The renderer
          </div>
          <h2 className="display" style={{ margin: 0, color: "#faf6ec", fontSize: "clamp(36px, 4.6vw, 58px)", lineHeight: 1.02, letterSpacing: "-0.02em" }}>
            A flat hillshade is a waste of three dimensions
          </h2>
        </div>

        <p className="lede" style={{ maxWidth: 760, color: "rgba(250,246,236,0.75)", marginBottom: 40 }}>
          Take the DTM. Mesh it with vertical exaggeration. Light it at low angle. Orbit the camera. Twelve seconds of footage tells the story a static figure can't — that the square corner and the radial cobble pattern are <em>still right there</em>, in the surface of the prairie.
        </p>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 320px", gap: 24 }}>
          {/* Canvas */}
          <div style={{ position: "relative", aspectRatio: "16/10", background: "#0e0a07", border: "1px solid rgba(243,236,220,0.2)", overflow: "hidden" }}>
            <canvas ref={canvasRef} style={{ width: "100%", height: "100%", display: "block" }} />
            {/* HUD overlays */}
            <div style={{ position: "absolute", top: 12, left: 12, display: "flex", flexDirection: "column", gap: 4 }}>
              <div className="mono" style={{ fontSize: 10, color: "rgba(243,236,220,0.5)", letterSpacing: "0.15em" }}>POINT CLOUD · {feature === "rect" ? "RMH-7" : "MAJ-2"}</div>
              <div className="mono" style={{ fontSize: 10, color: "rgba(243,236,220,0.5)" }}>
                {feature === "rect" ? "52.3793°N · 114.9183°W" : "50.5852°N · 112.4106°W"}
              </div>
            </div>
            <div style={{ position: "absolute", top: 12, right: 12, textAlign: "right" }}>
              <div className="mono" style={{ fontSize: 10, color: "rgba(243,236,220,0.5)", letterSpacing: "0.15em" }}>4,900 PTS · DTM 1m</div>
              <div className="mono" style={{ fontSize: 10, color: "var(--gold)" }}>{playing ? "▶ ORBIT" : "❚❚ PAUSED"}</div>
            </div>
            <div style={{ position: "absolute", bottom: 12, left: 12 }}>
              <div className="mono" style={{ fontSize: 9, color: "rgba(243,236,220,0.4)", letterSpacing: "0.18em" }}>SUN AZ 315° · EL 35° · Z×{exag.toFixed(1)}</div>
            </div>
            <div style={{ position: "absolute", bottom: 12, right: 12 }}>
              <div className="mono" style={{ fontSize: 9, color: "rgba(243,236,220,0.4)", letterSpacing: "0.18em" }}>1 KM × 1 KM CLIP</div>
            </div>
            {/* axis indicator */}
            <svg style={{ position: "absolute", bottom: 14, left: "50%", transform: "translateX(-50%)" }} width="80" height="50" viewBox="0 0 80 50">
              <line x1="40" y1="40" x2="40" y2="10" stroke="#d4a04a" strokeWidth="1" />
              <line x1="40" y1="40" x2="68" y2="44" stroke="#b8722a" strokeWidth="1" />
              <line x1="40" y1="40" x2="12" y2="44" stroke="#6e8a92" strokeWidth="1" />
              <text x="40" y="6" fontFamily="IBM Plex Mono" fontSize="8" fill="#d4a04a" textAnchor="middle">Z</text>
              <text x="72" y="48" fontFamily="IBM Plex Mono" fontSize="8" fill="#b8722a">E</text>
              <text x="8" y="48" fontFamily="IBM Plex Mono" fontSize="8" fill="#6e8a92" textAnchor="end">N</text>
            </svg>
          </div>

          {/* Controls panel */}
          <div style={{ background: "rgba(243,236,220,0.04)", border: "1px solid rgba(243,236,220,0.15)", padding: 18 }}>
            <div className="mono-up" style={{ color: "var(--gold)", fontSize: 10, marginBottom: 14 }}>Viewer · Controls</div>

            <div style={{ display: "flex", gap: 0, marginBottom: 22, border: "1px solid rgba(243,236,220,0.2)" }}>
              {[["rect", "Fur post"], ["radial", "Med. wheel"]].map(([k, lbl]) => (
                <button key={k} onClick={() => setFeature(k)}
                  style={{
                    flex: 1,
                    background: feature === k ? "var(--gold)" : "transparent",
                    color: feature === k ? "#1c1814" : "rgba(243,236,220,0.8)",
                    border: 0,
                    fontFamily: "var(--mono)",
                    fontSize: 11,
                    letterSpacing: "0.12em",
                    textTransform: "uppercase",
                    padding: "10px 8px",
                    cursor: "pointer",
                  }}>
                  {lbl}
                </button>
              ))}
            </div>

            <SliderRow label="Vertical exag." value={exag} min={1} max={4} step={0.1} onChange={setExag} unit="×" />
            <SliderRow label="Sun elevation" value={angle} min={10} max={70} step={1} onChange={setAngle} unit="°" />

            <button onClick={() => setPlaying(!playing)}
              style={{
                marginTop: 18,
                width: "100%",
                background: playing ? "transparent" : "var(--gold)",
                color: playing ? "rgba(243,236,220,0.9)" : "#1c1814",
                border: "1px solid " + (playing ? "rgba(243,236,220,0.3)" : "var(--gold)"),
                padding: "11px 0",
                fontFamily: "var(--mono)",
                fontSize: 11,
                letterSpacing: "0.18em",
                textTransform: "uppercase",
                cursor: "pointer",
              }}>
              {playing ? "❚❚  Pause orbit" : "▶  Resume orbit"}
            </button>

            <div style={{ marginTop: 22, paddingTop: 16, borderTop: "1px solid rgba(243,236,220,0.15)" }}>
              <div className="mono-up" style={{ color: "rgba(243,236,220,0.5)", fontSize: 10 }}>Output</div>
              <div style={{ marginTop: 10, display: "grid", gridTemplateColumns: "auto 1fr", gap: "6px 10px" }}>
                {[
                  ["FORMAT", "MP4 · 1080p"],
                  ["FRAMES", "180 @ 24fps"],
                  ["ENGINE", "Blender / Cycles"],
                  ["DURATION", "00:07.5"],
                ].map(([k, v]) => (
                  <React.Fragment key={k}>
                    <span className="mono" style={{ fontSize: 10, color: "rgba(243,236,220,0.4)", letterSpacing: "0.12em" }}>{k}</span>
                    <span className="mono" style={{ fontSize: 11, color: "rgba(243,236,220,0.9)" }}>{v}</span>
                  </React.Fragment>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function SliderRow({ label, value, min, max, step, onChange, unit = "" }) {
  return (
    <div style={{ marginBottom: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
        <span className="mono" style={{ fontSize: 10, color: "rgba(243,236,220,0.55)", letterSpacing: "0.12em", textTransform: "uppercase" }}>{label}</span>
        <span className="mono" style={{ fontSize: 11, color: "var(--gold)" }}>{value.toFixed(step < 1 ? 1 : 0)}{unit}</span>
      </div>
      <input
        type="range" min={min} max={max} step={step}
        value={value} onChange={(e) => onChange(parseFloat(e.target.value))}
        style={{ width: "100%", accentColor: "#d4a04a" }}
      />
    </div>
  );
}

/* ============================================================
   PIPELINE: Finder + Renderer flow
   ============================================================ */
function Pipeline() {
  const [stage, setStage] = useStateV(0);
  useEffectV(() => {
    const t = setInterval(() => setStage((s) => (s + 1) % 6), 1800);
    return () => clearInterval(t);
  }, []);

  const stages = [
    { tag: "01", lbl: "Click target", det: "Lat/lng captured from globe", side: "finder" },
    { tag: "02", lbl: "Query NRCan", det: "ESRI REST · even + odd UTM", side: "finder" },
    { tag: "03", lbl: "Dedupe tiles", det: "Direct FTP URLs returned", side: "finder" },
    { tag: "04", lbl: "Download DTM", det: "GeoTIFF · 1 m resolution", side: "renderer" },
    { tag: "05", lbl: "Mesh + exag.", det: "Z × 2 · low-angle sun", side: "renderer" },
    { tag: "06", lbl: "Orbit render", det: "180 frames → MP4", side: "renderer" },
  ];

  return (
    <section id="pipeline" style={{ padding: "120px 0 100px", position: "relative" }}>
      <div className="wrap">
        <SectionHead num="06" kicker="Chapter · The pipeline" title="Two halves: finder, then renderer" anchor="pipeline-head" />

        <p className="lede" style={{ maxWidth: 760, marginBottom: 56 }}>
          A browser app for <em>finding</em> free LiDAR; a Blender stack for <em>rendering</em> it. Click anywhere on Alberta. The repo returns the raster URLs and the camera rig.
        </p>

        {/* Pipeline diagram */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 0, border: "1px solid var(--ink)" }}>
          {/* FINDER */}
          <div style={{ padding: 28, borderRight: "1px solid var(--ink)", background: "var(--paper)", position: "relative" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 24 }}>
              <div>
                <div className="mono-up" style={{ color: "var(--ink-mute)", fontSize: 10 }}>Half 1</div>
                <div style={{ fontFamily: "var(--serif)", fontSize: 28, lineHeight: 1.1, marginTop: 4 }}>The finder</div>
                <div className="mono" style={{ fontSize: 11, color: "var(--ink-mute)", marginTop: 4 }}>Vite · React · CesiumJS</div>
              </div>
              <svg width="38" height="38" viewBox="0 0 38 38">
                <circle cx="19" cy="19" r="14" stroke="var(--ink)" fill="none" />
                <ellipse cx="19" cy="19" rx="14" ry="6" stroke="var(--ink)" fill="none" />
                <line x1="5" y1="19" x2="33" y2="19" stroke="var(--ink)" />
                <circle cx="19" cy="19" r="2.5" fill="var(--ochre-deep)" />
              </svg>
            </div>
            {stages.filter(s => s.side === "finder").map((s, i) => (
              <PipelineStep key={s.tag} stage={s} active={stage === stages.indexOf(s)} />
            ))}
          </div>

          {/* RENDERER */}
          <div style={{ padding: 28, background: "#1c1814", color: "#f3ecdc", position: "relative" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 24 }}>
              <div>
                <div className="mono-up" style={{ color: "rgba(243,236,220,0.5)", fontSize: 10 }}>Half 2</div>
                <div style={{ fontFamily: "var(--serif)", fontSize: 28, lineHeight: 1.1, marginTop: 4, color: "#faf6ec" }}>The renderer</div>
                <div className="mono" style={{ fontSize: 11, color: "rgba(243,236,220,0.5)", marginTop: 4 }}>Blender · Python · FFMPEG</div>
              </div>
              <svg width="38" height="38" viewBox="0 0 38 38">
                <rect x="6" y="11" width="26" height="16" stroke="var(--gold)" fill="none" />
                <polygon points="6,11 19,3 32,11" stroke="var(--gold)" fill="none" />
                <line x1="6" y1="27" x2="32" y2="27" stroke="var(--gold)" />
                <circle cx="19" cy="19" r="3" fill="var(--gold)" />
              </svg>
            </div>
            {stages.filter(s => s.side === "renderer").map((s) => (
              <PipelineStep key={s.tag} stage={s} active={stage === stages.indexOf(s)} dark />
            ))}
          </div>
        </div>

        {/* Code block */}
        <div style={{ marginTop: 56, display: "grid", gridTemplateColumns: "220px 1fr", gap: 32, alignItems: "start" }}>
          <div>
            <div className="mono-up" style={{ color: "var(--ink)", marginBottom: 8 }}>Quick start</div>
            <p className="body-sans" style={{ fontSize: 14, color: "var(--ink-mute)", margin: 0 }}>
              Three commands to the finder. One command to render a flythrough headlessly.
            </p>
          </div>
          <div style={{ background: "#1c1814", color: "#f3ecdc", border: "1px solid var(--ink)", overflow: "hidden" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "10px 14px", borderBottom: "1px solid rgba(243,236,220,0.15)" }}>
              <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#b8722a" }} />
              <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#d4a04a" }} />
              <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#6b6a3d" }} />
              <span className="mono" style={{ marginLeft: 12, fontSize: 11, color: "rgba(243,236,220,0.5)" }}>~/AlbertaLidar — bash</span>
            </div>
            <pre style={{ margin: 0, padding: "18px 18px 22px", fontFamily: "var(--mono)", fontSize: 12.5, lineHeight: 1.7, color: "#f3ecdc", overflowX: "auto" }}>
{`$ git clone https://github.com/HarleyCoops/AlbertaLidar.git
$ cd AlbertaLidar && npm install
$ npm run dev          `}<span style={{ color: "#7a7363" }}>{`# → http://localhost:3001`}</span>{`

$ blender --background --python Blender/mcp_entrypoint.py -- \\
    --lat `}<span style={{ color: "#d4a04a" }}>52.3793</span>{` --lon `}<span style={{ color: "#d4a04a" }}>-114.9183</span>{` \\
    --label `}<span style={{ color: "#d4a04a" }}>"Rocky Mountain House"</span>{` \\
    --radius `}<span style={{ color: "#d4a04a" }}>120</span>{` --frames `}<span style={{ color: "#d4a04a" }}>180</span>{`
`}<span style={{ color: "#7a7363" }}>{`→ output_path: ./Blender/output/rmh_orbit.mp4
  duration:    7.5s
  frames:      180 @ 24fps`}</span>
            </pre>
          </div>
        </div>
      </div>
    </section>
  );
}

function PipelineStep({ stage, active, dark }) {
  return (
    <div style={{
      display: "grid",
      gridTemplateColumns: "44px 1fr auto",
      gap: 14,
      alignItems: "center",
      padding: "14px 0",
      borderTop: `1px solid ${dark ? "rgba(243,236,220,0.12)" : "var(--rule)"}`,
      opacity: active ? 1 : 0.55,
      transition: "opacity .3s",
    }}>
      <span className="mono" style={{ fontSize: 11, color: dark ? "rgba(243,236,220,0.45)" : "var(--ink-mute)", letterSpacing: "0.1em" }}>{stage.tag}</span>
      <div>
        <div style={{ fontFamily: "var(--sans)", fontSize: 16, fontWeight: 500, color: dark ? "#faf6ec" : "var(--ink)" }}>{stage.lbl}</div>
        <div className="mono" style={{ fontSize: 11, color: dark ? "rgba(243,236,220,0.5)" : "var(--ink-mute)", marginTop: 2 }}>{stage.det}</div>
      </div>
      <span style={{
        display: "inline-block",
        width: 8, height: 8,
        background: active ? (dark ? "var(--gold)" : "var(--ochre)") : "transparent",
        border: `1px solid ${dark ? "rgba(243,236,220,0.4)" : "var(--ink-mute)"}`,
        borderRadius: "50%",
      }} />
    </div>
  );
}

/* ============================================================
   ROADMAP + RESPECT closer
   ============================================================ */
function Roadmap() {
  const items = [
    { done: true, lbl: "Finder app — NRCan REST queries, dedupe across UTM zones" },
    { done: true, lbl: "Blender orbit-render demo (50-frame turntable)" },
    { done: false, lbl: "Replace placeholder plane with real DTM-to-mesh importer" },
    { done: false, lbl: "Sub-tile clipping (1 km radius) with rasterio" },
    { done: false, lbl: "Cultural-signature overlay (rectilinear vs curvilinear extraction)" },
    { done: false, lbl: "Side-by-side comparison renders for the four anchor sites" },
    { done: false, lbl: "Native LAZ point-cloud processing for smoothed-out features" },
  ];
  return (
    <section id="roadmap" style={{ padding: "120px 0 80px", background: "var(--bg-warm)", borderTop: "1px solid var(--rule)", borderBottom: "1px solid var(--rule)" }}>
      <div className="wrap">
        <SectionHead num="07" kicker="Chapter · Honest status" title="What works · What's next" anchor="roadmap-head" />
        <div style={{ display: "grid", gridTemplateColumns: "200px 1fr", gap: 32 }}>
          <div className="mono-up" style={{ color: "var(--ink)", paddingTop: 4 }}>Working draft</div>
          <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
            {items.map((it, i) => (
              <li key={i} style={{ display: "grid", gridTemplateColumns: "44px 90px 1fr", gap: 14, alignItems: "center", padding: "16px 0", borderTop: "1px solid var(--rule)" }}>
                <span style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", width: 22, height: 22, border: `1.5px solid ${it.done ? "var(--ochre-deep)" : "var(--ink-mute)"}`, background: it.done ? "var(--ochre-deep)" : "transparent", color: "var(--paper)" }}>
                  {it.done && <svg width="12" height="12" viewBox="0 0 12 12"><path d="M 2 6 L 5 9 L 10 3" stroke="var(--paper)" strokeWidth="2" fill="none" /></svg>}
                </span>
                <span className="mono" style={{ fontSize: 10, letterSpacing: "0.14em", textTransform: "uppercase", color: it.done ? "var(--ochre-deep)" : "var(--ink-mute)" }}>
                  {it.done ? "Shipped" : "Next"}
                </span>
                <span style={{ fontFamily: "var(--serif)", fontSize: 18, lineHeight: 1.35, color: "var(--ink)" }}>{it.lbl}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function Respect() {
  return (
    <section id="respect" style={{ padding: "120px 0 80px", position: "relative" }}>
      <div className="wrap-narrow" style={{ maxWidth: 820 }}>
        <div className="mono-up" style={{ color: "var(--ochre-deep)", marginBottom: 24, textAlign: "center" }}>
          <span style={{ display: "inline-block", width: 10, height: 10, background: "var(--ochre)", marginRight: 10, transform: "translateY(1px)" }} />
          A note on respect
        </div>
        <p className="display" style={{ fontSize: "clamp(24px, 2.8vw, 36px)", lineHeight: 1.32, color: "var(--ink)", textAlign: "center", margin: 0 }}>
          The sites named here are sacred to the First Nations whose ancestors built and used them, and remain under the cultural stewardship of <em>Treaty 6, 7, and 8</em> communities.
        </p>
        <p className="body-prose" style={{ marginTop: 32, textAlign: "center", color: "var(--ink-soft)" }}>
          This project uses only publicly available, government-released LiDAR coverage; no on-the-ground survey, no excavation, no disturbance. Specific stone-feature coordinates beyond the well-published ones above are deliberately omitted, per Alberta provincial archaeology disclosure policy.
        </p>
      </div>
    </section>
  );
}

/* ============================================================
   REFERENCES / FOOTER
   ============================================================ */
function Footer() {
  const refs = [
    ["Natural Resources Canada", "HRDEM Open Data — OGL-Canada"],
    ["Borden System of Canada", "Canadian Archaeological Association"],
    ["Davis, M.J.M. et al.", "Archaeological Potential Modelling with LIDAR · CAA"],
    ["Guyot, Lennon, Hubert-Moy", "LiDAR Applications in Archaeology — Archaeological Prospection"],
    ["Chase, A.S.Z. et al. (2023)", "Lidar, Space, and Time in Archaeology — Ann. Rev. Anthropology"],
  ];
  return (
    <footer style={{ background: "var(--ink)", color: "var(--paper)", padding: "80px 0 60px", borderTop: "1px solid var(--ink)" }}>
      <div className="wrap" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 64 }}>
        <div>
          <div className="mono-up" style={{ color: "var(--gold)", fontSize: 10 }}>
            <span style={{ display: "inline-block", width: 10, height: 10, background: "var(--ochre)", marginRight: 10, transform: "translateY(1px)" }} />
            AlbertaLidar
          </div>
          <h3 className="display" style={{ color: "#faf6ec", fontSize: 38, lineHeight: 1.05, margin: "16px 0 24px", letterSpacing: "-0.018em" }}>
            Pull a tile.<br />Render the rectangle.<br /><em>See what the prairie kept.</em>
          </h3>
          <a href="https://github.com/HarleyCoops/AlbertaLidar" target="_blank" rel="noopener" style={{ color: "var(--gold)", borderBottom: "1px solid var(--gold)", fontFamily: "var(--mono)", fontSize: 12, letterSpacing: "0.14em", textTransform: "uppercase" }}>
            github.com/HarleyCoops/AlbertaLidar →
          </a>
        </div>
        <div>
          <div className="mono-up" style={{ color: "rgba(243,236,220,0.5)", fontSize: 10, marginBottom: 16 }}>References</div>
          <div style={{ display: "grid", gap: 14 }}>
            {refs.map(([who, what], i) => (
              <div key={i} style={{ display: "grid", gridTemplateColumns: "24px 1fr 2fr", gap: 12, paddingBottom: 12, borderBottom: "1px solid rgba(243,236,220,0.12)" }}>
                <span className="mono" style={{ fontSize: 10, color: "rgba(243,236,220,0.4)" }}>{String(i + 1).padStart(2, "0")}</span>
                <span style={{ fontFamily: "var(--serif)", fontSize: 14, color: "#faf6ec" }}>{who}</span>
                <span className="mono" style={{ fontSize: 11, color: "rgba(243,236,220,0.6)" }}>{what}</span>
              </div>
            ))}
          </div>
          <div className="mono" style={{ marginTop: 32, fontSize: 10, color: "rgba(243,236,220,0.4)", letterSpacing: "0.12em" }}>
            Tiles contain information licensed under the Open Government Licence – Canada.
          </div>
        </div>
      </div>
    </footer>
  );
}

Object.assign(window, { Viewer, Pipeline, Roadmap, Respect, Footer });
