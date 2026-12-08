import { Check, CircleHelp, ListChecks, Save } from "lucide-react";
import { ASPECT_OPTIONS, OUTPUT_TYPE_OPTIONS } from "../lib/data";
import { answerText } from "../lib/format";
import type { Question, QuestionsResult } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Spinner,
} from "./ui";

function optionHint(question: Question, option: string): string {
  if (question.id === "format") {
    return OUTPUT_TYPE_OPTIONS.find((item) => item.value === option)?.description || "";
  }
  if (question.id === "aspect_ratio") {
    return ASPECT_OPTIONS.find((item) => item.value === option)?.recommendation || "";
  }
  if (question.id === "factual_status") {
    if (option === "fiction") return "Invented story; no factual claim.";
    if (option === "factual") return "Claims need sources and fact checks.";
    if (option === "mixed") return "Separate sourced facts from invented material.";
  }
  return "";
}

export function QuestionsPanel({
  stageTitle,
  result,
  loading,
  error,
  drafts,
  errors,
  savingId,
  onDraftChange,
  onSave,
}: {
  stageTitle: string;
  result: QuestionsResult | null;
  loading: boolean;
  error?: string | null;
  drafts: Record<string, string>;
  errors: Record<string, string | undefined>;
  savingId: string | null;
  onDraftChange: (id: string, value: string) => void;
  onSave: (question: Question, value: string) => void;
}) {
  if (loading && !result) {
    return (
      <div className="questions-loading">
        <Spinner label="Loading interview questions" />
      </div>
    );
  }

  if (error && !result) {
    return (
      <EmptyState
        icon={CircleHelp}
        title="Could not load the interview"
        action={<span className="muted-copy">Use Refresh in the workflow toolbar to try again.</span>}
      >
        <p>{error}</p>
      </EmptyState>
    );
  }

  if (!result || !result.questions.length) {
    return (
      <EmptyState
        icon={ListChecks}
        title="This stage has no extra interview questions"
        action={<span className="muted-copy">You can continue with the JSON contract for this stage.</span>}
      >
        <p>Answering earlier stages is still useful because later contracts reuse that context.</p>
      </EmptyState>
    );
  }

  const answered = result.questions.filter(
    (question) => question.status === "answered",
  ).length;

  return (
    <div className="questions">
      <div className="questions__heading">
        <div>
          <h3>Interview for {stageTitle}</h3>
          <p className="muted-copy">
            Answers are saved into the production brief and reused by later contracts.
          </p>
        </div>
        <Badge
          tone={result.complete ? "success" : "warning"}
          icon={result.complete ? Check : CircleHelp}
        >
          {answered} of {result.questions.length} answered
        </Badge>
      </div>

      <div className="question-grid">
        {result.questions.map((question) => {
          const value = drafts[question.id] ?? answerText(question.answer);
          const error = errors[question.id];
          const hintId = `question-${question.id}-hint`;
          const errorId = `question-${question.id}-error`;
          const describedBy = error ? errorId : hintId;
          const isSaving = savingId === question.id;
          const suggestions = question.suggestions || [];

          return (
            <Card key={question.id} className={`question-card ${error ? "has-error" : ""}`.trim()}>
              <div className="question-card__top">
                <h4>
                  {question.question}
                  {question.required ? (
                    <span className="required" aria-hidden="true"> *</span>
                  ) : null}
                </h4>
                <Badge tone={question.status === "answered" ? "success" : "neutral"}>
                  {question.status === "answered"
                    ? "Saved"
                    : question.required
                      ? "Required"
                      : "Optional"}
                </Badge>
              </div>

              {question.help ? <p className="question-card__help">{question.help}</p> : null}

              {question.type === "choice" ? (
                <select
                  id={`question-${question.id}`}
                  value={value}
                  onChange={(event) =>
                    onDraftChange(question.id, event.target.value)
                  }
                  aria-invalid={Boolean(error)}
                  aria-describedby={describedBy}
                >
                  <option value="">Select an option</option>
                  {(question.options || []).map((option) => {
                    const hint = optionHint(question, option);
                    return (
                      <option key={option} value={option}>
                        {option}
                        {hint ? ` — ${hint}` : ""}
                      </option>
                    );
                  })}
                </select>
              ) : question.type === "boolean" ? (
                <select
                  id={`question-${question.id}`}
                  value={value}
                  onChange={(event) =>
                    onDraftChange(question.id, event.target.value)
                  }
                  aria-invalid={Boolean(error)}
                  aria-describedby={describedBy}
                >
                  <option value="">Select true or false</option>
                  <option value="true">True — yes</option>
                  <option value="false">False — no</option>
                </select>
              ) : (
                <input
                  id={`question-${question.id}`}
                  type={question.type === "number" ? "number" : "text"}
                  min={question.type === "number" ? 1 : undefined}
                  max={question.type === "number" ? 3600 : undefined}
                  value={value}
                  onChange={(event) =>
                    onDraftChange(question.id, event.target.value)
                  }
                  placeholder={question.example || "Type an answer"}
                  aria-invalid={Boolean(error)}
                  aria-describedby={describedBy}
                />
              )}

              {suggestions.length ? (
                <div className="choice-row choice-row--tight" aria-label="Suggestions">
                  {suggestions.map((suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      className={`choice-chip ${
                        value === suggestion ? "is-active" : ""
                      }`.trim()}
                      onClick={() => onDraftChange(question.id, suggestion)}
                      aria-pressed={value === suggestion}
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              ) : null}

              {question.example && question.type !== "text" ? (
                <p className="field__hint" id={hintId}>
                  Example: {question.example}
                </p>
              ) : question.example ? (
                <p className="field__hint" id={hintId}>
                  Example: {question.example}
                </p>
              ) : (
                <p className="field__hint" id={hintId}>
                  {question.required
                    ? "Required before this stage can advance."
                    : "Optional. Add it if it helps later contracts."}
                </p>
              )}

              {error ? (
                <p className="field__error" id={errorId}>
                  {error}
                </p>
              ) : null}

              <div className="question-card__actions">
                <Button
                  size="sm"
                  variant="secondary"
                  icon={Save}
                  loading={isSaving}
                  onClick={() => onSave(question, value)}
                >
                  {question.status === "answered" ? "Update answer" : "Save answer"}
                </Button>
                {question.status === "answered" && question.answer !== undefined ? (
                  <span className="question-card__current">
                    Current: <strong>{answerText(question.answer)}</strong>
                  </span>
                ) : null}
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
