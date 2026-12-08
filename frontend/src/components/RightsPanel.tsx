import {
  Info,
  Save,
  ShieldCheck,
  UserCheck,
  Music2,
  Image as ImageIcon,
  FileText,
} from "lucide-react";
import { type FormEvent, useState } from "react";
import {
  CONSENT_OPTIONS,
  RIGHTS_STATUS_OPTIONS,
} from "../lib/data";
import {
  attributionLines,
  parseAttribution,
  parseThirdParty,
  pretty,
  thirdPartyLines,
} from "../lib/format";
import type { Rights } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  Field,
  SectionHeader,
} from "./ui";

type RightsForm = {
  aiDisclosure: "" | "true" | "false";
  disclosureText: string;
  voiceConsent: string;
  musicLicense: string;
  imageVideoRights: string;
  attribution: string;
  thirdParty: string;
};

function initialRights(rights: Rights): RightsForm {
  return {
    aiDisclosure:
      rights.ai_disclosure === true
        ? "true"
        : rights.ai_disclosure === false
          ? "false"
          : "",
    disclosureText: rights.disclosure_text || "",
    voiceConsent: rights.voice_consent || "pending",
    musicLicense: rights.music_license || "pending",
    imageVideoRights: rights.image_video_rights || "pending",
    attribution: attributionLines(rights.attribution),
    thirdParty: thirdPartyLines(rights.third_party),
  };
}

export function RightsPanel({
  rights,
  saving,
  onSave,
}: {
  rights: Rights;
  saving: boolean;
  onSave: (payload: Record<string, unknown>) => void;
}) {
  const [form, setForm] = useState<RightsForm>(() => initialRights(rights));

  function patch(values: Partial<RightsForm>) {
    setForm((current) => ({ ...current, ...values }));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({
      ai_disclosure:
        form.aiDisclosure === ""
          ? null
          : form.aiDisclosure === "true",
      disclosure_text: form.disclosureText,
      voice_consent: form.voiceConsent,
      music_license: form.musicLicense,
      image_video_rights: form.imageVideoRights,
      attribution: parseAttribution(form.attribution),
      third_party: parseThirdParty(form.thirdParty),
    });
  }

  const disclosureAnswered = form.aiDisclosure !== "";
  const thirdPartyCount = parseThirdParty(form.thirdParty).length;

  return (
    <section className="section" id="step-rights" aria-labelledby="step-rights-title">
      <SectionHeader
        id="step-rights"
        step={8}
        title="Record rights and disclosure"
        description="Record the facts about AI disclosure, voice consent, music, images, attribution, and third-party sources. This is a record, not an approval."
        aside={
          <Badge
            tone={disclosureAnswered ? "info" : "warning"}
            icon={ShieldCheck}
          >
            {disclosureAnswered ? "Disclosure recorded" : "Disclosure not recorded"}
          </Badge>
        }
      />

      <form className="rights-form" onSubmit={submit}>
        <Card>
          <div className="notice notice--info">
            <Info size={16} aria-hidden="true" />
            <p>
              Saving rights records metadata only. Release approval remains a separate, explicit decision in step 9.
            </p>
          </div>

          <div className="form-grid form-grid--two">
            <Field
              label="Is AI disclosure required?"
              htmlFor="aiDisclosure"
              hint="Record the decision for this piece. It can be platform- or jurisdiction-specific."
            >
              <select
                id="aiDisclosure"
                value={form.aiDisclosure}
                onChange={(event) =>
                  patch({ aiDisclosure: event.target.value as RightsForm["aiDisclosure"] })
                }
              >
                <option value="">Not recorded</option>
                <option value="true">Yes — disclose</option>
                <option value="false">No — not required</option>
              </select>
            </Field>
            <Field
              label="Disclosure text"
              htmlFor="disclosureText"
              hint="Use the exact wording you plan to publish, if any."
            >
              <input
                id="disclosureText"
                type="text"
                value={form.disclosureText}
                onChange={(event) => patch({ disclosureText: event.target.value })}
                placeholder="Example: Contains AI-generated visuals."
              />
            </Field>
          </div>

          <div className="form-grid form-grid--three">
            <Field label="Voice consent" htmlFor="voiceConsent">
              <select
                id="voiceConsent"
                value={form.voiceConsent}
                onChange={(event) => patch({ voiceConsent: event.target.value })}
              >
                {CONSENT_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Music / SFX license" htmlFor="musicLicense">
              <select
                id="musicLicense"
                value={form.musicLicense}
                onChange={(event) => patch({ musicLicense: event.target.value })}
              >
                {RIGHTS_STATUS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Images / video rights" htmlFor="imageVideoRights">
              <select
                id="imageVideoRights"
                value={form.imageVideoRights}
                onChange={(event) => patch({ imageVideoRights: event.target.value })}
              >
                {RIGHTS_STATUS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </Field>
          </div>

          <div className="form-grid form-grid--two">
            <Field
              label="Attribution lines"
              htmlFor="attribution"
              hint="One credit per line, in the exact wording you will publish."
            >
              <textarea
                id="attribution"
                value={form.attribution}
                onChange={(event) => patch({ attribution: event.target.value })}
                placeholder={"Music: Artist — Track, licensed via …\nArchive: Institution, public domain"}
                rows={4}
              />
            </Field>
            <Field
              label="Third-party sources"
              htmlFor="thirdParty"
              hint="One per line: name | license | source URL."
            >
              <textarea
                id="thirdParty"
                value={form.thirdParty}
                onChange={(event) => patch({ thirdParty: event.target.value })}
                placeholder={"Stock clip | licensed | https://…\nArchive photo | public-domain | https://…"}
                rows={4}
              />
            </Field>
          </div>

          <div className="rights-summary">
            <div>
              <span className="summary-icon" aria-hidden="true">
                <UserCheck size={17} />
              </span>
              <span>
                <strong>Voice</strong>
                <span>{pretty(form.voiceConsent)}</span>
              </span>
            </div>
            <div>
              <span className="summary-icon" aria-hidden="true">
                <Music2 size={17} />
              </span>
              <span>
                <strong>Music</strong>
                <span>{pretty(form.musicLicense)}</span>
              </span>
            </div>
            <div>
              <span className="summary-icon" aria-hidden="true">
                <ImageIcon size={17} />
              </span>
              <span>
                <strong>Visuals</strong>
                <span>{pretty(form.imageVideoRights)}</span>
              </span>
            </div>
            <div>
              <span className="summary-icon" aria-hidden="true">
                <FileText size={17} />
              </span>
              <span>
                <strong>Third-party</strong>
                <span>{thirdPartyCount} recorded</span>
              </span>
            </div>
          </div>

          <div className="form-footer">
            <p className="field__hint">
              Rights status: <strong>{pretty(rights.status)}</strong>
            </p>
            <Button type="submit" variant="primary" icon={Save} loading={saving}>
              Save rights + disclosure
            </Button>
          </div>
        </Card>
      </form>
    </section>
  );
}
