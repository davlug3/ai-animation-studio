import {
  ArrowRight,
  Bot,
  Check,
  Library,
  Plus,
  Settings2,
  Sparkles,
} from "lucide-react";
import { useEffect, useMemo, useState, type KeyboardEvent } from "react";
import {
  getAiSuggestions,
  getSuggestionProvider,
  type AiSuggestionItem,
  type AiSuggestionsResult,
  type SuggestionProviderStatus,
} from "../lib/api";
import {
  SUGGESTION_FOCUSES,
  SUGGESTION_GROUPS,
  type CreateForm,
  type Suggestion,
  type SuggestionFocus,
} from "../lib/data";
import { Badge, Button, EmptyState, Modal, Spinner } from "./ui";

const AI_SECTION = "ai";
const TAB_IDS = [...SUGGESTION_GROUPS.map((group) => group.id), AI_SECTION];

function fromAiItem(item: AiSuggestionItem, index: number): Suggestion {
  const label =
    item.label ||
    item.prompt?.slice(0, 70) ||
    item.style ||
    item.detail?.slice(0, 70) ||
    "AI suggestion";
  return {
    id: item.id || `ai-item-${index}`,
    label,
    detail: item.detail || "",
    prompt: item.prompt || undefined,
    style: item.style || undefined,
    duration: item.duration || undefined,
    aspect: item.aspect || undefined,
    outputType: item.outputType || undefined,
    mode: item.mode || "replace",
  };
}

function describeSuggestion(item: Suggestion): string {
  if (item.mode === "append") return "Append to the brief";
  const parts: string[] = [];
  if (item.style) parts.push(item.style);
  if (item.duration) parts.push(`${item.duration}s`);
  if (item.aspect) parts.push(item.aspect);
  if (item.outputType) parts.push(item.outputType);
  return parts.length ? parts.join(" · ") : "Replace the form values";
}

