import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App.jsx";
import WorkspaceAccess from "./WorkspaceAccess.jsx";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <WorkspaceAccess />
    <App />
  </StrictMode>
);