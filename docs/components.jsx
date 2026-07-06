/* global React */
/* ============================================================
   Shared small components for the AlbertaLidar essay
   ============================================================ */

const { useState, useEffect, useRef, useMemo } = React;

/* ---------- TopoBg: subtle contour lines as background ---------- */
function TopoBg({ tone = "ink", opacity = 0.07, density = 14, seed = 1 }) {
  const stroke = tone === "ink" ? "#1c1814" : tone === "ochre" ? "#b8722a" : "#5b5847";
  // Generate a stable set of squiggle paths
  const paths = useMemo(() => {
    const out = [];
    let s = seed * 1000;
    const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
    for (let i = 0; i < density; i++) {
      const y = (i / density) * 100 + (rnd() - 0.5) * 4;
      let d = `M -5 ${y.toFixed(2)}`;
      const segs = 16;
      for (let j = 1; j <= segs; j++) {
        const x = (j / segs) * 110 - 5;
        const yy = y + Math.sin(j * 0.7 + i * 1.2 + seed) * (2.5 + rnd() * 4) + (rnd() - 0.5) * 1.5;
        d += ` L ${x.toFixed(2)} ${yy.toFixed(2)}`;
      }
      out.push(d);
    }
    return out;
  }, [density, seed]);

  return (
    <svg className="topo-bg" viewBox="0 0 100 100" preserveAspectRatio="none" style={{ opacity }}>
      {paths.map((d, i) => (
        <path key={i} d={d} stroke={stroke} strokeWidth="0.12" fill="none" />
      ))}
    </svg>
  );
}

/* ---------- ImagePlaceholder: striped editorial placeholder ---------- */
function Placeholder({ label, ratio = "4/3", tone = "warm", caption, mono = true, style }) {
  const bg = tone === "dark" ? "#1c1814" : tone === "ochre" ? "#b8722a" : "#e3d8bc";
  const fg = tone === "dark" ? "#d4a04a" : tone === "ochre" ? "#faf6ec" : "#5b5847";
  const stripe = tone === "dark" ? "rgba(255,255,255,0.05)" : tone === "ochre" ? "rgba(255,255,255,0.08)" : "rgba(28,24,20,0.06)";
  return (
    <figure style={{ margin: 0, ...style }}>
      <div
        style={{
          position: "relative",
          aspectRatio: ratio,
          background: `repeating-linear-gradient(135deg, ${bg} 0 14px, ${stripe} 14px 15px)`,
          color: fg,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          overflow: "hidden",
          border: "1px solid var(--rule)",
        }}
      >
        <div
          style={{
            fontFamily: mono ? "var(--mono)" : "var(--sans)",
            fontSize: 11,
            letterSpacing: "0.16em",
            textTransform: "uppercase",
            background: bg,
            padding: "6px 10px",
            textAlign: "center",
            maxWidth: "80%",
            border: `1px solid ${fg === "#5b5847" ? "rgba(28,24,20,0.15)" : "rgba(255,255,255,0.2)"}`,
          }}
        >
          {label}
        </div>
      </div>
      {caption && (
        <figcaption className="mono" style={{ marginTop: 8, color: "var(--ink-mute)", fontSize: 11, letterSpacing: "0.06em" }}>
          {caption}
        </figcaption>
      )}
    </figure>
  );
}

/* ---------- Reveal: in-view animation ---------- */
function Reveal({ children, delay = 0, as: Tag = "div", ...rest }) {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(
      (entries) => entries.forEach((e) => {
        if (e.isIntersecting) {
          setTimeout(() => el.classList.add("in"), delay);
          io.unobserve(el);
        }
      }),
      { threshold: 0.14 }
    );
    io.observe(el);
    return () => io.disconnect();
  }, [delay]);
  return <Tag ref={ref} className="reveal" {...rest}>{children}</Tag>;
}

/* ---------- SectionHead: chapter + title pair ---------- */
function SectionHead({ num, kicker, title, anchor }) {
  return (
    <div className="section-head" id={anchor}>
      <div className="ch"><span>{num}</span>{kicker}</div>
      <h2 className="display">{title}</h2>
    </div>
  );
}

/* ---------- Coordinate readout ---------- */
function Coord({ lat, lon, label }) {
  const fmt = (v, pos, neg) => {
    const dir = v >= 0 ? pos : neg;
    const a = Math.abs(v);
    return `${a.toFixed(4)}° ${dir}`;
  };
  return (
    <span className="coord">
      {label && <span style={{ color: "var(--ink-mute)" }}>{label} </span>}
      <b>{fmt(lat, "N", "S")}</b> · <b>{fmt(lon, "E", "W")}</b>
    </span>
  );
}

Object.assign(window, { TopoBg, Placeholder, Reveal, SectionHead, Coord });
