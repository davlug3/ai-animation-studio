import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import ProductionWorkspace from "./ProductionWorkspace";
import { WorkspaceShell } from "./WorkspaceShell";
import "./styles.css";

const root = document.getElementById("root");
if (!root) throw new Error("Missing #root element");

createRoot(root).render(
  <StrictMode>
    {["/","/workspace","/workspace/"].includes(window.location.pathname) ? <ProductionWorkspace /> : <WorkspaceShell><App /></WorkspaceShell>}
  </StrictMode>,
);
