export default function PanoViewer({ panoUrl, markers, onPanoClick }) {
  function handleClick(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / rect.width) * 100;
    const y = ((event.clientY - rect.top) / rect.height) * 100;
    onPanoClick({ x_percent: Number(x.toFixed(2)), y_percent: Number(y.toFixed(2)) });
  }

  return (
    <div className="viewer-wrap" onClick={handleClick} role="presentation">
      {panoUrl ? (
        <img src={panoUrl} alt="World panorama preview" />
      ) : (
        <div className="panel">No panorama yet.</div>
      )}
      {markers.map((marker) => (
        <span
          key={marker.id}
          className={`marker ${marker.marker_type}`}
          style={{ left: `${marker.x_percent}%`, top: `${marker.y_percent}%` }}
          title={`${marker.marker_type} (${marker.x_percent}%, ${marker.y_percent}%)`}
        />
      ))}
    </div>
  );
}
