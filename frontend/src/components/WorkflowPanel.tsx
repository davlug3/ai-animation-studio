import {
  ArrowRight,
  Check,
  Circle,
  MessageSquare,
  PanelRight,
  Play,
  RefreshCw,
} from "lucide-react";
import {
  STAGE_STATUS_LABELS,
  STAGE_STATUS_TONE,
} from "../lib/data";
import type { MessageMode, Stage } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  ProgressBar,
  SectionHeader,
} from "./ui";

export function WorkflowPanel({
  stages,
  currentStage,
  activeStage,
  mode,
  onModeChange,
  onStageSelect,
  onAdvance,
  advancing,
  onRefresh,
  refreshing,
  children,
}: {
  stages: Stage[];
  currentStage: string;
  activeStage: string;
  mode: MessageMode;
  onModeChange: (mode: MessageMode) => void;
  onStageSelect: (id: string) => void;
  onAdvance: () => void;
  advancing: boolean;
  onRefresh: () => void;
  refreshing: boolean;
  children: React.ReactNode;
}) {
  const currentIndex = Math.max(
    0,
    stages.findIndex((stage) => stage.id === currentStage),
  );
  const progress = stages.length
    ? Math.round(((currentIndex + 1) / stages.length) * 100)
    : 0;

  return (
    <section
      className="section"
      id="step-workflow"
      aria-labelledby="step-workflow-title"
    >
      <SectionHeader
        id="step-workflow"
        step={2}
        title="Follow the guided workflow"
        description="The app tells you what is missing next. Complete the interview, then work stage by stage. Each stage uses a JSON input contract and expects a validated JSON output envelope."
        aside={
          <Badge tone="info" icon={PanelRight}>
            {progress}% of stages
          </Badge>
        }
      />

      <div className="workflow-toolbar">
        <div className="mode-selector" role="radiogroup" aria-label="Agent mode">
          <button
            type="button"
            role="radio"
            aria-checked={mode === "handoff"}
            className={`mode-option ${mode === "handoff" ? "is-active" : ""}`.trim()}
            onClick={() => onModeChange("handoff")}
          >
            <span className="mode-option__icon" aria-hidden="true">
              <Play size={17} />
            </span>
            <span>
              <strong>Manual / handoff</strong>
              <span>Copy a JSON input contract into another app. Recommended for step-by-step control.</span>
            </span>
            {mode === "handoff" ? <Check size={16} aria-hidden="true" /> : null}
          </button>
          <button
            type="button"
            role="radio"
            aria-checked={mode === "in_chat"}
            className={`mode-option ${mode === "in_chat" ? "is-active" : ""}`.trim()}
            onClick={() => onModeChange("in_chat")}
          >
            <span className="mode-option__icon" aria-hidden="true">
              <MessageSquare size={17} />
            </span>
            <span>
              <strong>ChatGPT in-chat</strong>
              <span>Use when the assistant can work in chat, but still return the same JSON output envelope.</span>
            </span>
            {mode === "in_chat" ? <Check size={16} aria-hidden="true" /> : null}
          </button>
        </div>
        <div className="workflow-toolbar__actions">
          <Button
            variant="secondary"
            icon={RefreshCw}
            onClick={onRefresh}
            loading={refreshing}
          >
            Refresh
          </Button>
          <Button
            variant="primary"
            icon={ArrowRight}
            onClick={onAdvance}
            loading={advancing}
          >
            Advance stage
          </Button>
        </div>
      </div>

      <ProgressBar
        value={currentIndex + 1}
        max={Math.max(1, stages.length)}
        label={`Stage ${currentIndex + 1} of ${stages.length}`}
      />

      <Card className="stage-rail-card">
        <div className="stage-rail-card__head">
          <div>
            <h3>Production stages</h3>
            <p className="muted-copy">
              Click a stage to open its JSON contract. The current stage drives the next action.
            </p>
          </div>
          <Badge tone="neutral" icon={Circle}>
            {stages.filter((stage) => stage.status === "accepted").length} accepted
          </Badge>
        </div>
        <div className="stage-rail" role="group" aria-label="Production stages">
          {stages.map((stage, index) => {
            const status = stage.status || "not_started";
            const isCurrent = stage.id === currentStage;
            const isActive = stage.id === activeStage;
            const tone = STAGE_STATUS_TONE[status] || "neutral";
            return (
              <button
                key={stage.id}
                type="button"
                className={`stage-chip ${isCurrent ? "is-current" : ""} ${
                  isActive ? "is-active" : ""
                }`.trim()}
                onClick={() => onStageSelect(stage.id)}
                aria-current={isActive ? "step" : undefined}
                title={stage.purpose || stage.title}
              >
                <span className="stage-chip__number" aria-hidden="true">
                  {status === "accepted" ? <Check size={13} /> : index + 1}
                </span>
                <span className="stage-chip__text">
                  <strong>{stage.title}</strong>
                  <span>{STAGE_STATUS_LABELS[status] || status.replaceAll("_", " ")}</span>
                </span>
                <Badge tone={tone}>{isCurrent ? "Current" : STAGE_STATUS_LABELS[status] || status}</Badge>
              </button>
            );
          })}
        </div>
      </Card>

      {children}
    </section>
  );
}
