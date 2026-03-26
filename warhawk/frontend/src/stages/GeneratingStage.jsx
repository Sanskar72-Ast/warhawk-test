export default function GeneratingStage({ worldId, status }) {
  return (
    <section className="panel stack">
      <h2>Generating World</h2>
      <p>World ID: {worldId}</p>
      <p>Status: {status?.status || "generating"}</p>
      <p>{status?.message || "Waiting for World Labs..."}</p>
    </section>
  );
}
