import {
  AlertCircle,
  CheckCircle2,
  Info,
  Loader2,
  X,
} from "lucide-react";

export type StatusKind = "info" | "success" | "error" | "loading";

export interface StatusMessage {
  text: string;
  kind: StatusKind;
  id: number;
}

export function StatusBar({
  status,
  onClose,
}: {
  status: StatusMessage | null;
  onClose: () => void;
}) {
  const kind = status?.kind || "info";
  const Icon =
    kind === "success"
      ? CheckCircle2
      : kind === "error"
        ? AlertCircle
        : kind === "loading"
          ? Loader2
          : Info;
  return (
    <div className={`status-bar status-bar--${kind}`} role="status" aria-live="polite">
      <Icon className={`icon ${kind === "loading" ? "spin" : ""}`} size={16} aria-hidden="true" />
      <span>{status?.text || "Ready. Nothing is approved automatically."}</span>
      {status ? (
        <button type="button" className="status-bar__close" onClick={onClose} aria-label="Dismiss status message">
          <X size={15} aria-hidden="true" />
        </button>
      ) : null}
    </div>
  );
}
