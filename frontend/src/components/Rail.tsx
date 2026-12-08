import {
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  Clock3,
  Film,
  Info,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { NEXT_ACTION_LABELS, STEPS } from "../lib/data";
import { formatDuration, pretty } from "../lib/format";
import type { AssistedDocument, NextStep } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  ProgressBar,
} from "./ui";

export function Rail({
  doc,
  next,
  onGoTo,
}: {
  doc: AssistedDocument | null;
  next: NextStep | null;
  onGoTo: (stepId: string) => void;
}) {
  if (!doc) {
    return (
      <Card className="rail-card">
        <div className="rail-heading">
          <span className="feature-icon" aria-hidden="true">
            <ClipboardList size={18} />
          </span>
          <div>
            <h2>Your workflow</h2>
            <p>Open a session to see progress and next actions.</p>
          </div>
        </div>
        <Button variant="primary" icon={ArrowRight} onClick={() => onGoTo("step-project")}>
          Start a session
        </Button>
      </Card>
    );
  }

  const session = doc.session;
  const stage = session.stages.find((item) => item.id === session.current_stage);
  const index = Math.max(0, session.stages.findIndex((item) => item.id === session.current_stage));
  const blockers = doc.evaluation.blockers || [];
  const accepted = session.outputs.filter((output) => output.approved).length;
  const actionLabel = next ? NEXT_ACTION_LABELS[next.action] || pretty(next.action) : "Review the session";
  const nextTarget =
    next?.action === "package"
      ? "step-package"
      : next?.action === "review_or_accept"
        ? "step-outputs"
        : "step-workflow";

  return (
    <div className="rail-stack">
      <Card className="rail-card rail-card--next">
        <div className="rail-heading">
          <span className="feature-icon" aria-hidden="true">
            <Sparkles size={18} />
          </span>
          <div>
            <p className="eyebrow">Next action</p>
            <h2>{actionLabel}</h2>
            <p>{stage?.title || pretty(session.current_stage)}</p>
          </div>
        </div>
        <Button
          variant="primary"
          icon={ArrowRight}
          onClick={() => onGoTo(nextTarget)}
        >
          Open next step
        </Button>
      </Card>

      <Card className="rail-card">
        <div className="rail-heading">
          <span className="feature-icon" aria-hidden="true">
            <Film size={18} />
          </span>
          <div>
            <h2>Session summary</h2>
            <p>{session.id}</p>
          </div>
        </div>

        <ProgressBar
          value={index + 1}
          max={Math.max(1, session.stages.length)}
          label={`Stage ${index + 1} of ${session.stages.length}`}
        />

        <dl className="summary-list">
          <div>
            <dt>Current stage</dt>
            <dd>{stage?.title || pretty(session.current_stage)}</dd>
          </div>
          <div>
            <dt>External app</dt>
            <dd>{pretty(session.app)}</dd>
          </div>
          <div>
            <dt>Length</dt>
            <dd>{formatDuration(session.duration_seconds)}</dd>
          </div>
          <div>
            <dt>Aspect</dt>
            <dd>{session.aspect_ratio || "not set"}</dd>
          </div>
          <div>
            <dt>Outputs</dt>
            <dd>
              {accepted} accepted / {session.outputs.length} total
            </dd>
          </div>
          <div>
            <dt>Rights</dt>
            <dd>{pretty(session.rights?.status)}</dd>
          </div>
        </dl>

        <div className="rail-badges">
          <Badge
            tone={doc.evaluation.ready_to_publish ? "success" : "warning"}
            icon={doc.evaluation.ready_to_publish ? CheckCircle2 : Clock3}
          >
            {doc.evaluation.ready_to_publish ? "Release gate pass" : "Release blocked"}
          </Badge>
          {blockers.length ? <Badge tone="danger">{blockers.length} blockers</Badge> : null}
        </div>
        {stage?.purpose ? <p className="field__hint">{stage.purpose}</p> : null}
      </Card>

      <Card className="rail-card rail-card--links">
        <div className="rail-heading">
          <span className="feature-icon" aria-hidden="true">
            <ClipboardList size={18} />
          </span>
          <div>
            <h2>Jump to</h2>
            <p>Ten numbered steps, one page.</p>
          </div>
        </div>
        <nav aria-label="Quick links">
          <ol className="rail-links">
            {STEPS.map((step) => (
              <li key={step.id}>
                <button type="button" onClick={() => onGoTo(step.id)}>
                  <span className="rail-link__number" aria-hidden="true">
                    {step.number}
                  </span>
                  <span>{step.shortTitle}</span>
                  <ArrowRight size={13} aria-hidden="true" />
                </button>
              </li>
            ))}
          </ol>
        </nav>
      </Card>

      <Card className="rail-card rail-card--guard">
        <div className="notice notice--info">
          <ShieldCheck size={16} aria-hidden="true" />
          <p>
            <strong>Human approval stays separate.</strong> This page records outputs and decisions; it does not visually inspect, listen, fact-check, or clear rights for you.
          </p>
        </div>
        <p className="field__hint">
          <Info size={14} aria-hidden="true" /> No API key is required for manual handoff.
        </p>
      </Card>
    </div>
  );
}
