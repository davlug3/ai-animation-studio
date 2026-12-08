import {
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  RefreshCw,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import { NEXT_ACTION_LABELS } from "../lib/data";
import type { NextStep } from "../lib/types";
import { Badge, Button, Card, Spinner } from "./ui";

export function NextAction({
  next,
  stageTitle,
  nextStageTitle,
  onAction,
  onRefresh,
  refreshing,
  actionBusy,
}: {
  next: NextStep | null;
  stageTitle: string;
  nextStageTitle?: string;
  onAction: (action: string, next: NextStep) => void;
  onRefresh: () => void;
  refreshing: boolean;
  actionBusy: boolean;
}) {
  if (!next) {
    return (
      <Card className="next-action next-action--empty">
        <div className="next-action__top">
          <div>
            <p className="eyebrow">Next action</p>
            <h3>Select or create a session</h3>
            <p className="muted-copy">
              The next guided action will appear here once a session is open.
            </p>
          </div>
          <Badge tone="neutral" icon={ClipboardList}>
            Waiting
          </Badge>
        </div>
      </Card>
    );
  }

  const actionLabel = NEXT_ACTION_LABELS[next.action] || next.action.replaceAll("_", " ");
  const missing = next.questions?.missing_required || [];
  const isComplete = next.action === "complete";

  return (
    <Card className={`next-action ${isComplete ? "next-action--complete" : ""}`.trim()}>
      <div className="next-action__top">
        <div>
          <p className="eyebrow">Next action</p>
          <h3>{actionLabel}</h3>
          <p className="next-action__stage">
            Current stage: <strong>{stageTitle}</strong>
            {next.next_stage && nextStageTitle ? (
              <>
                {" "}
                <ArrowRight size={13} aria-hidden="true" /> next:{" "}
                <strong>{nextStageTitle}</strong>
              </>
            ) : null}
          </p>
        </div>
        <Badge tone={isComplete ? "success" : "accent"} icon={isComplete ? CheckCircle2 : Sparkles}>
          {isComplete ? "Complete" : "Recommended"}
        </Badge>
      </div>

      {next.message ? <p className="next-action__message">{next.message}</p> : null}

      {missing.length ? (
        <div className="next-action__missing">
          <span className="next-action__missing-icon" aria-hidden="true">
            <TriangleAlert size={16} />
          </span>
          <div>
            <strong>Still needed</strong>
            <ul>
              {missing.map((question) => (
                <li key={question.id}>{question.question}</li>
              ))}
            </ul>
          </div>
        </div>
      ) : null}

      {next.outputs?.length ? (
        <p className="next-action__meta">
          Waiting for acceptance:{" "}
          {next.outputs
            .map(
              (output) =>
                `${(output.id || "output").slice(0, 8)}${
                  output.shot ? ` (${output.shot})` : ""
                }`,
            )
            .join(", ")}
        </p>
      ) : null}

      {next.prompt ? (
        <p className="next-action__meta">
          A JSON input contract is available in step 3. The external AI should return the matching output envelope for import in step 5.
        </p>
      ) : null}

      <div className="next-action__actions">
        <Button
          variant="primary"
          icon={isComplete ? CheckCircle2 : ArrowRight}
          onClick={() => onAction(next.action, next)}
          disabled={isComplete}
          loading={actionBusy}
        >
          {isComplete ? "Nothing left to advance" : actionLabel}
        </Button>
        <Button
          variant="ghost"
          icon={RefreshCw}
          onClick={onRefresh}
          loading={refreshing}
        >
          Refresh guidance
        </Button>
        {actionBusy ? <Spinner label="Updating" /> : null}
      </div>
    </Card>
  );
}
