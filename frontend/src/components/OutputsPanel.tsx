import {
  Check,
  CheckCircle2,
  ExternalLink,
  FileText,
  Image as ImageIcon,
  Inbox,
  Music2,
  RefreshCw,
  Scissors,
  Video,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { formatBytes, formatDate, pretty } from "../lib/format";
import type { Output, Stage } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  CopyButton,
  Details,
  EmptyState,
  SectionHeader,
  Spinner,
} from "./ui";

function OutputMedia({ output }: { output: Output }) {
  if (!output.url) return null;
  if (output.kind === "video") {
    return (
      <video
        className="output-media"
        controls
        preload="metadata"
        playsInline
        src={output.url}
      >
        Your browser cannot play this video.
      </video>
    );
  }
  if (output.kind === "image") {
    return (
      <img
        className="output-media output-media--image"
        src={output.url}
        alt={`Returned ${output.stage || "assisted"} output`}
        loading="lazy"
      />
    );
  }
  if (output.kind === "audio") {
    return <audio className="output-media output-media--audio" controls preload="metadata" src={output.url} />;
  }
  return (
    <a className="output-file-link" href={output.url} target="_blank" rel="noreferrer">
      <FileText size={16} aria-hidden="true" />
      Open returned file
      <ExternalLink size={14} aria-hidden="true" />
    </a>
  );
}

function OutputIcon({ kind }: { kind?: string }) {
  if (kind === "video") return <Video size={17} aria-hidden="true" />;
  if (kind === "image") return <ImageIcon size={17} aria-hidden="true" />;
  if (kind === "audio") return <Music2 size={17} aria-hidden="true" />;
  return <FileText size={17} aria-hidden="true" />;
}

