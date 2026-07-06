/* global React, TopoBg, Placeholder, Reveal, SectionHead */
/* ============================================================
   Interactive Sites Map — clickable Alberta with 4 anchor sites
   ============================================================ */

const { useState: useStateM, useEffect: useEffectM, useRef: useRefM, useMemo: useMemoM } = React;

const SITES = [
  {
    id: "rmh",
    name: "Rocky Mountain House",
    geometry: "rect",
    lat: 52.3793, lon: -114.9183,
    period: "1799 – 1875",
    nation: "Niitsitapi land · HBC / NWC",
    summary: "Four overlapping fur-trade posts on the North Saskatchewan. NWC and HBC built and rebuilt rectilinear palisaded enclosures. Two stone chimneys still stand.",
    metric: "260 × 200 m palisade · 4 bastions",
    parks: "DFHD #41",
    color: "var(--ink)",
  },
  {
    id: "hsi",
    name: "Head-Smashed-In Buffalo Jump",
    geometry: "curve",
    lat: 49.7053, lon: -113.6534,
    period: "~6,000 years",
    nation: "Niitsitapi · UNESCO 158",
    summary: "A 10-metre sandstone cliff used by Niitsitapi for nearly 6,000 years. The 'structure' is the landscape itself — kilometres of curvilinear cairn drive lanes funnel bison across topography read like a tool.",
    metric: "~8 km of drive lanes · 0 right angles",
    parks: "UNESCO WHS 158",
    color: "var(--ochre-deep)",
  },
  {
    id: "maj",
    name: "Majorville Medicine Wheel",
    geometry: "radial",
    lat: 50.5852, lon: -112.4106,
    period: "~5,200 years",
    nation: "Iniskim Umaapi · Siksika",
    summary: "A 27-metre cobble circle with 28 radiating spokes around a 9-metre central cairn. Continuously used for ~5,200 years — older than Stonehenge.",
    metric: "27 m diameter · 28 spokes · 9 m cairn",
    parks: "ARHP 4665-0042",
    color: "var(--ochre-deep)",
  },
  {
    id: "suf",
    name: "Suffield NHS · tipi-ring landscape",
    geometry: "scatter",
    lat: 50.59, lon: -110.59,
    period: "millennia",
    nation: "Plains Cree · Niitsitapi",
    summary: "Alberta has more than 8,000 recorded stone-circle sites. A lone ring is a single lodge. A cluster of 200+ rings is an alliance camp. Placement tracks wind, drainage, and sightline.",
    metric: "200+ rings per cluster · ~5 m each",
    parks: "DFHD #11171",
    color: "var(--ochre-deep)",
  },
];

// Project lon/lat to a viewBox (lon -116..-110, lat 49..54)
const VB_W = 800, VB_H = 800;
function project(lat, lon) {
  return {
    x: ((lon + 116) / 6) * VB_W,
    y: ((54 - lat) / 5) * VB_H,
  };
}

