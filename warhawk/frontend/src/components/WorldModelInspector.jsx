export default function WorldModelInspector({ gameSpec }) {
  return (
    <section className="panel stack">
      <h3>World Model Inspector</h3>
      <pre style={{ margin: 0, overflowX: "auto", whiteSpace: "pre-wrap" }}>
        {gameSpec ? JSON.stringify(gameSpec, null, 2) : "No game spec yet."}
      </pre>
    </section>
  );
}