export function SuggestionModal({
  open,
  onClose,
  form,
  onApply,
  onOpenSettings,
  onAnnounce,
}: {
  open: boolean;
  onClose: () => void;
  form: CreateForm;
  onApply: (suggestion: Suggestion) => void;
  onOpenSettings?: () => void;
  onAnnounce?: (
    text: string,
    kind?: "info" | "success" | "error" | "loading",
  ) => void;
}) {
  const [section, setSection] = useState<string>("briefs");
  const [query, setQuery] = useState("");
  const [aiFocus, setAiFocus] = useState<SuggestionFocus>("briefs");
  const [aiResult, setAiResult] = useState<AiSuggestionsResult | null>(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [provider, setProvider] = useState<SuggestionProviderStatus | null>(null);
  const [providerLoading, setProviderLoading] = useState(false);
  const [appliedId, setAppliedId] = useState("");

  const selectSection = (next: string) => {
    setSection(next);
    setQuery("");
    setAppliedId("");
  };

  const handleTabKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const current = Math.max(0, TAB_IDS.indexOf(section));
    let next = current;
    if (event.key === "ArrowRight") next = (current + 1) % TAB_IDS.length;
    if (event.key === "ArrowLeft") next = (current - 1 + TAB_IDS.length) % TAB_IDS.length;
    if (event.key === "Home") next = 0;
    if (event.key === "End") next = TAB_IDS.length - 1;
    const target = TAB_IDS[next];
    selectSection(target);
    requestAnimationFrame(() => {
      document.getElementById(`suggestion-tab-${target}`)?.focus();
    });
  };

  useEffect(() => {
    if (!open) return;
    setSection("briefs");
    setQuery("");
    setAiError("");
    setAppliedId("");
    setProviderLoading(true);
    let cancelled = false;
    getSuggestionProvider()
      .then((result) => {
        if (!cancelled) setProvider(result);
      })
      .catch(() => {
        if (!cancelled) setProvider(null);
      })
      .finally(() => {
        if (!cancelled) setProviderLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [open]);

  const activeGroup = SUGGESTION_GROUPS.find((group) => group.id === section);
  const aiItems = useMemo(
    () => (aiResult?.items || []).map(fromAiItem),
    [aiResult],
  );
  const filteredItems = useMemo(() => {
    if (!activeGroup) return [];
    const needle = query.trim().toLowerCase();
    if (!needle) return activeGroup.items;
    return activeGroup.items.filter((item) =>
      `${item.label} ${item.detail} ${item.style || ""}`
        .toLowerCase()
        .includes(needle),
    );
  }, [activeGroup, query]);

  const apply = (suggestion: Suggestion) => {
    onApply(suggestion);
    setAppliedId(suggestion.id);
    if (suggestion.mode === "append") {
      onAnnounce?.(`Added to the brief: ${suggestion.label}`, "success");
    }
  };

  const runAi = async () => {
    if (!form.prompt.trim()) {
      setAiError("Write a short brief first so the provider has context.");
      return;
    }
    setAiLoading(true);
    setAiError("");
    setAiResult(null);
    try {
      const result = await getAiSuggestions({
        brief: form.prompt,
        focus: aiFocus,
        style: form.style,
        duration_seconds: form.duration,
        aspect_ratio: form.aspect,
        output_type: form.outputType,
        app: form.app,
        count: 6,
      });
      setAiResult(result);
      if (!result.ok) {
        setAiError(result.message || "AI suggestions were unavailable.");
      }
    } catch (error) {
      setAiError(
        error instanceof Error ? error.message : "AI suggestions were unavailable.",
      );
    } finally {
      setAiLoading(false);
    }
  };

  const openSettings = () => {
    onClose();
    onOpenSettings?.();
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      size="lg"
      title="Suggestion library"
      description="Browse curated starting points or generate editable drafts with a configured provider. Suggestions only fill the form. They are never approval, fact-checking, rights clearance, or release readiness."
      footer={
        <div className="modal__footer-row">
          <span className="muted-copy">
            {SUGGESTION_GROUPS.reduce((total, group) => total + group.items.length, 0)} local
            suggestions + optional AI drafts
          </span>
          <Button variant="secondary" onClick={onClose}>
            Done
          </Button>
        </div>
      }
    >
      <div className="suggestion-modal">
        <div className="suggestion-tabs" role="tablist" aria-label="Suggestion sections">
          {SUGGESTION_GROUPS.map((group) => (
            <button
              key={group.id}
              id={`suggestion-tab-${group.id}`}
              type="button"
              role="tab"
              aria-selected={section === group.id}
              aria-controls={`suggestion-panel-${group.id}`}
              tabIndex={section === group.id ? 0 : -1}
              className={`suggestion-tab ${section === group.id ? "is-active" : ""}`.trim()}
              onClick={() => selectSection(group.id)}
              onKeyDown={handleTabKeyDown}
            >
              <Library size={14} aria-hidden="true" />
              {group.label}
              <span className="suggestion-tab__count">{group.items.length}</span>
            </button>
          ))}
          <button
            id={`suggestion-tab-${AI_SECTION}`}
            type="button"
            role="tab"
            aria-selected={section === AI_SECTION}
            aria-controls={`suggestion-panel-${AI_SECTION}`}
            tabIndex={section === AI_SECTION ? 0 : -1}
            className={`suggestion-tab suggestion-tab--ai ${
              section === AI_SECTION ? "is-active" : ""
            }`.trim()}
            onClick={() => selectSection(AI_SECTION)}
            onKeyDown={handleTabKeyDown}
          >
            <Bot size={14} aria-hidden="true" />
            AI drafts
            <span className="suggestion-tab__count">optional</span>
          </button>
        </div>

        {section !== AI_SECTION ? (
          <div
            className="suggestion-panel"
            id={`suggestion-panel-${section}`}
            role="tabpanel"
            aria-labelledby={`suggestion-tab-${section}`}
            tabIndex={0}
          >
            <div className="suggestion-panel__head">
              <div>
                <h3>{activeGroup?.label}</h3>
                <p className="muted-copy">{activeGroup?.description}</p>
              </div>
              <label className="suggestion-filter">
                <span className="sr-only">Filter suggestions</span>
                <input
                  type="search"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder="Filter…"
                />
              </label>
            </div>

            {filteredItems.length ? (
              <div className="suggestion-grid">
                {filteredItems.map((suggestion) => (
                  <article className="suggestion-card" key={suggestion.id}>
                    <div className="suggestion-card__head">
                      <strong>{suggestion.label}</strong>
                      {appliedId === suggestion.id ? (
                        <Badge tone="success" icon={Check}>
                          Applied
                        </Badge>
                      ) : null}
                    </div>
                    {suggestion.detail ? (
                      <p className="suggestion-card__detail">{suggestion.detail}</p>
                    ) : null}
                    <div className="suggestion-card__foot">
                      <span className="suggestion-card__meta">
                        {describeSuggestion(suggestion)}
                      </span>
                      <Button
                        size="sm"
                        variant={suggestion.mode === "append" ? "ghost" : "secondary"}
                        icon={suggestion.mode === "append" ? Plus : ArrowRight}
                        onClick={() => apply(suggestion)}
                      >
                        {suggestion.mode === "append" ? "Add" : "Use"}
                      </Button>
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <EmptyState
                compact
                icon={Sparkles}
                title="No matching suggestions"
                action={<span className="muted-copy">Clear the filter or try another section.</span>}
              >
                <p>Nothing was changed.</p>
              </EmptyState>
            )}
          </div>
        ) : (
          <div
            className="suggestion-panel suggestion-panel--ai"
            id={`suggestion-panel-${section}`}
            role="tabpanel"
            aria-labelledby={`suggestion-tab-${section}`}
            tabIndex={0}
          >
            <div className="suggestion-ai-head">
              <div>
                <h3>Optional AI drafts</h3>
                <p className="muted-copy">
                  Uses the first configured text provider from Settings. Keys stay on this
                  server. No provider is required for the manual workflow.
                </p>
              </div>
              <Badge
                tone={providerLoading ? "info" : provider?.configured ? "success" : "warning"}
                icon={provider?.configured ? Bot : Settings2}
              >
                {providerLoading
                  ? "Checking provider…"
                  : provider?.configured
                    ? `${provider.name} · ${provider.model}`
                    : "No provider configured"}
              </Badge>
            </div>

            {!providerLoading && !provider?.configured ? (
              <div className="suggestion-ai-empty">
                <p className="muted-copy">
                  Add an OpenAI, Claude, Kilo, or local Ollama key to generate drafts. The
                  local library above still works without any key.
                </p>
                {onOpenSettings ? (
                  <Button variant="secondary" icon={Settings2} onClick={openSettings}>
                    Open settings
                  </Button>
                ) : null}
              </div>
            ) : null}

            <div className="suggestion-ai-controls">
              <label className="suggestion-focus">
                <span>What should AI draft?</span>
                <select
                  value={aiFocus}
                  onChange={(event) => setAiFocus(event.target.value as SuggestionFocus)}
                >
                  {SUGGESTION_FOCUSES.map((focus) => (
                    <option key={focus.value} value={focus.value}>
                      {focus.label} — {focus.hint}
                    </option>
                  ))}
                </select>
              </label>
              <Button
                variant="primary"
                icon={Sparkles}
                loading={aiLoading}
                onClick={runAi}
                disabled={!form.prompt.trim() || providerLoading || Boolean(provider && !provider.configured)}
              >
                Generate drafts
              </Button>
            </div>

            {!form.prompt.trim() ? (
              <p className="field__hint">
                Add a rough idea to “What do you want to make?” first. AI uses that brief
                as context.
              </p>
            ) : null}

            {aiLoading ? (
              <div className="suggestion-ai-loading">
                <Spinner label="Asking the configured provider for drafts" />
                <p className="muted-copy">
                  This can take a few seconds. Nothing is saved until you apply a suggestion
                  and create the session.
                </p>
              </div>
            ) : null}

            {aiError ? (
              <div className="suggestion-ai-error" role="alert">
                <strong>AI drafts unavailable</strong>
                <p>{aiError}</p>
                {aiResult?.code === "no_provider" && onOpenSettings ? (
                  <Button variant="ghost" size="sm" icon={Settings2} onClick={openSettings}>
                    Open settings
                  </Button>
                ) : null}
              </div>
            ) : null}

            {aiResult?.warnings?.length ? (
              <p className="suggestion-ai-note">{aiResult.warnings.join(" ")}</p>
            ) : null}

            {aiItems.length ? (
              <div className="suggestion-grid">
                {aiItems.map((suggestion) => (
                  <article className="suggestion-card" key={suggestion.id}>
                    <div className="suggestion-card__head">
                      <strong>{suggestion.label}</strong>
                      {appliedId === suggestion.id ? (
                        <Badge tone="success" icon={Check}>
                          Applied
                        </Badge>
                      ) : null}
                    </div>
                    {suggestion.detail ? (
                      <p className="suggestion-card__detail">{suggestion.detail}</p>
                    ) : null}
                    <div className="suggestion-card__foot">
                      <span className="suggestion-card__meta">
                        {describeSuggestion(suggestion)}
                      </span>
                      <Button
                        size="sm"
                        variant={suggestion.mode === "append" ? "ghost" : "secondary"}
                        icon={suggestion.mode === "append" ? Plus : ArrowRight}
                        onClick={() => apply(suggestion)}
                      >
                        {suggestion.mode === "append" ? "Add" : "Use"}
                      </Button>
                    </div>
                  </article>
                ))}
              </div>
            ) : null}

            <p className="suggestion-ai-note">
              AI drafts can be wrong or generic. Review every field before creating a
              session. A provider response is not visual, factual, rights, audio, or release
              approval.
            </p>
          </div>
        )}
      </div>
    </Modal>
  );
}
