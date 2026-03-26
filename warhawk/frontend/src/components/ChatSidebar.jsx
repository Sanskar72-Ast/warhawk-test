import { useState } from "react";

export default function ChatSidebar({ onSend }) {
  const [message, setMessage] = useState("");

  async function handleSend() {
    const clean = message.trim();
    if (!clean) return;
    setMessage("");
    await onSend(clean);
  }

  return (
    <aside className="panel stack">
      <h3>Warhawk Chat</h3>
      <p>Add enemies, quests, items, or story edits in natural language.</p>
      <textarea
        className="textarea"
        placeholder="Add a hidden rebel quartermaster near the eastern gate..."
        value={message}
        onChange={(e) => setMessage(e.target.value)}
      />
      <button className="button" onClick={handleSend}>
        Send
      </button>
    </aside>
  );
}