function SitesMap() {
  const [active, setActive] = useStateM("rmh");
  const [hover, setHover] = useStateM(null);
  const site = SITES.find((s) => s.id === active);

  return (
    <section id="sites" style={{ padding: "120px 0 120px", position: "relative" }}>
      <div className="wrap">
        <SectionHead num="03" kicker="Chapter · The anchor sites" title="Four sites that bracket the argument" anchor="sites-head" />

        <div style={{ display: "grid", gridTemplateColumns: "1fr 380px", gap: 36, alignItems: "start" }}>
          {/* Map */}
          <Reveal>
            <div style={{ position: "relative", aspectRatio: "1 / 1", background: "var(--paper)", border: "1px solid var(--ink)", overflow: "hidden" }}>
              <MapSvg active={active} hover={hover} setActive={setActive} setHover={setHover} />
              {/* graticule labels */}
              <div className="mono" style={{ position: "absolute", top: 8, left: 12, color: "var(--ink-mute)", fontSize: 10, letterSpacing: "0.1em" }}>
                54° N
              </div>
              <div className="mono" style={{ position: "absolute", bottom: 8, left: 12, color: "var(--ink-mute)", fontSize: 10, letterSpacing: "0.1em" }}>
                49° N
              </div>
              <div className="mono" style={{ position: "absolute", bottom: 8, right: 12, color: "var(--ink-mute)", fontSize: 10, letterSpacing: "0.1em" }}>
                110° W
              </div>
              <div className="mono" style={{ position: "absolute", top: 8, right: 12, color: "var(--ink-mute)", fontSize: 10, letterSpacing: "0.1em" }}>
                ALBERTA · SOUTH
              </div>
              <div style={{ position: "absolute", bottom: 14, left: "50%", transform: "translateX(-50%)", display: "flex", alignItems: "center", gap: 8 }}>
                <div style={{ width: 60, height: 2, background: "var(--ink)" }} />
                <span className="mono" style={{ fontSize: 10, color: "var(--ink-mute)" }}>100 km</span>
              </div>
            </div>
          </Reveal>

          {/* Site list / detail panel */}
          <div style={{ display: "flex", flexDirection: "column", gap: 0, position: "sticky", top: 24 }}>
            {SITES.map((s) => (
              <button
                key={s.id}
                onMouseEnter={() => setHover(s.id)}
                onMouseLeave={() => setHover(null)}
                onClick={() => setActive(s.id)}
                style={{
                  textAlign: "left",
                  background: active === s.id ? "var(--ink)" : "transparent",
                  color: active === s.id ? "var(--paper)" : "var(--ink)",
                  border: 0,
                  borderTop: "1px solid var(--rule)",
                  padding: "14px 16px",
                  cursor: "pointer",
                  display: "grid",
                  gridTemplateColumns: "28px 1fr auto",
                  gap: 10,
                  alignItems: "center",
                  transition: "background .15s, color .15s",
                }}
              >
                <SiteGlyph kind={s.geometry} color={active === s.id ? "var(--gold)" : "var(--ochre)"} />
                <div>
                  <div className="mono" style={{ fontSize: 10, letterSpacing: "0.14em", textTransform: "uppercase", opacity: 0.6 }}>
                    {String(SITES.indexOf(s) + 1).padStart(2, "0")} · {s.period}
                  </div>
                  <div style={{ fontFamily: "var(--serif)", fontSize: 18, lineHeight: 1.15, marginTop: 2 }}>{s.name}</div>
                </div>
                <span className="mono" style={{ fontSize: 11, opacity: 0.7 }}>{active === s.id ? "●" : "○"}</span>
              </button>
            ))}
            <div style={{ borderTop: "1px solid var(--rule)", borderBottom: "1px solid var(--rule)", padding: "16px", background: "var(--bg-warm)", marginTop: 0 }}>
              <div className="mono-up" style={{ fontSize: 10, color: "var(--ochre-deep)" }}>Now showing</div>
              <div style={{ fontFamily: "var(--serif)", fontSize: 22, lineHeight: 1.15, margin: "6px 0 10px" }}>{site.name}</div>
              <div className="mono" style={{ fontSize: 11, color: "var(--ink-mute)" }}>
                {site.lat.toFixed(4)}° N · {Math.abs(site.lon).toFixed(4)}° W
              </div>
              <p className="body-sans" style={{ marginTop: 14, fontSize: 14, color: "var(--ink-soft)" }}>{site.summary}</p>
              <div style={{ marginTop: 14, display: "grid", gridTemplateColumns: "auto 1fr", gap: "6px 14px" }}>
                {[["NATION", site.nation], ["METRIC", site.metric], ["REGISTRY", site.parks]].map(([k, v]) => (
                  <React.Fragment key={k}>
                    <span className="mono" style={{ color: "var(--ink-mute)", fontSize: 10, letterSpacing: "0.14em" }}>{k}</span>
                    <span className="mono" style={{ color: "var(--ink)", fontSize: 11 }}>{v}</span>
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

function MapSvg({ active, hover, setActive, setHover }) {
  return (
    <svg viewBox={`0 0 ${VB_W} ${VB_H}`} style={{ width: "100%", height: "100%", display: "block", background: "var(--paper)" }}>
      <defs>
        <pattern id="contour-pattern" width="40" height="40" patternUnits="userSpaceOnUse">
          <path d="M 0 20 Q 10 14 20 20 T 40 20" stroke="rgba(28,24,20,0.06)" strokeWidth="0.8" fill="none" />
          <path d="M 0 30 Q 10 24 20 30 T 40 30" stroke="rgba(28,24,20,0.05)" strokeWidth="0.8" fill="none" />
          <path d="M 0 10 Q 10 4 20 10 T 40 10" stroke="rgba(28,24,20,0.05)" strokeWidth="0.8" fill="none" />
        </pattern>
      </defs>

      {/* base */}
      <rect width={VB_W} height={VB_H} fill="var(--paper)" />
      <rect width={VB_W} height={VB_H} fill="url(#contour-pattern)" />

      {/* Topographic shading — Rockies on the west */}
      <RockiesShading />

      {/* Province outline (partial, only east & south borders are straight) */}
      <ProvinceOutline />

      {/* Major rivers */}
      <Rivers />

      {/* Reference cities */}
      <City lat={51.0447} lon={-114.0719} name="Calgary" />
      <City lat={53.5461} lon={-113.4938} name="Edmonton" />
      <City lat={49.6956} lon={-112.8451} name="Lethbridge" />
      <City lat={50.0395} lon={-110.6764} name="Medicine Hat" />

      {/* Sites */}
      {SITES.map((s) => {
        const { x, y } = project(s.lat, s.lon);
        const isActive = s.id === active;
        const isHover = s.id === hover;
        return (
          <g
            key={s.id}
            transform={`translate(${x} ${y})`}
            style={{ cursor: "pointer" }}
            onClick={() => setActive(s.id)}
            onMouseEnter={() => setHover(s.id)}
            onMouseLeave={() => setHover(null)}
          >
            {/* halo */}
            {(isActive || isHover) && (
              <circle r="34" fill="none" stroke="var(--ochre)" strokeWidth="1" opacity="0.4">
                <animate attributeName="r" from="14" to="46" dur="2.2s" repeatCount="indefinite" />
                <animate attributeName="opacity" from="0.5" to="0" dur="2.2s" repeatCount="indefinite" />
              </circle>
            )}
            <circle r="18" fill="var(--paper)" stroke={isActive ? "var(--ink)" : "var(--ink-mute)"} strokeWidth={isActive ? 2 : 1} />
            <SiteGlyph kind={s.geometry} color={isActive ? "var(--ochre-deep)" : "var(--ink-soft)"} size={28} centered />
            {/* label */}
            <g transform="translate(24 -10)">
              <text fontFamily="IBM Plex Mono" fontSize="9" letterSpacing="1" fill="var(--ink-mute)">
                {String(SITES.indexOf(s) + 1).padStart(2, "0")}
              </text>
              <text y="14" fontFamily="Source Serif 4, serif" fontSize="14" fill="var(--ink)" fontWeight={isActive ? "600" : "400"}>
                {s.name}
              </text>
              <text y="28" fontFamily="IBM Plex Mono" fontSize="9" fill="var(--ink-mute)">
                {s.lat.toFixed(3)}°N · {Math.abs(s.lon).toFixed(3)}°W
              </text>
            </g>
          </g>
        );
      })}

      {/* graticule */}
      {[50, 51, 52, 53].map((lat) => {
        const y = ((54 - lat) / 5) * VB_H;
        return <line key={lat} x1="0" y1={y} x2={VB_W} y2={y} stroke="rgba(28,24,20,0.06)" strokeDasharray="2 4" />;
      })}
      {[-115, -114, -113, -112, -111].map((lon) => {
        const x = ((lon + 116) / 6) * VB_W;
        return <line key={lon} x1={x} y1="0" x2={x} y2={VB_H} stroke="rgba(28,24,20,0.06)" strokeDasharray="2 4" />;
      })}
    </svg>
  );
}

function ProvinceOutline() {
  // Rough Alberta southern outline. In our viewBox lat 49-54, lon -116 to -110:
  // east border (110W) -- straight
  // south border (49N) -- straight
  // north (54N) just edge of viewBox
  // west border (BC) - jagged following Rockies, roughly diagonal from (-114,49) up to (-119,54)
  const east = ((-110 + 116) / 6) * VB_W; // = 800
  const south = ((54 - 49) / 5) * VB_H; // = 800
  // west border points (approximated as continental divide)
  const westPts = [
    [49.00, -114.05], [49.50, -114.20], [50.00, -114.45], [50.60, -114.78],
    [51.40, -115.30], [52.20, -115.80], [53.00, -116.20], [53.60, -116.50], [54.00, -116.78],
  ];
  let d = `M ${east} 0 L ${east} ${south} L 0 ${south}`;
  // walk up west border
  for (let i = 0; i < westPts.length; i++) {
    const [la, lo] = westPts[i];
    const { x, y } = project(la, lo);
    d += ` L ${x.toFixed(1)} ${y.toFixed(1)}`;
  }
  d += " Z";
  return (
    <g>
      <path d={d} fill="rgba(255,255,255,0)" stroke="var(--ink)" strokeWidth="1.2" />
      {/* shadow inside province */}
      <path d={d} fill="rgba(184,114,42,0.03)" />
    </g>
  );
}

function RockiesShading() {
  // hatching pattern in western strip
  return (
    <g opacity="0.5">
      {Array.from({ length: 18 }).map((_, i) => {
        const y0 = i * 50;
        const x1 = 30 + Math.sin(i * 1.3) * 20;
        const x2 = 120 + Math.cos(i * 1.1) * 30;
        return (
          <path key={i}
            d={`M ${x1} ${y0} L ${x2} ${y0 + 24}`}
            stroke="var(--slate)" strokeWidth="0.8" fill="none" opacity="0.4" />
        );
      })}
      {Array.from({ length: 30 }).map((_, i) => {
        const x = 20 + (i % 6) * 22 + Math.sin(i) * 6;
        const y = 30 + Math.floor(i / 6) * 130 + Math.cos(i) * 10;
        return (
          <path key={`m${i}`}
            d={`M ${x} ${y} l 10 -16 l 10 16 z`}
            fill="var(--slate)" opacity="0.18" />
        );
      })}
    </g>
  );
}

function Rivers() {
  // North Saskatchewan (Rocky Mtn House → Edmonton)
  const nsk = [
    [52.2, -116.0], [52.4, -115.3], [52.38, -114.92], [52.6, -114.4],
    [52.8, -114.0], [53.2, -113.8], [53.55, -113.5], [53.8, -113.0],
  ].map(([la, lo]) => project(la, lo));
  // Bow River (Banff → Calgary → Bow Island)
  const bow = [
    [51.5, -116.2], [51.3, -115.8], [51.2, -115.2], [51.05, -114.07],
    [50.8, -113.2], [50.6, -112.4], [50.3, -111.5], [49.9, -110.7],
  ].map(([la, lo]) => project(la, lo));
  // Oldman / South Saskatchewan
  const old = [
    [49.55, -114.6], [49.7, -114.0], [49.7, -113.65], [49.8, -113.0],
    [50.0, -112.5], [50.0, -111.8], [50.05, -110.7],
  ].map(([la, lo]) => project(la, lo));
  const toPath = (pts) => "M " + pts.map(({ x, y }) => `${x.toFixed(1)} ${y.toFixed(1)}`).join(" L ");
  return (
    <g>
      <path d={toPath(nsk)} stroke="var(--sky)" strokeWidth="1.4" fill="none" opacity="0.7" />
      <path d={toPath(bow)} stroke="var(--sky)" strokeWidth="1.4" fill="none" opacity="0.7" />
      <path d={toPath(old)} stroke="var(--sky)" strokeWidth="1.4" fill="none" opacity="0.7" />
      <text x={project(53.7, -113.0).x + 8} y={project(53.7, -113.0).y} fontFamily="IBM Plex Mono" fontSize="9" fill="var(--sky)" fontStyle="italic">N. Sask.</text>
      <text x={project(50.5, -111.9).x} y={project(50.5, -111.9).y - 6} fontFamily="IBM Plex Mono" fontSize="9" fill="var(--sky)" fontStyle="italic">Bow</text>
      <text x={project(49.95, -111.3).x} y={project(49.95, -111.3).y + 12} fontFamily="IBM Plex Mono" fontSize="9" fill="var(--sky)" fontStyle="italic">Oldman</text>
    </g>
  );
}

function City({ lat, lon, name }) {
  const { x, y } = project(lat, lon);
  return (
    <g transform={`translate(${x} ${y})`} opacity="0.55">
      <circle r="2.5" fill="var(--ink-mute)" />
      <text x="6" y="3" fontFamily="IBM Plex Sans, sans-serif" fontSize="10" fill="var(--ink-mute)">{name}</text>
    </g>
  );
}

function SiteGlyph({ kind, color = "var(--ink)", size = 22, centered }) {
  const s = size;
  const x = centered ? -s / 2 : 0;
  const y = centered ? -s / 2 : 0;
  return (
    <svg x={x} y={y} width={s} height={s} viewBox="0 0 22 22" style={{ overflow: "visible", display: "inline-block" }}>
      {kind === "rect" && (
        <g>
          <rect x="4" y="4" width="14" height="14" stroke={color} strokeWidth="1.5" fill="none" />
          <rect x="2" y="2" width="4" height="4" fill={color} />
          <rect x="16" y="2" width="4" height="4" fill={color} />
          <rect x="2" y="16" width="4" height="4" fill={color} />
          <rect x="16" y="16" width="4" height="4" fill={color} />
        </g>
      )}
      {kind === "radial" && (
        <g>
          <circle cx="11" cy="11" r="8" stroke={color} strokeWidth="1.5" fill="none" />
          <circle cx="11" cy="11" r="1.6" fill={color} />
          {Array.from({ length: 8 }).map((_, i) => {
            const a = (i / 8) * Math.PI * 2;
            return <line key={i} x1={11 + Math.cos(a) * 3} y1={11 + Math.sin(a) * 3} x2={11 + Math.cos(a) * 8} y2={11 + Math.sin(a) * 8} stroke={color} strokeWidth="0.8" />;
          })}
        </g>
      )}
      {kind === "curve" && (
        <g fill="none" stroke={color} strokeWidth="1.5">
          <path d="M 2 16 C 6 8, 10 4, 18 2" />
          <path d="M 4 18 C 8 12, 12 8, 20 6" />
          <circle cx="18" cy="2" r="1.4" fill={color} stroke="none" />
        </g>
      )}
      {kind === "scatter" && (
        <g fill={color}>
          <circle cx="6" cy="6" r="1.6" />
          <circle cx="11" cy="4" r="1.6" />
          <circle cx="16" cy="7" r="1.6" />
          <circle cx="5" cy="12" r="1.6" />
          <circle cx="10" cy="11" r="1.6" />
          <circle cx="16" cy="13" r="1.6" />
          <circle cx="7" cy="17" r="1.6" />
          <circle cx="13" cy="17" r="1.6" />
        </g>
      )}
    </svg>
  );
}

Object.assign(window, { SitesMap });
