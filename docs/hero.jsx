/* global React, TopoBg, Placeholder, Reveal, Coord */
/* ============================================================
   Hero + sticky chapter nav
   ============================================================ */

const { useState: useStateH, useEffect: useEffectH, useRef: useRefH } = React;

function ChapterNav({ chapters }) {
  const [active, setActive] = useStateH(0);
  const [progress, setProgress] = useStateH(0);

  useEffectH(() => {
    const onScroll = () => {
      const h = document.documentElement;
      const max = h.scrollHeight - h.clientHeight;
      const p = Math.max(0, Math.min(1, h.scrollTop / Math.max(1, max)));
      setProgress(p);

      // Find active chapter by which section's top is above mid-viewport
      let cur = 0;
      const mid = window.innerHeight * 0.35;
      chapters.forEach((c, i) => {
        const el = document.getElementById(c.anchor);
        if (el) {
          const top = el.getBoundingClientRect().top;
          if (top <= mid) cur = i;
        }
      });
      setActive(cur);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [chapters]);

  return (
    <aside
      style={{
        position: "fixed",
        top: 0, left: 0,
        height: "100vh",
        width: 220,
        padding: "32px 20px",
        borderRight: "1px solid var(--rule-soft)",
        background: "linear-gradient(90deg, var(--bg) 80%, transparent)",
        display: "flex",
        flexDirection: "column",
        gap: 18,
        zIndex: 50,
        pointerEvents: "none",
      }}
      className="chapter-nav"
    >
      <div style={{ pointerEvents: "auto" }}>
        <div className="mono-up" style={{ color: "var(--ink)", fontSize: 10, marginBottom: 4 }}>
          <span style={{ display: "inline-block", width: 10, height: 10, background: "var(--ochre)", marginRight: 8, transform: "translateY(1px)" }} />
          AlbertaLidar
        </div>
        <div className="mono" style={{ color: "var(--ink-mute)", fontSize: 10 }}>A field essay · v0.1</div>
      </div>

      <div style={{ height: 1, background: "var(--rule)" }} />

      <nav style={{ display: "flex", flexDirection: "column", gap: 2, pointerEvents: "auto" }}>
        {chapters.map((c, i) => (
          <a
            key={c.anchor}
            href={`#${c.anchor}`}
            style={{
              display: "grid",
              gridTemplateColumns: "28px 1fr",
              gap: 6,
              padding: "7px 0",
              border: 0,
              fontFamily: "var(--mono)",
              fontSize: 11,
              letterSpacing: "0.05em",
              color: i === active ? "var(--ink)" : "var(--ink-mute)",
              textTransform: "uppercase",
              transition: "color .2s",
            }}
          >
            <span style={{ color: i === active ? "var(--ochre)" : "var(--ink-mute)" }}>
              {String(i + 1).padStart(2, "0")}
            </span>
            <span style={{ fontWeight: i === active ? 500 : 400 }}>{c.label}</span>
          </a>
        ))}
      </nav>

      <div style={{ marginTop: "auto", pointerEvents: "auto" }}>
        <div style={{ height: 2, background: "var(--rule-soft)", position: "relative", overflow: "hidden" }}>
          <div style={{ position: "absolute", inset: 0, width: `${(progress * 100).toFixed(2)}%`, background: "var(--ochre)" }} />
        </div>
        <div className="mono" style={{ marginTop: 6, color: "var(--ink-mute)", fontSize: 10, display: "flex", justifyContent: "space-between" }}>
          <span>{(progress * 100).toFixed(0)}%</span>
          <span>53.93° N · 116.58° W</span>
        </div>
      </div>
    </aside>
  );
}

/* ---------- Hero ---------- */
function Hero() {
  const [t, setT] = useStateH(0);
  useEffectH(() => {
    let raf;
    const tick = () => { setT((v) => v + 1); raf = requestAnimationFrame(tick); };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <section
      id="hero"
      style={{
        position: "relative",
        minHeight: "100vh",
        padding: "64px 0 48px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        overflow: "hidden",
        borderBottom: "1px solid var(--rule)",
      }}
    >
      {/* topo background */}
      <TopoBg tone="ink" opacity={0.09} density={26} seed={3} />

      {/* top bar */}
      <div className="wrap" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", position: "relative", zIndex: 2 }}>
        <div className="mono-up" style={{ color: "var(--ink)" }}>
          <span style={{ display: "inline-block", width: 10, height: 10, background: "var(--ochre)", marginRight: 10, transform: "translateY(1px)" }} />
          Field Essay № 01 · Reading the ground
        </div>
        <div className="mono" style={{ color: "var(--ink-mute)" }}>
          NRCan HRDEM · OGL-Canada · Open data
        </div>
      </div>

      {/* main title block */}
      <div className="wrap" style={{ position: "relative", zIndex: 2, paddingTop: "8vh" }}>
        <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) minmax(0, 0.42fr)", gap: 64, alignItems: "end" }}>
          <div>
            <div className="eyebrow" style={{ marginBottom: 22 }}>
              <span className="dot" />
              ALBERTA · 49°N – 60°N · A worldview leaves a footprint
            </div>
            <h1 className="display" style={{ margin: 0, fontSize: "clamp(56px, 9.4vw, 148px)", lineHeight: 0.94, letterSpacing: "-0.025em" }}>
              Reading <em style={{ fontStyle: "italic", color: "var(--ochre-deep)" }}>culture</em>
              <br />
              in the <span style={{ position: "relative", display: "inline-block" }}>
                ground
                <svg viewBox="0 0 300 28" preserveAspectRatio="none" style={{ position: "absolute", left: 0, right: 0, bottom: -10, width: "100%", height: 18 }}>
                  <path d="M 2 14 C 60 4, 120 24, 180 12 S 290 16, 298 10" stroke="var(--ochre)" strokeWidth="3" fill="none" strokeLinecap="round" />
                </svg>
              </span>.
            </h1>
            <p className="lede" style={{ margin: "44px 0 0", maxWidth: 640 }}>
              Two centuries of contact left two different geometries on the Alberta prairie — one rectilinear, one radial. Both are still legible, a few centimetres deep, when you light the surface right. This is a tool for looking.
            </p>
          </div>

          {/* sidebar metadata */}
          <div style={{ borderTop: "2px solid var(--ink)", paddingTop: 16 }}>
            <div className="mono-up" style={{ color: "var(--ink)", marginBottom: 12 }}>The instrument</div>
            <p className="body-sans" style={{ margin: "0 0 14px", color: "var(--ink-soft)" }}>
              Free, sub-metre Canadian LiDAR. A browser app to find it. A Blender pipeline to render it as a film.
            </p>
            <div style={{ display: "grid", gridTemplateColumns: "auto 1fr", gap: "6px 14px", marginTop: 14 }}>
              {[
                ["RESOLUTION", "1 m DTM · sub-m features"],
                ["SOURCE", "NRCan HRDEM REST"],
                ["SITES", "4 anchor · southern AB"],
                ["LICENSE", "OGL-Canada"],
              ].map(([k, v]) => (
                <React.Fragment key={k}>
                  <span className="mono" style={{ color: "var(--ink-mute)", fontSize: 10, letterSpacing: "0.14em" }}>{k}</span>
                  <span className="mono" style={{ color: "var(--ink)", fontSize: 11 }}>{v}</span>
                </React.Fragment>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* bottom row: hero point cloud + scroll cue */}
      <div className="wrap" style={{ position: "relative", zIndex: 2, marginTop: "8vh", display: "grid", gridTemplateColumns: "1fr auto 1fr", gap: 32, alignItems: "end" }}>
        <div className="mono" style={{ color: "var(--ink-mute)", lineHeight: 1.5 }}>
          A clerk in London could read a fur post's footprint the same way he read a ledger.
        </div>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
          <div className="mono-up" style={{ color: "var(--ink)", fontSize: 10 }}>Scroll</div>
          <div style={{ width: 1, height: 56, background: "var(--ink)", position: "relative", overflow: "hidden" }}>
            <div
              style={{
                position: "absolute",
                left: -2, width: 5, height: 16,
                background: "var(--ochre)",
                top: `${(t * 1.3) % 70 - 16}px`,
              }}
            />
          </div>
          <div className="mono" style={{ color: "var(--ink-mute)", fontSize: 10 }}>1 / 8</div>
        </div>
        <div className="mono" style={{ color: "var(--ink-mute)", lineHeight: 1.5, textAlign: "right" }}>
          A tipi ring followed wind and drainage, not a grid. Both still remember.
        </div>
      </div>
    </section>
  );
}

Object.assign(window, { ChapterNav, Hero });
