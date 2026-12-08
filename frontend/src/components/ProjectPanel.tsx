import {
  ArrowRight,
  BookOpen,
  Clapperboard,
  FolderOpen,
  Package,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import {
  type ChangeEvent,
  type FormEvent,
  type RefObject,
  useState,
} from "react";
import {
  APP_BY_VALUE,
  APP_OPTIONS,
  ASPECT_OPTIONS,
  DURATION_PRESETS,
  EXAMPLE_BRIEFS,
  OUTPUT_TYPE_OPTIONS,
  STYLE_SUGGESTIONS,
  type CreateForm,
  type Suggestion,
} from "../lib/data";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  SectionHeader,
  Spinner,
} from "./ui";
import { SuggestionModal } from "./SuggestionModal";

const EXAMPLE_ICONS = {
  product: Package,
  explainer: BookOpen,
  story: Clapperboard,
};

export function ProjectPanel({
  projects,
  selectedId,
  onSelect,
  onRefresh,
  refreshing,
  loading,
  form,
  onFormChange,
  onExample,
  onCreate,
  creating,
  errors,
  promptRef,
  durationRef,
  onAnnounce,
  onOpenSettings,
}: {
  projects: string[];
  selectedId: string;
  onSelect: (id: string) => void;
  onRefresh: () => void;
  refreshing: boolean;
  loading: boolean;
  form: CreateForm;
  onFormChange: (patch: Partial<CreateForm>) => void;
  onExample: (id: string) => void;
  onCreate: (event: FormEvent<HTMLFormElement>) => void;
  creating: boolean;
  errors: { prompt?: string; duration?: string };
  promptRef: RefObject<HTMLTextAreaElement | null>;
  durationRef: RefObject<HTMLInputElement | null>;
  onAnnounce?: (
    text: string,
    kind?: "info" | "success" | "error" | "loading",
  ) => void;
  onOpenSettings?: () => void;
}) {
  const [suggestionsOpen, setSuggestionsOpen] = useState(false);
  const selectedApp = APP_BY_VALUE[form.app] || APP_OPTIONS[0];
  const promptErrorId = errors.prompt ? "newPrompt-error" : undefined;
  const durationErrorId = errors.duration ? "duration-error" : undefined;

  function handleApplySuggestion(suggestion: Suggestion) {
    const patch: Partial<CreateForm> = {};
    if (suggestion.mode === "append" && suggestion.prompt) {
      const current = form.prompt.trim();
      if (!current.toLowerCase().includes(suggestion.prompt.toLowerCase())) {
        patch.prompt = current
          ? `${current} ${suggestion.prompt}`
          : suggestion.prompt;
      }
    } else {
      if (suggestion.prompt !== undefined) patch.prompt = suggestion.prompt;
      if (suggestion.style !== undefined) patch.style = suggestion.style;
      if (suggestion.duration) patch.duration = suggestion.duration;
      if (suggestion.aspect) patch.aspect = suggestion.aspect;
      if (suggestion.outputType) patch.outputType = suggestion.outputType;
    }
    if (Object.keys(patch).length) onFormChange(patch);
    if (suggestion.mode === "append") return;
    setSuggestionsOpen(false);
    onAnnounce?.(
      `Applied “${suggestion.label}”. Review and edit before creating.`,
      "success",
    );
  }

  return (
    <section
      className="section"
      id="step-project"
      aria-labelledby="step-project-title"
    >
      <SectionHeader
        id="step-project"
        step={1}
        title="Start or open a project"
        description="Create a new assisted session, or reopen an existing one. Sessions keep JSON contracts, outputs, rights, and human approvals together."
        aside={
          <Badge tone={selectedId ? "info" : "neutral"} icon={FolderOpen}>
            {selectedId ? "Session open" : "No session"}
          </Badge>
        }
      />

      <Card className="project-picker">
        <div className="project-picker__row">
          <Field
            label="Existing session"
            htmlFor="project-select"
            hint="Sessions are stored locally under output/assisted/."
            className="grow"
          >
            <select
              id="project-select"
              value={selectedId}
              onChange={(event) => onSelect(event.target.value)}
              disabled={!projects.length || loading}
            >
              {loading ? (
                <option value="">Loading sessions…</option>
              ) : !projects.length ? (
                <option value="">No sessions yet</option>
              ) : (
                projects.map((project) => (
                  <option value={project} key={project}>
                    {project}
                  </option>
                ))
              )}
            </select>
          </Field>
          <Button
            variant="secondary"
            icon={RefreshCw}
            onClick={onRefresh}
            loading={refreshing}
          >
            Refresh list
          </Button>
        </div>
        {loading ? (
          <div className="section-loading">
            <Spinner label="Loading assisted sessions" />
          </div>
        ) : !projects.length ? (
          <EmptyState
            compact
            icon={FolderOpen}
            title="No sessions found"
            action={
              <span className="muted-copy">
                Create the first one below. A labeled local fixture is enough to try the workflow.
              </span>
            }
          >
            <p>Outputs stay local and do not become approved until you explicitly accept them.</p>
          </EmptyState>
        ) : null}
      </Card>

      <div className="section-divider" role="presentation" />

      <form className="create-form" onSubmit={onCreate} noValidate>
        <div className="create-form__intro">
          <div>
            <h3>Create a new session</h3>
            <p className="muted-copy">
              Describe the piece, pick a starting point, then refine it in the interview. Suggestions only fill editable values.
            </p>
          </div>
          <div className="create-form__intro-actions">
            <Button
              variant="secondary"
              size="sm"
              icon={Sparkles}
              onClick={() => setSuggestionsOpen(true)}
            >
              Browse suggestions
            </Button>
            <Badge tone="accent" icon={Sparkles}>
              Guided setup
            </Badge>
          </div>
        </div>

        <Field
          label="What do you want to make?"
          htmlFor="newPrompt"
          required
          error={errors.prompt}
          hint="Include the audience, goal, platform, length, tone, factual status, and anything that must not change."
        >
          <textarea
            id="newPrompt"
            ref={promptRef}
            value={form.prompt}
            onChange={(event: ChangeEvent<HTMLTextAreaElement>) =>
              onFormChange({ prompt: event.target.value })
            }
            placeholder="Example: A 20-second vertical product teaser for a reusable water bottle. Audience: busy students. Tone: upbeat and clean. No fake facts. I will provide the logo and product photo."
            aria-invalid={Boolean(errors.prompt)}
            aria-required
            aria-describedby={promptErrorId || "newPrompt-hint"}
            rows={4}
          />
        </Field>

        <div className="example-grid" aria-label="Example briefs">
          {EXAMPLE_BRIEFS.slice(0, 3).map((example) => {
            const Icon = EXAMPLE_ICONS[example.id as keyof typeof EXAMPLE_ICONS] || Sparkles;
            const active = form.prompt === example.prompt;
            return (
              <button
                key={example.id}
                type="button"
                className={`example-card ${active ? "is-active" : ""}`.trim()}
                onClick={() => onExample(example.id)}
                aria-pressed={active}
              >
                <span className="example-card__icon" aria-hidden="true">
                  <Icon size={18} />
                </span>
                <span className="example-card__text">
                  <strong>{example.label}</strong>
                  <span>{example.description}</span>
                </span>
                <ArrowRight size={16} aria-hidden="true" />
              </button>
            );
          })}
        </div>
        <div className="suggestion-inline-actions">
          <p className="field__hint">
            Pick an example to fill the form, then edit it before creating.
          </p>
          <Button
            variant="ghost"
            size="sm"
            icon={Sparkles}
            onClick={() => setSuggestionsOpen(true)}
          >
            Browse all {EXAMPLE_BRIEFS.length} briefs
          </Button>
        </div>

        <div className="form-grid form-grid--two">
          <Field
            label="External app"
            htmlFor="app"
            hint={selectedApp.description}
          >
            <select
              id="app"
              value={form.app}
              onChange={(event) => onFormChange({ app: event.target.value })}
            >
              {APP_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label} — {option.short}
                </option>
              ))}
            </select>
          </Field>

          <Field
            label="Style"
            htmlFor="style"
            hint="A few words are enough. Use the suggestions or write your own."
          >
            <input
              id="style"
              type="text"
              value={form.style}
              onChange={(event) => onFormChange({ style: event.target.value })}
              placeholder="Warm, funny, cinematic…"
              list="style-suggestions"
            />
            <datalist id="style-suggestions">
              {STYLE_SUGGESTIONS.map((style) => (
                <option key={style} value={style} />
              ))}
            </datalist>
          </Field>
        </div>

        <div className="choice-row" aria-label="Style suggestions">
          {STYLE_SUGGESTIONS.slice(0, 8).map((style) => (
            <button
              key={style}
              type="button"
              className={`choice-chip ${form.style === style ? "is-active" : ""}`.trim()}
              onClick={() => onFormChange({ style })}
              aria-pressed={form.style === style}
            >
              {style}
            </button>
          ))}
        </div>
        <div className="suggestion-inline-actions">
          <p className="field__hint">
            Showing 8 of {STYLE_SUGGESTIONS.length} styles. The full library also includes
            hooks, audiences, and constraints.
          </p>
          <Button
            variant="ghost"
            size="sm"
            icon={Sparkles}
            onClick={() => setSuggestionsOpen(true)}
          >
            More styles
          </Button>
        </div>

        <div className="form-grid form-grid--three">
          <Field
            label="Length (seconds)"
            htmlFor="duration"
            required
            error={errors.duration}
            hint="15–30s for social; 60–90s for explainers."
          >
            <input
              id="duration"
              ref={durationRef}
              type="number"
              min={1}
              max={3600}
              value={form.duration}
              onChange={(event) =>
                onFormChange({ duration: Number(event.target.value) })
              }
              aria-invalid={Boolean(errors.duration)}
              aria-required
              aria-describedby={durationErrorId || "duration-hint"}
            />
          </Field>

          <Field
            label="Aspect ratio"
            htmlFor="aspect"
            hint="Recommended: 9:16 for short-form social; 16:9 for YouTube."
          >
            <select
              id="aspect"
              value={form.aspect}
              onChange={(event) => onFormChange({ aspect: event.target.value })}
            >
              {ASPECT_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label} — {option.recommendation}
                  {option.recommended ? " (recommended)" : ""}
                </option>
              ))}
            </select>
          </Field>

          <Field
            label="Output type"
            htmlFor="outputType"
            hint="Video is the default unless you only need stills, audio, or text."
          >
            <select
              id="outputType"
              value={form.outputType}
              onChange={(event) =>
                onFormChange({ outputType: event.target.value })
              }
            >
              {OUTPUT_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label} — {option.description}
                  {option.recommended ? " (recommended)" : ""}
                </option>
              ))}
            </select>
          </Field>
        </div>

        <div className="duration-presets" role="group" aria-label="Duration suggestions">
          <span className="duration-presets__label">Quick lengths</span>
          {DURATION_PRESETS.map((preset) => (
            <button
              key={preset.value}
              type="button"
              className={`duration-chip ${form.duration === preset.value ? "is-active" : ""} ${
                preset.value === 30 ? "is-recommended" : ""
              }`.trim()}
              onClick={() => onFormChange({ duration: preset.value })}
              aria-pressed={form.duration === preset.value}
              title={preset.note}
            >
              <strong>{preset.label}</strong>
              <span>{preset.note}</span>
            </button>
          ))}
        </div>

        <div className="create-form__footer">
          <p className="field__hint">
            Recommended: ChatGPT for planning and scripts; Flow, Runway, or Veo for generation. No API key is required for manual handoff.
          </p>
          <Button
            type="submit"
            variant="primary"
            size="lg"
            icon={Sparkles}
            loading={creating}
          >
            Create new session
          </Button>
        </div>
      </form>

      <SuggestionModal
        open={suggestionsOpen}
        onClose={() => setSuggestionsOpen(false)}
        form={form}
        onApply={handleApplySuggestion}
        onOpenSettings={onOpenSettings}
        onAnnounce={onAnnounce}
      />
    </section>
  );
}
