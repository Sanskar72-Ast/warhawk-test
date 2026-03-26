import MarkerSystem from "../components/MarkerSystem.jsx";
import PanoViewer from "../components/PanoViewer.jsx";

export default function PanoStage({
  panoUrl,
  caption,
  markers,
  selectedMarkerType,
  designPrompt,
  busy,
  onPanoClick,
  onSelectMarkerType,
  onClearMarkers,
  onDesignPromptChange,
  onBuildGameLayer
}) {
  return (
    <section className="panel stack">
      <h2>Panorama & Markers</h2>
      <p>{caption}</p>
      <PanoViewer panoUrl={panoUrl} markers={markers} onPanoClick={onPanoClick} />
      <MarkerSystem
        selectedMarkerType={selectedMarkerType}
        markersCount={markers.length}
        onSelectMarkerType={onSelectMarkerType}
        onClear={onClearMarkers}
      />
      <label className="stack">
        <span>Game Layer Direction</span>
        <textarea
          className="textarea"
          value={designPrompt}
          onChange={(e) => onDesignPromptChange(e.target.value)}
        />
      </label>
      <button className="button" disabled={busy} onClick={() => onBuildGameLayer()}>
        {busy ? "Designing..." : "Build Game Layer"}
      </button>
    </section>
  );
}
