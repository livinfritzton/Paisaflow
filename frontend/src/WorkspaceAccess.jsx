import { useState } from "react";
import { getWorkspaceToken } from "./api";

export default function WorkspaceAccess() {
  const [key, setKey] = useState("");
  const [message, setMessage] = useState("");

  async function copyKey() {
    try {
      await navigator.clipboard.writeText(getWorkspaceToken());
      setMessage("Workspace key copied!");
    } catch {
      setMessage("Clipboard unavailable.");
    }
  }

  function openWorkspace() {
    const token = key.trim();

    if (!/^[a-f0-9]{64}$/.test(token)) {
      setMessage("Invalid workspace key.");
      return;
    }

    if (!window.confirm("Switch workspace? Save your current key first.")) {
      return;
    }

    localStorage.setItem("paisaflow_workspace", token);
    window.location.reload();
  }

  return (
    <details style={{ padding: "12px 24px" }}>
      <summary style={{ cursor: "pointer" }}>
        Workspace Access
      </summary>

      <p>
        Access your trips on another device using your private workspace key.
      </p>

      <button onClick={copyKey}>Copy my workspace key</button>

      <p>Open an existing workspace:</p>

      <input
        type="password"
        value={key}
        onChange={e => setKey(e.target.value)}
        placeholder="Paste workspace key"
      />

      <button onClick={openWorkspace}>Open Workspace</button>

      <p>{message}</p>
      <small>Keep your workspace key private.</small>
    </details>
  );
}