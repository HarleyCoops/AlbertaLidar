/* global React, Reveal, Coord */
/* ============================================================
   LiveSignature — real LiDAR side-by-side, evidence after the synthetic
   ============================================================ */

function LiveSignature() {
  const tiles = [
    {
      kind: "rect",
      img: "assets/nhs_zoom.png",
      title: "Rocky Mountain House NHS",
      lat: 52.3784, lon: -114.9189,
      caption:
        "1 m DTM cropped at native resolution. Multi-azimuth hillshade (left), Local Relief Model ±0.5 m (centre), contour overlay (right). The preserved 1835–75 fort outline + modern visitor centre read as clean rectangles in every panel — the rectilinear signature, on real ground, at the centre of the canonical HBC fort site.",
      source: "NRCan HRDEM · RockyMountainHouse_UTM11_2020 · OGL-Canada",
      tone: "ochre",
    },
    {
      kind: "radial",
      img: "assets/majorville_wheel.png",
      title: "Majorville · Iniskim Umaapi",
      lat: 50.5852, lon: -112.4106,
      caption:
        "1 m DTM, same triptych. A 27 m radial cobble feature on the hilltop above the Bow River, in continuous ceremonial use for ~5,200 years. The LRM lights up the raised central cairn and the surrounding circular bench; the contour overlay shows the rotation-symmetric form. No cardinal alignment — the geometry is conversational with the landform.",
      source: "NRCan HRDEM · Siksika_First_Nation 2017 · OGL-Canada",
      tone: "slate",
    },
  ];

  return (
    <section
      id="live-signature"
      style={{
        padding: "100px 0 120px",
        background: "var(--bg)",
        borderBottom: "1px solid var(--rule)",
        position: "relative",
      }}
    >
      <div className="wrap">
        <div style={{ display: "grid", gridTemplateColumns: "180px 1fr", gap: 32, alignItems: "baseline", marginBottom: 40 }}>
          <div className="mono-up" style={{ color: "var(--ink)" }}>04 · Evidence</div>
          <div>
            <h3 className="display" style={{ margin: 0, fontSize: "clamp(36px, 5vw, 64px)", lineHeight: 1.05 }}>
              The same hypothesis, on <em style={{ color: "var(--ochre-deep)" }}>real</em> ground.
            </h3>
            <p className="lede" style={{ margin: "18px 0 0", maxWidth: 760 }}>
              The two tiles above were synthetic. The two below are not. Both are 1 m bare-earth LiDAR from the open Canadian HRDEM, cropped at native resolution around the canonical site for each worldview.
            </p>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 32 }}>
          {tiles.map((t) => (
            <figure key={t.kind} style={{ margin: 0 }}>
              <div style={{ border: "1px solid var(--ink)", background: "#0e0a07", padding: 6 }}>
                <img
                  src={t.img}
                  alt={t.title}
                  style={{ display: "block", width: "100%", height: "auto" }}
                />
              </div>
              <figcaption style={{ marginTop: 14 }}>
                <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", flexWrap: "wrap", gap: 12, marginBottom: 6 }}>
                  <span className="display" style={{ fontSize: 22, lineHeight: 1.1 }}>{t.title}</span>
                  <Coord lat={t.lat} lon={t.lon} />
                </div>
                <p className="body-sans" style={{ margin: "0 0 10px", color: "var(--ink-soft)", fontSize: 14, lineHeight: 1.55 }}>
                  {t.caption}
                </p>
                <div className="mono" style={{ color: "var(--ink-mute)", fontSize: 10, letterSpacing: "0.08em" }}>
                  {t.source}
                </div>
              </figcaption>
            </figure>
          ))}
        </div>

        <div style={{ marginTop: 48, padding: "20px 24px", border: "1px solid var(--rule)", background: "var(--paper)" }}>
          <p className="body-sans" style={{ margin: 0, color: "var(--ink-soft)", fontSize: 14, lineHeight: 1.55 }}>
            <span className="mono-up" style={{ color: "var(--ink)" }}>Read:</span>{" "}
            Same instrument, same sun angle, same scale. One ground records a worldview built on enclosure; the other records a worldview built on radial conversation with the sky and the herd. Both are sub-metre, both are 200+ years old, both are still legible. That's the thesis, expressed in pixels.
          </p>
        </div>
      </div>
    </section>
  );
}

Object.assign(window, { LiveSignature });
