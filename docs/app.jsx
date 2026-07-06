/* global React, ReactDOM */
/* global ChapterNav, Hero, Thesis, Signature, LiveSignature, SitesMap, Viewer, Pipeline, Findings, Roadmap, Respect, Footer */

const chapters = [
  { anchor: "hero", label: "Opening" },
  { anchor: "thesis-head", label: "Thesis" },
  { anchor: "sites-head", label: "Anchor sites" },
  { anchor: "signature-head", label: "The signature" },
  { anchor: "live-signature", label: "Evidence" },
  { anchor: "viewer", label: "The renderer" },
  { anchor: "pipeline-head", label: "Pipeline" },
  { anchor: "findings-head", label: "First run" },
  { anchor: "roadmap-head", label: "Roadmap" },
  { anchor: "respect", label: "Respect" },
];

function App() {
  return (
    <React.Fragment>
      <ChapterNav chapters={chapters} />
      <div style={{ marginLeft: 220 }} className="main-stage">
        <Hero />
        <Thesis />
        <SitesMap />
        <Signature />
        <LiveSignature />
        <Viewer />
        <Pipeline />
        <Findings />
        <Roadmap />
        <Respect />
        <Footer />
      </div>
    </React.Fragment>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
