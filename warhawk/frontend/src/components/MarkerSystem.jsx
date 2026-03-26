const MARKER_TYPES = ["npc", "boss", "player_spawn", "item"];

export default function MarkerSystem({
  selectedMarkerType,
  markersCount,
  onSelectMarkerType,
  onClear
}) {
  return (
    <div className="panel stack">
      <div className="row">
        {MARKER_TYPES.map((type) => (
          <button
            key={type}
            className="button"
            style={{
              borderColor: selectedMarkerType === type ? "rgba(130, 193, 255, 0.95)" : undefined
            }}
            onClick={() => onSelectMarkerType(type)}
          >
            {type}
          </button>
        ))}
      </div>
      <div className="row">
        <span>Total markers: {markersCount}</span>
        <button className="button" onClick={onClear}>
          Clear
        </button>
      </div>
    </div>
  );
}
