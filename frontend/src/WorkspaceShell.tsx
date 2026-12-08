import type { ReactNode } from "react";
import { JobMonitor } from "./JobMonitor";

export function WorkspaceShell({ children }: { children: ReactNode }) {
  return (
    <>
      <nav className="workspace-nav" aria-label="Production workspaces">
        <strong>Reeler</strong>
        <a href="/workspace">Workspace</a>
        <a href="/studio">Studio</a>
        <a href="/pipeline">Native pipeline</a>
        <a href="/assisted" aria-current="page">Assisted production</a>
      </nav>
      <JobMonitor />
      {children}
    </>
  );
}
