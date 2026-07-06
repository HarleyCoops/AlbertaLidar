/* global React, TopoBg, Reveal, SectionHead, Coord */
/* ============================================================
   FINDINGS — First live detector run on Rocky Mountain House 2020
   Real LiDAR artifacts shipped from /detector/outputs/
   ============================================================ */

const { useState: useStateF } = React;

function Findings() {
  const [activeCand, setActiveCand] = useStateF(0);

  const candidates = [
    {
      id: "nhs",
      kind: "validation",
      title: "Validation · Rocky Mountain House NHS",
      img: "assets/nhs_zoom.png",
      lat: 52.3784, lon: -114.9189,
      verdict: "Confirms the detector resolves the known fort signature.",
      detail:
        "The 1835–75 fort outline + modern visitor centre + parking lot all light up as clean rectangles in the Local Relief Model. This is the control: known geometry, detected geometry, match.",
      chip: "Known site · confirmed",
      tone: "ochre",
    },
    {
      id: "rect-a",
      kind: "candidate",
      title: "Candidate Rect-A · cultivation rows",
      img: "assets/cand_rect_A.png",
      lat: 52.35091, lon: -114.93018,
      verdict: "Looks rectangular to the picker. Up close, it is parallel cultivation lines.",
      detail:
        "42 × 24 m, 0.39 m amplitude, bbox-fill 0.74. Picker score was high. Native-resolution crop reveals the LRM signal is a stack of long parallel rows — an agricultural windrow or field pattern. False positive, but a useful one.",
      chip: "False positive · agriculture",
      tone: "slate",
    },
    {
      id: "rect-b",
      kind: "candidate",
      title: "Candidate Rect-B · canopy artefact",
      img: "assets/cand_rect_B.png",
      lat: 52.41195, lon: -114.91614,
      verdict: "Compact mounds in a treed area — residual canopy, not bare earth.",
      detail:
        "14 × 20 m compact rectangle, 0.33 m amplitude. The DTM in this patch retains some forest canopy that the bare-earth classifier missed. The 'feature' is foliage.",
      chip: "False positive · vegetation",
      tone: "slate",
    },
    {
      id: "circ-a",
      kind: "candidate",
      title: "Candidate Circ-A · cutline + canopy",
      img: "assets/cand_circ_A.png",
      lat: 52.42053, lon: -114.93086,
      verdict: "High circularity score, but the patch is bisected by a forestry cutline.",
      detail:
        "640 m², circularity 0.84, amplitude 0.42 m. The crop shows a clear linear cutline crossing canopy mounds. Reads circular to the picker; isn't.",
      chip: "False positive · forestry",
      tone: "slate",
    },
    {
      id: "industrial",
      kind: "calibration",
      title: "Calibration · modern industrial pad",
      img: "assets/cand_industrial_false_positive.png",
      lat: 52.41973, lon: -114.91681,
      verdict: "Sharp, high-amplitude rectangle. Real — and real modern.",
      detail:
        "A clean ~40 × 12 m rectangle with metre-scale relief. Almost certainly a gas-plant or processing-facility pad. Useful as a calibration true-positive that we explicitly do not want to flag as archaeological.",
      chip: "True rectilinear · modern",
      tone: "rust",
    },
  ];

  const c = candidates[activeCand];
  const toneColor = (t) =>
    t === "ochre" ? "var(--ochre)"
    : t === "rust" ? "#a23a1f"
    : "var(--slate)";

  return (
    <section
      id="findings"
      style={{
        padding: "120px 0 120px",
        background: "var(--bg-warm)",
        borderTop: "1px solid var(--rule)",
        borderBottom: "1px solid var(--rule)",
        position: "relative",
      }}
    >
      <TopoBg tone="slate" opacity={0.04} density={18} seed={42} />
      <div className="wrap" style={{ position: "relative", zIndex: 1 }}>
        <SectionHead
          num="06"
          kicker="Chapter · First live run"
          title="What the prairie actually said"
          anchor="findings-head"
        />

        <div style={{ display: "grid", gridTemplateColumns: "1fr 420px", gap: 48, marginBottom: 48 }}>
          <p className="lede" style={{ maxWidth: 720, margin: 0 }}>
            One tile: <b>RockyMountainHouse_UTM11_2020</b>, a 63 MB bare-earth DTM at 1 m, pulled live from NRCan. The detector ran. The picker ranked 336 candidates after filtering modern buildings and density clusters. Here is the honest read.
          </p>
          <div className="mono" style={{ color: "var(--ink-mute)", fontSize: 11, lineHeight: 1.7, borderLeft: "2px solid var(--ink)", paddingLeft: 14 }}>
            TILE · dtm_1m_utm11_e_14_180.tif<br />
            CRS · EPSG:2955 (UTM 11N)<br />
            VALID · western 4.8 km strip<br />
            METHOD · LRM (σ=20 m) + Sobel + Hough-orientation + shape-fit<br />
            CANDIDATES · 336 after filter<br />
            CONFIRMED · 0 new archaeological
          </div>
        </div>

        {/* Master tile annotated */}
        <figure style={{ margin: "0 0 56px" }}>
          <div style={{ border: "1px solid var(--ink)", background: "#0e0a07", padding: 8 }}>
            <img
              src="assets/master_tile.png"
              alt="Annotated master tile showing NHS, town, and candidate locations"
              style={{ display: "block", width: "100%", height: "auto", maxHeight: "78vh", objectFit: "contain", background: "#0e0a07" }}
            />
          </div>
          <figcaption className="mono" style={{ marginTop: 10, color: "var(--ink-mute)", fontSize: 11, lineHeight: 1.6 }}>
            <b>Fig. 06A</b> · Annotated hillshade of the full tile (1 m DTM, 4× downsampled for display).
            Gold = known Rocky Mountain House NHS · Cyan = modern town · Green squares = compact rectilinear candidates · Magenta = compact circular candidate · Red = high-amplitude industrial pad used as a calibration true-positive.
            The valid bare-earth strip is the western ~4.8 km; the right side is no-data.
          </figcaption>
        </figure>

        {/* Candidate selector */}
        <div style={{ display: "grid", gridTemplateColumns: "260px 1fr", gap: 40, alignItems: "start" }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div className="mono-up" style={{ color: "var(--ink)", marginBottom: 6 }}>Pick a crop</div>
            {candidates.map((cc, i) => (
              <button
                key={cc.id}
                onClick={() => setActiveCand(i)}
                style={{
                  textAlign: "left",
                  padding: "12px 14px",
                  border: `1px solid ${activeCand === i ? "var(--ink)" : "var(--rule)"}`,
                  background: activeCand === i ? "var(--paper)" : "transparent",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  gap: 4,
                  transition: "all 120ms ease",
                }}
              >
                <span className="mono" style={{ fontSize: 10, color: toneColor(cc.tone), letterSpacing: "0.12em", textTransform: "uppercase" }}>
                  {cc.chip}
                </span>
                <span className="body-sans" style={{ fontSize: 13, color: "var(--ink)", lineHeight: 1.3 }}>
                  {cc.title.replace(/^.+? · /, "")}
                </span>
              </button>
            ))}
          </div>

          <div>
            <figure style={{ margin: 0 }}>
              <div style={{ position: "relative", border: "1px solid var(--ink)", background: "#fff" }}>
                <img
                  src={c.img}
                  alt={c.title}
                  style={{ display: "block", width: "100%", height: "auto" }}
                />
                <div style={{
                  position: "absolute", top: 10, left: 10,
                  background: "rgba(28,24,20,0.85)", color: toneColor(c.tone),
                  padding: "4px 10px", fontSize: 10, letterSpacing: "0.14em", textTransform: "uppercase",
                  fontFamily: "var(--mono)",
                }}>
                  {c.chip}
                </div>
              </div>
              <figcaption style={{ marginTop: 14 }}>
                <div style={{ display: "flex", alignItems: "baseline", gap: 16, flexWrap: "wrap", marginBottom: 10 }}>
                  <span className="display" style={{ fontSize: 22, lineHeight: 1.1 }}>{c.title}</span>
                  <Coord lat={c.lat} lon={c.lon} />
                </div>
                <p className="body-sans" style={{ margin: "0 0 8px", color: "var(--ink)", fontSize: 15 }}>
                  <b>{c.verdict}</b>
                </p>
                <p className="body-sans" style={{ margin: 0, color: "var(--ink-soft)", fontSize: 14, lineHeight: 1.55 }}>
                  {c.detail}
                </p>
              </figcaption>
            </figure>
          </div>
        </div>

        {/* Honest summary box */}
        <div
          style={{
            marginTop: 64,
            padding: "28px 32px",
            background: "var(--paper)",
            border: "1px solid var(--ink)",
            display: "grid",
            gridTemplateColumns: "220px 1fr",
            gap: 32,
          }}
        >
          <div className="mono-up" style={{ color: "var(--ink)" }}>What this run means</div>
          <div className="body-sans" style={{ color: "var(--ink-soft)", lineHeight: 1.55, fontSize: 14 }}>
            The detector mathematics work — the known NHS lights up cleanly, the modern industrial pad is correctly tagged as a high-amplitude rectangle, and the picker surfaces compact features at the right scale. This particular tile is just unusually noisy with modern overprint (town, oil &amp; gas, cultivation, treed terrain with imperfect bare-earth filtering). Surfacing an unrecorded archaeological footprint needs a less contaminated tile and a 1940s NAPL aerial overlay to rule modern provenance in or out. Both are next steps, both are tractable. The full method, parameters, and reproduction commands live in <a href="https://github.com/HarleyCoops/AlbertaLidar/tree/main/detector" style={{ color: "var(--ochre-deep)", textDecoration: "underline" }}>/detector/README.md</a>.
          </div>
        </div>
      </div>
    </section>
  );
}

Object.assign(window, { Findings });
