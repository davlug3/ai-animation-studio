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
import type {
  ContractErrorItem,
  OutputFormState,
  Stage,
  StageValidationResult,
} from "../lib/types";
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
  onValidate,
  saving,
  importing,
  validating,
  error,
  contractErrors,
  validation,
}: {
  stages: Stage[];
  form: OutputFormState;
  onChange: (patch: Partial<OutputFormState>) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onStageImport: () => void;
  onValidate: () => void;
  saving: boolean;
  importing: boolean;
  validating: boolean;
  error: string | null;
  contractErrors: ContractErrorItem[];
  validation: StageValidationResult | null;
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
        title="Bring the result back"
        description="Import the external AI's standard JSON envelope, or attach a returned file. Every output records its source and what still needs checking."
        aside={
          <Badge tone="warning" icon={Inbox}>
            Approval separate
          </Badge>
        }
      />

      <div className="output-form">
        <Card>
          <h3>Import stage JSON</h3>
          <p className="muted-copy">
            Paste the <code>reeler.assisted.stage-output</code> envelope the
            external AI returned. It is validated against the stage schema
            before anything is saved.
          </p>

          <form
            onSubmit={(event) => {
              event.preventDefault();
              onStageImport();
            }}
            noValidate
          >
            <div className="form-grid form-grid--two">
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
              <Field
                label="JSON file path (optional)"
                htmlFor="output-json-path"
                hint="A .json file under the session, output/, or Downloads/."
              >
                <input
                  id="output-json-path"
                  type="text"
                  value={form.jsonPath}
                  onChange={(event) => onChange({ jsonPath: event.target.value })}
                  placeholder="/path/to/stage-output.json"
                />
              </Field>
            </div>

            <Field
              label="Stage output JSON"
              htmlFor="output-content"
              hint="One JSON object with contract, contract_version, stage, status, summary, and data. Markdown fences are tolerated; prose is not."
            >
              <textarea
                id="output-content"
                value={form.content}
                onChange={(event) => onChange({ content: event.target.value })}
                placeholder={'{\n  "contract": "reeler.assisted.stage-output",\n  "contract_version": 1,\n  "stage": "shotlist",\n  "status": "complete",\n  "summary": "…",\n  "data": { "shots": [] }\n}'}
                rows={8}
              />
            </Field>

            <div className="output-form__actions">
              <Button
                type="button"
                variant="secondary"
                icon={FileJson}
                onClick={onValidate}
                loading={validating}
              >
                Validate JSON
              </Button>
              <Button
                type="submit"
                variant="primary"
                icon={Inbox}
                loading={importing}
              >
                Import stage output
              </Button>
              <span className="muted-copy">
                Strict contract: invalid output is rejected and nothing is
                written.
              </span>
            </div>
          </form>

          {validation ? (
            <div className="notice notice--success">
              <p>
                <strong>Contract valid.</strong> Stage{" "}
                <code>{validation.stage}</code>, status{" "}
                <code>{validation.status}</code>
                {typeof validation.shot_count === "number"
                  ? `, ${validation.shot_count} shot(s)`
                  : ""}
                . {validation.summary}
              </p>
            </div>
          ) : null}

          {contractErrors.length ? (
            <div className="form-error" role="alert">
              <p>The contract rejected this output:</p>
              <ul>
                {contractErrors.map((item, index) => (
                  <li key={`${item.path}-${index}`}>
                    <code>{item.path}</code> [{item.code}] {item.message}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {error ? (
            <p className="form-error" role="alert">
              {error}
            </p>
          ) : null}
        </Card>

        <Card>
          <h3>Attach a returned artifact</h3>
          <p className="muted-copy">
            Local files are copied into the session and checksummed. URLs are
            recorded as unverified. This is provenance, not approval.
          </p>

          <form onSubmit={onSubmit} noValidate>
            <div className="form-grid form-grid--two">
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

            <div className="form-grid form-grid--two">
              <Field
                label="Local file path"
                htmlFor="output-path"
                hint="Allowed roots: output/, Downloads/, or this session folder."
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
                label="Source / output URL"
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
                      onChange={(event) => onChange({ consent: event.target.value })}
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

            <div className="output-form__actions">
              <Button
                type="submit"
                variant="primary"
                icon={Save}
                loading={saving}
              >
                Save artifact
              </Button>
              <span className="muted-copy">
                <Upload size={14} aria-hidden="true" /> Saved outputs stay
                unapproved until you accept them in step 10.
              </span>
            </div>
          </form>
        </Card>
      </div>
    </section>
  );
}
