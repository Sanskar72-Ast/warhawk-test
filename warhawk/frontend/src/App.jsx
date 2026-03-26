import { useEffect, useMemo, useState } from "react";
import PromptStage from "./stages/PromptStage.jsx";
import GeneratingStage from "./stages/GeneratingStage.jsx";
import PanoStage from "./stages/PanoStage.jsx";
import EditorStage from "./stages/EditorStage.jsx";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export default function App() {
  const [stage, setStage] = useState("prompt");
  const [worldName, setWorldName] = useState("Warhawk Realm");
  const [prompt, setPrompt] = useState("dark medieval kingdom, corrupt king, rebellion brewing");
  const [worldId, setWorldId] = useState("");
  const [status, setStatus] = useState({ status: "idle", message: "" });
  const [panoUrl, setPanoUrl] = useState("");
  const [caption, setCaption] = useState("");
  const [markers, setMarkers] = useState([]);
  const [selectedMarkerType, setSelectedMarkerType] = useState("npc");
  const [gameSpec, setGameSpec] = useState(null);
  const [designPrompt, setDesignPrompt] = useState("Build a story-rich action RPG with meaningful factions and one opening quest.");
  const [godotProjectPath, setGodotProjectPath] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const canBuildProject = useMemo(() => !!worldId && !!gameSpec, [worldId, gameSpec]);

  useEffect(() => {
    if (!worldId || stage !== "generating") return;

    let cancelled = false;
    const timer = setInterval(async () => {
      try {
        const data = await fetchJson(`${API_BASE}/world-status/${worldId}`);
        if (cancelled) return;
        setStatus(data);
        if (data.status === "ready") {
          const fullPanoUrl = data.pano_url?.startsWith("http")
            ? data.pano_url
            : `${API_BASE}${data.pano_url}`;
          setPanoUrl(fullPanoUrl);
          setCaption(data.caption || "");
          setStage("pano");
          clearInterval(timer);
        }
        if (data.status === "error") {
          setError(data.message || "World generation failed.");
          clearInterval(timer);
        }
      } catch (err) {
        setError(err.message);
      }
    }, 4000);

    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [worldId, stage]);

  async function fetchJson(url, options = {}) {
    const res = await fetch(url, options);
    if (!res.ok) {
      const text = await res.text();
      throw new Error(text || `Request failed: ${res.status}`);
    }
    return res.json();
  }

  async function handleGenerateWorld() {
    try {
      setBusy(true);
      setError("");
      const data = await fetchJson(`${API_BASE}/generate-world`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, world_name: worldName })
      });
      setWorldId(data.world_id);
      setStage("generating");
      setStatus({ status: "generating", message: "Queued generation..." });
      setGameSpec(null);
      setGodotProjectPath("");
      setMarkers([]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function handlePanoClick(position) {
    setMarkers((prev) => [
      ...prev,
      {
        id: `marker_${prev.length + 1}`,
        marker_type: selectedMarkerType,
        ...position
      }
    ]);
  }

  async function handleBuildGameLayer(promptOverride = "") {
    if (!worldId) return;
    try {
      setBusy(true);
      setError("");
      const data = await fetchJson(`${API_BASE}/build-game-layer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          world_id: worldId,
          user_prompt: promptOverride || designPrompt || prompt,
          pano_markers: markers
        })
      });
      setGameSpec(data.game_spec);
      setStage("editor");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleBuildGodotProject() {
    if (!canBuildProject) return;
    try {
      setBusy(true);
      setError("");
      const data = await fetchJson(`${API_BASE}/build-godot-project`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ world_id: worldId })
      });
      setGodotProjectPath(data.godot_project_path || "");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleChatCommand(command) {
    const mergedPrompt = `${designPrompt}\nUser edit: ${command}`;
    setDesignPrompt(mergedPrompt);
    await handleBuildGameLayer(mergedPrompt);
  }

  return (
    <main className="app-shell">
      {stage === "prompt" && (
        <PromptStage
          worldName={worldName}
          prompt={prompt}
          busy={busy}
          onWorldNameChange={setWorldName}
          onPromptChange={setPrompt}
          onGenerate={handleGenerateWorld}
        />
      )}

      {stage === "generating" && (
        <GeneratingStage worldId={worldId} status={status} />
      )}

      {stage === "pano" && (
        <PanoStage
          panoUrl={panoUrl}
          caption={caption}
          markers={markers}
          selectedMarkerType={selectedMarkerType}
          designPrompt={designPrompt}
          busy={busy}
          onPanoClick={handlePanoClick}
          onSelectMarkerType={setSelectedMarkerType}
          onClearMarkers={() => setMarkers([])}
          onDesignPromptChange={setDesignPrompt}
          onBuildGameLayer={handleBuildGameLayer}
        />
      )}

      {stage === "editor" && (
        <EditorStage
          worldId={worldId}
          panoUrl={panoUrl}
          markers={markers}
          gameSpec={gameSpec}
          godotProjectPath={godotProjectPath}
          busy={busy}
          onPanoClick={handlePanoClick}
          onSendChat={handleChatCommand}
          onBuildProject={handleBuildGodotProject}
          downloadUrl={`${API_BASE}/download/${worldId}`}
        />
      )}

      {error ? <section className="panel">{error}</section> : null}
    </main>
  );
}
