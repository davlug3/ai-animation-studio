import {
  ChevronDown,
  FileJson,
  Inbox,
  Save,
  Upload,
} from "lucide-react";
import { type FormEvent } from "react";
import {
  AUDIO_KINDS,
  CONSENT_OPTIONS,
  OUTPUT_KINDS,
  RIGHTS_STATUS_OPTIONS,
} from "../lib/data";
import type { OutputFormState, Stage } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  Field,
  SectionHeader,
} from "./ui";

export function OutputFormPanel({
  stages,
  form,
  onChange,
  onSubmit,
  onStageImport,
  saving,
  importing,
  error,
}: {
  stages: Stage[];
  form: OutputFormState;
  onChange: (patch: Partial<OutputFormState>) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onStageImport: () => void;
  saving: boolean;
  importing: boolean;
  error: string | null;
}) {
  return (
    <section
      className="section"
      id="step-output"
      aria-labelledby="step-output-title"
    >
      <SectionHeader
        id="step-output"
        step={5}
        title="Save the result you got back"
        description="Paste text or JSON, or attach a downloaded file. Every output should record its source, rights, and what still needs checking."
        aside={
          <Badge tone="warning" icon={Inbox}>
            Approval separate
          </Badge>
        }
      />

      <form className="output-form" onSubmit={onSubmit} noValidate>
        <Card>
          <div className="form-grid form-grid--three">
            <Field label="Stage" htmlFor="output-stage">
              <select
                id="output-stage"
                value={form.stage}
                onChange={(event) => onChange({ stage: event.target.value })}
              >
                {stages.map((stage) => (
                  <option key={stage.id} value={stage.id}>
                    {stage.title}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Kind" htmlFor="output-kind">
              <select
                id="output-kind"
                value={form.kind}
                onChange={(event) => onChange({ kind: event.target.value })}
              >
                {OUTPUT_KINDS.map((kind) => (
                  <option key={kind} value={kind}>
                    {kind}
                  </option>
                ))}
              </select>
            </Field>
            <Field
              label="Shot ID (optional)"
              htmlFor="output-shot"
              hint="Use the stable shot ID when this result belongs to one shot."
            >
              <input
                id="output-shot"
                type="text"
                value={form.shot}
                onChange={(event) => onChange({ shot: event.target.value })}
                placeholder="shot_01"
              />
            </Field>
          </div>

          <Field
            label="Pasted output or notes"
            htmlFor="output-content"
            hint="For shotlists, paste valid JSON with a top-level shots array, or attach a .json file."
          >
            <textarea
              id="output-content"
              value={form.content}
              onChange={(event) => onChange({ content: event.target.value })}
              placeholder="Paste a script, research, storyboard JSON, shotlist JSON, transcript, prompt, or review notes…"
              rows={6}
            />
          </Field>

          <div className="form-grid form-grid--two">
            <Field
              label="Local file path (optional)"
              htmlFor="output-path"
              hint="Allowed roots: output/, Downloads/, or this session folder. Files are copied into the session."
            >
              <input
                id="output-path"
                type="text"
                value={form.path}
                onChange={(event) => onChange({ path: event.target.value })}
                placeholder="/path/to/generated.mp4"
              />
            </Field>
            <Field
              label="Source / output URL (optional)"
              htmlFor="output-url"
              hint="Record the page you downloaded from, or the provider output URL."
            >
              <input
                id="output-url"
                type="url"
                value={form.sourceUrl}
                onChange={(event) => onChange({ sourceUrl: event.target.value })}
                placeholder="https://…"
              />
            </Field>
          </div>

          <details className="details">
            <summary>
              <ChevronDown size={15} aria-hidden="true" /> Provenance, rights, and notes
            </summary>
            <div className="details__body">
              <div className="form-grid form-grid--three">
                <Field label="App / provider" htmlFor="output-provider">
                  <input
                    id="output-provider"
                    type="text"
                    value={form.provider}
                    onChange={(event) =>
                      onChange({ provider: event.target.value })
                    }
                    placeholder="chatgpt, google-flow, runway…"
                  />
                </Field>
                <Field label="Model / version" htmlFor="output-model">
                  <input
                    id="output-model"
                    type="text"
                    value={form.model}
                    onChange={(event) => onChange({ model: event.target.value })}
                    placeholder="Model or app version"
                  />
                </Field>
                <Field label="Audio kind" htmlFor="output-audio-kind">
                  <select
                    id="output-audio-kind"
                    value={form.audioKind}
                    onChange={(event) =>
                      onChange({ audioKind: event.target.value })
                    }
                  >
                    {AUDIO_KINDS.map((kind) => (
                      <option key={kind.value} value={kind.value}>
                        {kind.label}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="Source" htmlFor="output-source">
                  <input
                    id="output-source"
                    type="text"
                    value={form.source}
                    onChange={(event) => onChange({ source: event.target.value })}
                    placeholder="Where this came from"
                  />
                </Field>
                <Field label="Rights" htmlFor="output-rights">
                  <select
                    id="output-rights"
                    value={form.rights}
                    onChange={(event) => onChange({ rights: event.target.value })}
                  >
                    {RIGHTS_STATUS_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="Consent / attribution" htmlFor="output-consent">
                  <select
                    id="output-consent"
                    value={form.consent}
                    onChange={(event) =>
                      onChange({ consent: event.target.value })
                    }
                  >
                    {CONSENT_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </Field>
              </div>
              <Field
                label="Revision / limitation notes"
                htmlFor="output-notes"
                hint="Keep visible what needs checking or changing."
              >
                <input
                  id="output-notes"
                  type="text"
                  value={form.notes}
                  onChange={(event) => onChange({ notes: event.target.value })}
                  placeholder="Example: Check product label and audio sync."
                />
              </Field>
            </div>
          </details>

          {error ? (
            <p className="form-error" role="alert">
              {error}
            </p>
          ) : null}

          <div className="output-form__actions">
            <Button
              type="submit"
              variant="primary"
              icon={Save}
              loading={saving}
            >
              Save output
            </Button>
            <Button
              variant="secondary"
              icon={FileJson}
              onClick={onStageImport}
              loading={importing}
            >
              Import structured stage output
            </Button>
            <span className="muted-copy">
              <Upload size={14} aria-hidden="true" /> A saved output stays unapproved until you accept it in step 10.
            </span>
          </div>
        </Card>
      </form>
    </section>
  );
}