export function OutputsPanel({
  outputs,
  stages,
  loading,
  reviewer,
  busyId,
  onApprove,
  onRefresh,
  refreshing,
  onCopied,
  onCopyFailed,
}: {
  outputs: Output[];
  stages: Stage[];
  loading: boolean;
  reviewer: string;
  busyId: string | null;
  onApprove: (outputId: string, reject: boolean) => void;
  onRefresh: () => void;
  refreshing: boolean;
  onCopied: () => void;
  onCopyFailed: () => void;
}) {
  const [filter, setFilter] = useState("all");
  const stageTitles = useMemo(() => {
    const map = new Map<string, string>();
    for (const stage of stages) map.set(stage.id, stage.title);
    return map;
  }, [stages]);

  const visible = useMemo(() => {
    const rows = [...outputs].sort((a, b) => (b.created || 0) - (a.created || 0));
    return filter === "all" ? rows : rows.filter((output) => output.stage === filter);
  }, [outputs, filter]);

  const stageOptions = useMemo(
    () => Array.from(new Set(outputs.map((output) => output.stage).filter(Boolean))) as string[],
    [outputs],
  );

  useEffect(() => {
    if (filter !== "all" && !stageOptions.includes(filter)) setFilter("all");
  }, [filter, stageOptions]);

  return (
    <section className="section" id="step-outputs" aria-labelledby="step-outputs-title">
      <SectionHeader
        id="step-outputs"
        step={10}
        title="Review saved outputs"
        description="Everything returned by the external app appears here with contract status, source, rights, provenance, and human approval. Contract-valid is not the same as approved."
        aside={
          <Badge tone={outputs.length ? "info" : "neutral"} icon={Inbox}>
            {outputs.length} outputs
          </Badge>
        }
      />

      <div className="outputs-toolbar">
        <div className="field field--inline">
          <label htmlFor="output-filter">Filter by stage</label>
          <select id="output-filter" value={filter} onChange={(event) => setFilter(event.target.value)}>
            <option value="all">All stages</option>
            {stageOptions.map((id) => (
              <option key={id} value={id}>
                {stageTitles.get(id) || pretty(id)}
              </option>
            ))}
          </select>
        </div>
        <div className="outputs-toolbar__actions">
          <p className="muted-copy">
            Reviewer: <strong>{reviewer || "not set"}</strong>
          </p>
          <Button variant="secondary" icon={RefreshCw} onClick={onRefresh} loading={refreshing}>
            Refresh outputs
          </Button>
        </div>
      </div>

      <p className="muted-copy outputs-legend">
        <strong>Contract valid</strong> = imported against the stage schema.{" "}
        <strong>Legacy</strong> = saved before contracts. <strong>Artifact</strong> = a file or
        URL with no stage JSON. None of these are approvals.
      </p>

      {loading && !outputs.length ? (
        <Card>
          <div className="section-loading">
            <Spinner label="Loading outputs" />
          </div>
        </Card>
      ) : visible.length ? (
        <div className="output-grid">
          {visible.map((output) => {
            const accepted = Boolean(output.approved);
            const stageTitle = stageTitles.get(output.stage || "") || pretty(output.stage);
            return (
              <Card key={output.id} className={`output-card ${accepted ? "is-accepted" : ""}`.trim()} as="article">
                <div className="output-card__head">
                  <div className="output-title">
                    <span className="output-title__icon" aria-hidden="true">
                      <OutputIcon kind={output.kind} />
                    </span>
                    <div>
                      <h3>{stageTitle}</h3>
                      <p>
                        {output.shot ? `${output.shot} • ` : ""}
                        {output.kind || "output"} • ID {output.id.slice(0, 8)}
                      </p>
                    </div>
                  </div>
                  <div className="output-card__badges">
                    {output.contract_status === "valid" ? (
                      <Badge tone="info">Contract valid</Badge>
                    ) : output.contract_status === "legacy" ? (
                      <Badge tone="neutral">Legacy</Badge>
                    ) : null}
                    <Badge tone={accepted ? "success" : "warning"} icon={accepted ? CheckCircle2 : undefined}>
                      {accepted ? "Accepted" : "Pending acceptance"}
                    </Badge>
                  </div>
                </div>

                <OutputMedia output={output} />

                {output.notes ? <p className="output-notes">{output.notes}</p> : null}

                {output.content ? (
                  <Details summary={`Show returned ${pretty(output.kind || "text")}`}>
                    <pre className="code-block output-content">{output.content}</pre>
                  </Details>
                ) : null}

                <div className="output-meta">
                  <span><strong>Created</strong> {formatDate(output.created)}</span>
                  <span><strong>Source</strong> {output.source || "not recorded"}</span>
                  <span><strong>Provider</strong> {output.provider || "not recorded"}</span>
                  <span><strong>Model</strong> {output.model || "not recorded"}</span>
                  <span><strong>Rights</strong> {pretty(output.rights)}</span>
                  <span><strong>Consent</strong> {pretty(output.consent)}</span>
                  {output.bytes ? <span><strong>Size</strong> {formatBytes(output.bytes)}</span> : null}
                  {output.sha256 ? (
                    <span className="output-hash" title={output.sha256}>
                      <strong>SHA-256</strong> {output.sha256.slice(0, 16)}…
                    </span>
                  ) : null}
                </div>

                <div className="output-card__actions">
                  <Button
                    size="sm"
                    variant={accepted ? "secondary" : "primary"}
                    icon={Check}
                    loading={busyId === output.id}
                    onClick={() => onApprove(output.id, false)}
                  >
                    {accepted ? "Re-confirm acceptance" : "Accept output"}
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    icon={Scissors}
                    loading={busyId === output.id}
                    onClick={() => onApprove(output.id, true)}
                  >
                    Reject / needs revision
                  </Button>
                  {output.content ? (
                    <CopyButton
                      text={output.content}
                      label="Copy"
                      copiedLabel="Copied"
                      size="sm"
                      variant="ghost"
                      onCopied={onCopied}
                      onFailed={onCopyFailed}
                    />
                  ) : null}
                </div>
              </Card>
            );
          })}
        </div>
      ) : (
        <Card>
          <EmptyState
            icon={Inbox}
            title={outputs.length ? "No outputs match this filter" : "No outputs yet"}
            action={
              outputs.length ? (
                <Button variant="secondary" onClick={() => setFilter("all")}>
                  Show all outputs
                </Button>
              ) : (
                <span className="muted-copy">Add the first returned result in step 5.</span>
              )
            }
          >
            <p>
              Accepted outputs still need visual, audio, factual, rights, and release review in the real world.
            </p>
          </EmptyState>
        </Card>
      )}
    </section>
  );
}
