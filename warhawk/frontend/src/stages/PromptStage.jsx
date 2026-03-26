export default function PromptStage({
  worldName,
  prompt,
  busy,
  onWorldNameChange,
  onPromptChange,
  onGenerate
}) {
  return (
    <section className="panel stack">
      <h1>Warhawk Engine</h1>
      <p>You direct, the engine authors.</p>
      <label className="stack">
        <span>World Name</span>
        <input className="input" value={worldName} onChange={(e) => onWorldNameChange(e.target.value)} />
      </label>
      <label className="stack">
        <span>World Prompt</span>
        <textarea className="textarea" value={prompt} onChange={(e) => onPromptChange(e.target.value)} />
      </label>
      <button className="button" disabled={busy} onClick={onGenerate}>
        {busy ? "Generating..." : "Generate World"}
      </button>
    </section>
  );
}
