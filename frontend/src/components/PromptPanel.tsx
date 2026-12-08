import {
  Clipboard,
  ExternalLink,
  FileJson,
  Info,
  RefreshCw,
  ScrollText,
  Wand2,
} from "lucide-react";
import { APP_OPTIONS } from "../lib/data";
import type { PromptPack, Shot, Stage } from "../lib/types";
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

export function PromptPanel({
  stages,
  stage,
  shots,
  shot,
  app,
  prompt,
  loading,
  error,
  onStageChange,
  onShotChange,
  onAppChange,
  onRefresh,
  onCopied,
  onCopyFailed,
}: {
  stages: Stage[];
  stage: string;
  shots: Shot[];
  shot: string;
  app: string;
  prompt: PromptPack | null;
  loading: boolean;
  error: string | null;
  onStageChange: (id: string) => void;
  onShotChange: (shot: string) => void;
  onAppChange: (app: string) => void;
  onRefresh: () => void;
  onCopied: () => void;
  onCopyFailed: () => void;
}) {
  const stageTitle = stages.find((item) => item.id === stage)?.title || stage;
  const appName = prompt?.app_name || APP_OPTIONS.find((item) => item.value === app)?.label || app;
  const shotIds = shots
    .map((item) => item.shot)
    .filter((value): value is string => Boolean(value));

  return (
    <section
      className="section"
      id="step-prompt"
      aria-labelledby="step-prompt-title"
    >
      <SectionHeader
        id="step-prompt"
        step={3}
        title="Copy the JSON contract for this stage"
        description={`Send this JSON to ${appName}, then import the JSON result in step 5. It contains the brief, task contract, prior context, and the exact output schema.`}
        aside={
          prompt ? (
            <Badge tone="info" icon={ScrollText}>
              {prompt.title}
            </Badge>
          ) : null
        }
      />

      <Card className="prompt-card">
        <div className="prompt-controls">
          <div className="field">
            <label htmlFor="prompt-stage">Stage</label>
            <select
              id="prompt-stage"
              value={stage}
              onChange={(event) => onStageChange(event.target.value)}
            >
              {stages.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="prompt-shot">Shot (optional)</label>
            <input
              id="prompt-shot"
              type="text"
              value={shot}
              onChange={(event) => onShotChange(event.target.value)}
              placeholder="shot_01"
              list="shot-id-options"
            />
            <datalist id="shot-id-options">
              {shotIds.map((id) => (
                <option key={id} value={id} />
              ))}
            </datalist>
          </div>
          <div className="field">
            <label htmlFor="prompt-app">External app</label>
            <select
              id="prompt-app"
              value={app}
              onChange={(event) => onAppChange(event.target.value)}
            >
              {APP_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="prompt-controls__actions">
            <Button
              variant="secondary"
              icon={RefreshCw}
              onClick={onRefresh}
              loading={loading}
            >
              Refresh contract
            </Button>
            <CopyButton
              text={prompt?.prompt || ""}
              label="Copy JSON"
              copiedLabel="JSON copied"
              variant="primary"
              onCopied={onCopied}
              onFailed={onCopyFailed}
            />
          </div>
        </div>

        {error ? (
          <EmptyState
            icon={Info}
            title="Contract unavailable"
            action={
              <Button variant="secondary" icon={RefreshCw} onClick={onRefresh}>
                Try again
              </Button>
            }
          >
            <p>{error}</p>
          </EmptyState>
        ) : loading && !prompt ? (
          <div className="prompt-loading">
            <Spinner label={`Building the ${stageTitle} contract`} />
          </div>
        ) : prompt ? (
          <>
            <div className="prompt-meta">
              <Badge tone="neutral" icon={Wand2}>
                {prompt.app_name}
              </Badge>
              <Badge tone="info" icon={FileJson}>
                JSON contract v{String(prompt.input?.contract_version ?? 1)}
              </Badge>
              <Badge tone="neutral" icon={FileJson}>
                Output: {prompt.output_contract || "Stage output"}
              </Badge>
              {prompt.shot ? (
                <Badge tone="accent">Shot: {String(prompt.shot.id || shot)}</Badge>
              ) : null}
            </div>

            <div className="prompt-summary">
              <div>
                <strong>Setup</strong>
                <p>{prompt.setup}</p>
              </div>
              <div>
                <strong>Handoff</strong>
                <p>{prompt.handoff}</p>
              </div>
            </div>

            {prompt.limitations ? (
              <p className="inline-warning">
                <Info size={15} aria-hidden="true" /> {prompt.limitations}
              </p>
            ) : null}

            <div className="prompt-output">
              <div className="prompt-output__head">
                <span>
                  <Clipboard size={16} aria-hidden="true" /> JSON input contract
                </span>
                <CopyButton
                  text={prompt.prompt}
                  label="Copy"
                  copiedLabel="Copied"
                  size="sm"
                  variant="ghost"
                  onCopied={onCopied}
                  onFailed={onCopyFailed}
                />
              </div>
              <pre>{prompt.prompt}</pre>
            </div>

            <Details summary="What the external AI must return">
              <p className="muted-copy">
                Return exactly one <code>reeler.assisted.stage-output</code> JSON object.
                Required keys: <code>contract</code>, <code>contract_version</code>,{" "}
                <code>stage</code>, <code>status</code>, <code>summary</code>,{" "}
                <code>data</code>. Use <code>status</code> = <code>complete</code>,{" "}
                <code>partial</code>, <code>needs_clarification</code>, or{" "}
                <code>blocked</code>. Do not include approval or release fields.
              </p>
              <p className="muted-copy">{prompt.output_contract || "See the contract."}</p>
              {prompt.response_schema ? (
                <pre className="code-block">
                  {JSON.stringify(prompt.response_schema, null, 2)}
                </pre>
              ) : null}
            </Details>

            {prompt.limitations ? (
              <p className="prompt-footnote">
                <ExternalLink size={14} aria-hidden="true" /> Manual handoff: this page records what you return; it does not drive the external app.
              </p>
            ) : null}
          </>
        ) : (
          <EmptyState
            icon={ScrollText}
            title="Select a session and stage"
            action={
              <Button variant="secondary" icon={RefreshCw} onClick={onRefresh}>
                Refresh contract
              </Button>
            }
          >
            <p>A complete JSON input contract will appear here after a session is open.</p>
          </EmptyState>
        )}
      </Card>
    </section>
  );
}
