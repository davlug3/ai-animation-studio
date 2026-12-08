import {
  Check,
  CheckCircle2,
  ClipboardCheck,
  LockKeyhole,
  Save,
  ShieldAlert,
  TriangleAlert,
} from "lucide-react";
import { useState } from "react";
import { APPROVAL_ITEMS } from "../lib/data";
import { formatDate, pretty } from "../lib/format";
import type { Approvals, Evaluation } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  Field,
  SectionHeader,
} from "./ui";

export function ApprovalsPanel({
  approvals,
  evaluation,
  reviewer,
  note,
  onReviewerChange,
  onNoteChange,
  onSave,
  saving,
  onRefresh,
  refreshing,
}: {
  approvals: Approvals;
  evaluation: Evaluation;
  reviewer: string;
  note: string;
  onReviewerChange: (value: string) => void;
  onNoteChange: (value: string) => void;
  onSave: (values: Record<string, boolean>) => void;
  saving: boolean;
  onRefresh: () => void;
  refreshing: boolean;
}) {
  const [draft, setDraft] = useState<Approvals>({});
  const approvedCount = APPROVAL_ITEMS.filter(
    (item) => approvals[item.key] || draft[item.key],
  ).length;
  const ready = Boolean(evaluation.ready_to_publish);
  const blockers = evaluation.blockers || [];
  const releaseChecks = evaluation.release_checks || {};

  function submit() {
    const values: Record<string, boolean> = {};
    for (const item of APPROVAL_ITEMS) {
      values[item.key] = Boolean(approvals[item.key] || draft[item.key]);
    }
    onSave(values);
  }

  return (
    <section className="section" id="step-approvals" aria-labelledby="step-approvals-title">
      <SectionHeader
        id="step-approvals"
        step={9}
        title="Record human approvals"
        description="Only check what you actually reviewed. Approval is a human decision and does not prove facts, rights ownership, consent, or quality."
        aside={
          <Badge
            tone={ready ? "success" : "warning"}
            icon={ready ? CheckCircle2 : ShieldAlert}
          >
            {ready ? "Release gate passed" : "Release gate blocked"}
          </Badge>
        }
      />

      <Card className="approvals-card">
        <div className="release-banner">
          <div>
            <p className="eyebrow">Release gate</p>
            <h3>{ready ? "Recorded checks pass" : "Not ready to release"}</h3>
            <p className="muted-copy">
              {ready
                ? "The gate passes on recorded outputs and human approvals. It does not independently verify the media."
                : "Resolve the blockers below, then record the checks you actually completed."}{" "}
              A contract-valid import is recorded evidence, not an approval.
            </p>
          </div>
          <Badge tone={ready ? "success" : "danger"} icon={ready ? CheckCircle2 : LockKeyhole}>
            {String(evaluation.release_gate || "blocked")}
          </Badge>
        </div>

        <div className="form-grid form-grid--two">
          <Field
            label="Reviewer name"
            htmlFor="reviewer"
            hint="Recorded on approvals and the release manifest."
          >
            <input
              id="reviewer"
              type="text"
              value={reviewer}
              onChange={(event) => onReviewerChange(event.target.value)}
              placeholder="Your name"
            />
          </Field>
          <Field
            label="Approval note"
            htmlFor="approvalNote"
            hint="What did you actually review? This is saved in history."
          >
            <input
              id="approvalNote"
              type="text"
              value={note}
              onChange={(event) => onNoteChange(event.target.value)}
              placeholder="Example: Checked final cut on phone and desktop; captions and audio reviewed."
            />
          </Field>
        </div>

        <div className="approval-grid" role="group" aria-label="Human approvals">
          {APPROVAL_ITEMS.map((item) => {
            const recorded = Boolean(approvals[item.key]);
            const checked = Boolean(recorded || draft[item.key]);
            return (
              <label
                key={item.key}
                className={`approval-item ${recorded ? "is-recorded" : ""} ${
                  checked ? "is-checked" : ""
                }`.trim()}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  disabled={recorded}
                  onChange={(event) =>
                    setDraft((current) => ({
                      ...current,
                      [item.key]: event.target.checked,
                    }))
                  }
                />
                <span className="approval-item__check" aria-hidden="true">
                  {checked ? <Check size={14} /> : null}
                </span>
                <span className="approval-item__text">
                  <strong>{item.label}</strong>
                  <span>{item.description}</span>
                </span>
                {recorded ? <Badge tone="success">Recorded</Badge> : null}
              </label>
            );
          })}
        </div>

        <div className="approval-progress">
          <div>
            <strong>{approvedCount} of {APPROVAL_ITEMS.length}</strong> approval checks recorded
            {evaluation.reviewer ? (
              <span className="muted-copy"> • Reviewer: {evaluation.reviewer}</span>
            ) : null}
          </div>
          <div className="button-row">
            <Button variant="ghost" onClick={onRefresh} loading={refreshing}>
              Refresh checks
            </Button>
            <Button
              variant="primary"
              icon={Save}
              onClick={submit}
              loading={saving}
            >
              Save approvals
            </Button>
          </div>
        </div>

        {blockers.length ? (
          <div className="blocker-box">
            <div className="blocker-box__head">
              <TriangleAlert size={16} aria-hidden="true" />
              <strong>Release blockers</strong>
            </div>
            <ul>
              {blockers.map((blocker) => (
                <li key={blocker}>{blocker}</li>
              ))}
            </ul>
          </div>
        ) : (
          <div className="notice notice--success">
            <CheckCircle2 size={16} aria-hidden="true" />
            <p>No recorded release blockers. This does not replace your own review.</p>
          </div>
        )}

        <details className="details">
          <summary>
            <ClipboardCheck size={15} aria-hidden="true" /> Show evaluation details
          </summary>
          <div className="details__body">
            <div className="evaluation-grid">
              <div>
                <strong>Release checks</strong>
                <pre className="code-block">{JSON.stringify(releaseChecks, null, 2)}</pre>
              </div>
              <div>
                <strong>Recorded approvals</strong>
                <ul className="plain-list">
                  {APPROVAL_ITEMS.map((item) => (
                    <li key={item.key}>
                      {item.label}: <strong>{approvals[item.key] ? "approved" : "pending"}</strong>
                    </li>
                  ))}
                </ul>
                <p className="field__hint">
                  Last review: {formatDate(evaluation.session?.reviewed_at ?? null)}
                </p>
              </div>
            </div>
            <p className="field__hint">
              Visual: {pretty(evaluation.visual_approval)} • Factual: {pretty(evaluation.factual_approval)} • Rights: {pretty(evaluation.rights_approval)}
            </p>
          </div>
        </details>
      </Card>
    </section>
  );
}
