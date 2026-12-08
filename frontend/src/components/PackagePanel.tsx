import {
  CheckCircle2,
  Download,
  ExternalLink,
  Film,
  Package,
  Play,
  ShieldAlert,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import type { PackageResult } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  SectionHeader,
} from "./ui";

export function PackagePanel({
  reviewUrl,
  onAssemble,
  onPackage,
  assembling,
  packaging,
  requireRelease,
  onRequireRelease,
  packageResult,
  error,
}: {
  reviewUrl?: string | null;
  onAssemble: () => void;
  onPackage: () => void;
  assembling: boolean;
  packaging: boolean;
  requireRelease: boolean;
  onRequireRelease: (value: boolean) => void;
  packageResult: PackageResult | null;
  error: string | null;
}) {
  return (
    <section className="section" id="step-package" aria-labelledby="step-package-title">
      <SectionHeader
        id="step-package"
        step={7}
        title="Assemble, review, and package"
        description="Build a local preview from returned shot videos, inspect the actual media, then create a portable package with checksums and a release manifest."
        aside={
          <Badge tone="neutral" icon={Package}>
            Local package
          </Badge>
        }
      />

      <div className="package-grid">
        <Card className="package-card">
          <div className="package-card__head">
            <span className="feature-icon" aria-hidden="true">
              <Film size={20} />
            </span>
            <div>
              <h3>1. Build a local preview</h3>
              <p className="muted-copy">
                Concatenates local returned shot videos with FFmpeg and publishes a review page.
              </p>
            </div>
          </div>
          <div className="inline-warning">
            <TriangleAlert size={15} aria-hidden="true" />
            This is basic concatenation, not a full editorial timeline with transitions, captions, or audio mixing.
          </div>
          <div className="button-row">
            <Button
              variant="primary"
              icon={Play}
              onClick={onAssemble}
              loading={assembling}
            >
              Assemble preview
            </Button>
            {reviewUrl ? (
              <a className="btn btn--secondary" href={reviewUrl} target="_blank" rel="noreferrer">
                <ExternalLink size={17} aria-hidden="true" />
                <span>Open review page</span>
              </a>
            ) : null}
          </div>
          {!reviewUrl ? (
            <p className="field__hint">
              The review page appears after assembly. Add returned shot videos in step 5 first.
            </p>
          ) : null}
        </Card>

        <Card className="package-card">
          <div className="package-card__head">
            <span className="feature-icon" aria-hidden="true">
              <Package size={20} />
            </span>
            <div>
              <h3>2. Create a portable package</h3>
              <p className="muted-copy">
                Includes session data, artifacts, provenance, review evidence, release manifest, and checksums.
              </p>
            </div>
          </div>

          <div className="release-option">
            <div className="field">
              <label htmlFor="require-release">Packaging rule</label>
              <label className="checkbox-card" htmlFor="require-release">
                <input
                  id="require-release"
                  type="checkbox"
                  checked={requireRelease}
                  onChange={(event) => onRequireRelease(event.target.checked)}
                />
                <span>
                  <strong>Block packaging unless the release gate passes</strong>
                  <span>Recommended for anything you may publish.</span>
                </span>
              </label>
              <p className="field__hint">
                {requireRelease
                  ? "Recommended: packaging stops until the recorded release gate passes."
                  : "Packaging can proceed with blockers. The package will still show them."}
              </p>
            </div>
          </div>

          <div className="button-row">
            <Button
              variant="primary"
              icon={Package}
              onClick={onPackage}
              loading={packaging}
            >
              Create package
            </Button>
            {packageResult?.url ? (
              <a className="btn btn--secondary" href={packageResult.url} target="_blank" rel="noreferrer">
                <Download size={17} aria-hidden="true" />
                <span>Open package listing</span>
              </a>
            ) : null}
          </div>

          {error ? (
            <div className="inline-error" role="alert">
              <ShieldAlert size={16} aria-hidden="true" />
              <p>{error}</p>
            </div>
          ) : null}

          {packageResult ? (
            <div className="package-result">
              <div className="package-result__head">
                <Badge
                  tone={packageResult.ready_to_publish ? "success" : "warning"}
                  icon={packageResult.ready_to_publish ? CheckCircle2 : ShieldAlert}
                >
                  {packageResult.ready_to_publish ? "Release gate passed" : "Release blockers remain"}
                </Badge>
                <span className="muted-copy">{packageResult.release_gate}</span>
              </div>
              <p className="field__hint">
                A package is a record, not proof of visual, factual, rights, consent, audio, or quality approval.
              </p>
            </div>
          ) : (
            <p className="field__hint">
              <ShieldCheck size={14} aria-hidden="true" /> Package verification checks checksums and manifests, not whether the media is good.
            </p>
          )}
        </Card>
      </div>
    </section>
  );
}
