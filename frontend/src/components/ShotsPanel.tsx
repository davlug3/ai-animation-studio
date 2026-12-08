import {
  Camera,
  ClipboardList,
  Clock3,
  MapPin,
  Music2,
  Scissors,
  Sparkles,
  Wand2,
} from "lucide-react";
import { useMemo } from "react";
import type { Shot, ShotApproval } from "../lib/types";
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

function detailValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "";
  if (Array.isArray(value)) return value.filter(Boolean).join(", ");
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export function ShotsPanel({
  shots,
  loading,
  appName,
  shotApprovals,
  onOpenPrompt,
  onReviseShot,
  onRequestShotlist,
  onCopied,
  onCopyFailed,
}: {
  shots: Shot[];
  loading: boolean;
  appName: string;
  shotApprovals: Record<string, ShotApproval>;
  onOpenPrompt: (shot: string) => void;
  onReviseShot: (shot: string) => void;
  onRequestShotlist: () => void;
  onCopied: () => void;
  onCopyFailed: () => void;
}) {
  const needsShotlist = shots.length === 1 && shots[0].status === "needs_shotlist";
  const allPrompts = useMemo(
    () =>
      shots
        .filter((shot) => shot.status !== "needs_shotlist" && shot.prompt)
        .map((shot) => `## ${shot.shot} — ${shot.title || ""}\n\n${shot.prompt}`)
        .join("\n\n"),
    [shots],
  );
  const approvedCount = shots.filter(
    (shot) => shotApprovals[shot.shot]?.status === "approved",
  ).length;

  return (
    <section className="section" id="step-shots" aria-labelledby="step-shots-title">
      <SectionHeader
        id="step-shots"
        step={6}
        title="Review the shotlist"
        description="Keep stable shot IDs, copy per-shot prompts, and revise only the shots that need work. Import the shotlist as validated stage JSON in step 5 before generating shots. Accepted shots should not be silently changed."
        aside={
          <Badge tone={approvedCount ? "success" : "neutral"} icon={ClipboardList}>
            {approvedCount} of {Math.max(0, shots.length)} shots accepted
          </Badge>
        }
      />

      {loading && !shots.length ? (
        <Card>
          <div className="section-loading">
            <Spinner label="Loading shot prompts" />
          </div>
        </Card>
      ) : needsShotlist ? (
        <Card>
          <EmptyState
            icon={ClipboardList}
            title="No shotlist yet"
            action={
              <div className="button-row">
                <Button variant="primary" icon={Sparkles} onClick={onRequestShotlist}>
                  Ask for a shotlist
                </Button>
                <CopyButton
                  text={shots[0].prompt || ""}
                  label={`Copy ${appName} prompt`}
                  copiedLabel="Shotlist prompt copied"
                  onCopied={onCopied}
                  onFailed={onCopyFailed}
                />
              </div>
            }
          >
            <p>{shots[0].message}</p>
          </EmptyState>
        </Card>
      ) : shots.length ? (
        <>
          <div className="shots-toolbar">
            <p className="muted-copy">
              Prompts use <strong>{appName}</strong> and the production stage contract.
            </p>
            <CopyButton
              text={allPrompts}
              label="Copy all shot prompts"
              copiedLabel="All prompts copied"
              onCopied={onCopied}
              onFailed={onCopyFailed}
            />
          </div>
          <div className="shot-grid">
            {shots.map((shot) => {
              const detail = shot.shot_detail || {};
              const approval = shotApprovals[shot.shot];
              const isApproved = approval?.status === "approved";
              return (
                <Card key={shot.shot} className="shot-card" as="article">
                  <div className="shot-card__head">
                    <div>
                      <p className="eyebrow">Shot {shot.shot_number ?? ""}</p>
                      <h3>{shot.title || shot.shot}</h3>
                      <p className="shot-card__id">{shot.shot}</p>
                    </div>
                    <Badge tone={isApproved ? "success" : "neutral"}>
                      {isApproved ? "Accepted" : "Pending review"}
                    </Badge>
                  </div>

                  <div className="shot-meta">
                    {detailValue(detail.duration_seconds) ? (
                      <span>
                        <Clock3 size={14} aria-hidden="true" />
                        {detailValue(detail.duration_seconds)}s
                      </span>
                    ) : null}
                    {detailValue(detail.camera) ? (
                      <span>
                        <Camera size={14} aria-hidden="true" />
                        {detailValue(detail.camera)}
                      </span>
                    ) : null}
                    {detailValue(detail.location) ? (
                      <span>
                        <MapPin size={14} aria-hidden="true" />
                        {detailValue(detail.location)}
                      </span>
                    ) : null}
                    {detailValue(detail.audio) ? (
                      <span>
                        <Music2 size={14} aria-hidden="true" />
                        {detailValue(detail.audio)}
                      </span>
                    ) : null}
                  </div>

                  <div className="shot-card__body">
                    {detailValue(detail.action) ? (
                      <div>
                        <strong>Action</strong>
                        <p>{detailValue(detail.action)}</p>
                      </div>
                    ) : null}
                    {detailValue(detail.characters) ? (
                      <div>
                        <strong>Cast / subjects</strong>
                        <p>{detailValue(detail.characters)}</p>
                      </div>
                    ) : null}
                    {detailValue(detail.negative) ? (
                      <div>
                        <strong>Negative constraints</strong>
                        <p>{detailValue(detail.negative)}</p>
                      </div>
                    ) : null}
                  </div>

                  {shot.prompt ? (
                    <Details summary="Show per-shot prompt">
                      <pre className="code-block">{shot.prompt}</pre>
                    </Details>
                  ) : null}

                  <div className="shot-card__actions">
                    <CopyButton
                      text={shot.prompt || ""}
                      label="Copy shot prompt"
                      copiedLabel="Copied"
                      size="sm"
                      onCopied={onCopied}
                      onFailed={onCopyFailed}
                    />
                    <Button
                      size="sm"
                      variant="secondary"
                      icon={Wand2}
                      onClick={() => onOpenPrompt(shot.shot)}
                    >
                      Open in step 3
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      icon={Scissors}
                      onClick={() => onReviseShot(shot.shot)}
                    >
                      Revise this shot
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        </>
      ) : (
        <Card>
          <EmptyState
            icon={ClipboardList}
            title="No shots to review"
            action={
              <Button variant="primary" icon={Sparkles} onClick={onRequestShotlist}>
                Ask for a shotlist
              </Button>
            }
          >
            <p>Add a shotlist output, or ask the guide to invent one from the brief.</p>
          </EmptyState>
        </Card>
      )}
    </section>
  );
}
