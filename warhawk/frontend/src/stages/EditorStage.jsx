import ChatSidebar from "../components/ChatSidebar.jsx";
import PanoViewer from "../components/PanoViewer.jsx";
import WorldModelInspector from "../components/WorldModelInspector.jsx";

export default function EditorStage({
  worldId,
  panoUrl,
  markers,
  gameSpec,
  godotProjectPath,
  busy,
  onPanoClick,
  onSendChat,
  onBuildProject,
  downloadUrl
}) {
  return (
    <section className="editor-grid">
      <div className="stack">
        <section className="panel stack">
          <h2>Editor Stage</h2>
          <p>World ID: {worldId}</p>
          <PanoViewer panoUrl={panoUrl} markers={markers} onPanoClick={onPanoClick} />
          <div className="row">
            <button className="button" disabled={busy} onClick={onBuildProject}>
              {busy ? "Building..." : "Build Godot Project"}
            </button>
            {godotProjectPath ? (
              <a className="button" href={downloadUrl}>
                Download Project Zip
              </a>
            ) : null}
          </div>
          {godotProjectPath ? <p>Project Path: {godotProjectPath}</p> : null}
        </section>
        <WorldModelInspector gameSpec={gameSpec} />
      </div>
      <ChatSidebar onSend={onSendChat} />
    </section>
  );
}
