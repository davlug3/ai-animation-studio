import {
  Key,
  Loader2,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Trash2,
} from "lucide-react";
import {
  type ChangeEvent,
  type FormEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import {
  deleteSettingsKey,
  getSettingsKeys,
  setSettingsKey,
  testSettingsKey,
} from "../lib/api";
import {
  Badge,
  Button,
  Card,
  Field,
  Modal,
  Spinner,
} from "./ui";

type ProviderKey = {
  provider: string;
  name: string;
  hasKey: boolean;
  maskedKey: string;
  baseUrl: string;
  auth: string;
  models: string[];
};

export function SettingsPanel({
  open,
  onClose,
  onAnnounce,
}: {
  open: boolean;
  onClose: () => void;
  onAnnounce?: (text: string, kind?: "info" | "success" | "error" | "loading") => void;
}) {
  const [providers, setProviders] = useState<ProviderKey[]>([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState<string | null>(null);
  const [testing, setTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<Record<string, unknown> | null>(
    null,
  );
  const [errors, setErrors] = useState<Record<string, string>>({});
  const draftsRef = useRef<Record<string, { key: string; baseUrl: string }>>({});

  const loadKeys = useCallback(async () => {
    setLoading(true);
    setErrors({});
    try {
      const result = await getSettingsKeys();
      const list: ProviderKey[] = (result.order || []).map((pid) => {
        const p = result.providers[pid];
        return {
          provider: pid,
          name: p.name,
          hasKey: p.hasKey,
          maskedKey: p.maskedKey,
          baseUrl: p.baseUrl,
          auth: p.auth,
          models: p.models,
        };
      });
      setProviders(list);
      list.forEach((p) => {
        if (!draftsRef.current[p.provider]) {
          draftsRef.current[p.provider] = { key: "", baseUrl: p.baseUrl };
        }
      });
    } catch (error) {
      setErrors({ _api: error instanceof Error ? error.message : "Failed to load keys" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) loadKeys();
  }, [open, loadKeys]);

  const handleKeyChange = (provider: string, value: string) => {
    draftsRef.current[provider] = {
      ...draftsRef.current[provider],
      key: value,
    };
    setErrors((current) => { const next = { ...current }; delete next[provider]; return next; });
  };

  const handleBaseUrlChange = (provider: string, value: string) => {
    draftsRef.current[provider] = {
      ...draftsRef.current[provider],
      baseUrl: value,
    };
  };

  const handleSaveKey = async (provider: string) => {
    const draft = draftsRef.current[provider];
    if (!draft) return;
    if (!draft.key.trim()) {
      setErrors((current) => ({ ...current, [provider]: "API key is required" }));
      return;
    }
    setSaving(provider);
    try {
      await setSettingsKey({
        provider,
        key: draft.key.trim(),
        base_url: draft.baseUrl.trim() || undefined,
      });
      setErrors((current) => { const next = { ...current }; delete next[provider]; return next; });
      onAnnounce?.(`API key saved for ${provider}.`, "success");
      await loadKeys();
    } catch (error) {
      setErrors((current) => ({
        ...current,
        [provider]:
          error instanceof Error ? error.message : "Failed to save key",
      }));
    } finally {
      setSaving(null);
    }
  };

  const handleDeleteKey = async (provider: string) => {
    if (!window.confirm(`Remove the stored API key for ${provider}?`)) return;
    setSaving(provider);
    try {
      await deleteSettingsKey(provider);
      draftsRef.current[provider] = { key: "", baseUrl: "" };
      onAnnounce?.(`API key removed for ${provider}.`, "success");
      await loadKeys();
    } catch (error) {
      setErrors((current) => ({
        ...current,
        [provider]:
          error instanceof Error ? error.message : "Failed to remove key",
      }));
    } finally {
      setSaving(null);
    }
  };

  const handleTestKey = async (provider: string) => {
    const draft = draftsRef.current[provider];
    const providerMeta = providers.find((entry) => entry.provider === provider);
    const needsDraftKey = providerMeta?.auth !== "none" && !providerMeta?.hasKey;
    if (!draft || (needsDraftKey && !draft.key.trim())) {
      setErrors((current) => ({
        ...current,
        [provider]: needsDraftKey
          ? "Enter an API key before testing"
          : "Provider is not ready",
      }));
      return;
    }
    setTesting(provider);
    setTestResult(null);
    try {
      const result = await testSettingsKey({
        provider,
        model:
          providerMeta?.models[0] ||
          (provider === "ollama" ? "llama3.2" : ""),
        base_url: draft.baseUrl.trim() || undefined,
      });
      setTestResult(result);
      if (result.ok) {
        onAnnounce?.(`Connection test passed for ${provider}.`, "success");
      } else {
        onAnnounce?.(`Connection test failed for ${provider}.`, "error");
      }
    } catch (error) {
      setTestResult({ ok: false, error: error instanceof Error ? error.message : "Test failed" });
      onAnnounce?.(`Connection test failed for ${provider}.`, "error");
    } finally {
      setTesting(null);
    }
  };

  if (!open) return null;

  return (
    <Modal
      open={open}
      onClose={onClose}
      size="lg"
      title="API Keys & Provider Settings"
      description="Store API keys for AI providers locally. Keys stay on this server, are sent only to the provider you configure, and are never committed to git. Masked values are shown in the UI."
    >
      <div className="settings-panel" id="step-settings">
        <div className="settings-panel__status">
          <Badge tone={loading ? "info" : "neutral"} icon={Sliders}>
            Local-first settings
          </Badge>
          <span className="muted-copy">
            Optional providers only. The manual assisted workflow works without any key.
          </span>
        </div>

      <Card className="card--notice">
        <p className="muted-copy">
          <ShieldAlert size={14} aria-hidden="true" />{" "}
          Keys are stored in a local, gitignored file ({"output/secrets.json"}) and read only by this loopback server. They are excluded from packages and never sent to any third party except the provider you configure.
        </p>
      </Card>

      {loading ? (
        <Card>
          <div className="section-loading"><Spinner label="Loading provider settings" /></div>
        </Card>
      ) : (
        <div className="settings-grid">
          {providers.map((provider) => {
            const draft = draftsRef.current[provider.provider] || {
              key: "",
              baseUrl: provider.baseUrl,
            };
            const error = errors[provider.provider];
            const test = testResult;
            const testForProvider =
              test && (test as { provider?: string }).provider === provider.provider
                ? test
                : null;
            return (
              <Card key={provider.provider} className="settings-card">
                <div className="settings-card__head">
                  <div>
                    <h3>{provider.name}</h3>
                    <p className="muted-copy">{provider.auth === "none" ? "Local, no key required" : "API key required"}</p>
                  </div>
                  <Badge
                    tone={provider.hasKey ? "success" : "warning"}
                    icon={provider.hasKey ? ShieldCheck : ShieldAlert}
                  >
                    {provider.hasKey ? "Configured" : "Not configured"}
                  </Badge>
                </div>

                {provider.auth !== "none" && (
                  <>
                    <Field
                      label="API key"
                      htmlFor={`key-${provider.provider}`}
                      required
                      error={error}
                      hint="Paste your provider API key. Only the last 4 characters are shown after saving."
                    >
                      <input
                        id={`key-${provider.provider}`}
                        type={draft.key ? "password" : "text"}
                        value={draft.key}
                        onChange={(event) => handleKeyChange(provider.provider, event.target.value)}
                        placeholder={`sk-… or your ${provider.name} key`}
                      />
                      {provider.maskedKey && (
                        <p className="field__hint">Stored: {provider.maskedKey}</p>
                      )}
                    </Field>

                    <Field
                      label="Base URL"
                      htmlFor={`baseurl-${provider.provider}`}
                      hint="Override the provider API endpoint (optional)."
                    >
                      <input
                        id={`baseurl-${provider.provider}`}
                        type="url"
                        value={draft.baseUrl}
                        onChange={(event) => handleBaseUrlChange(provider.provider, event.target.value)}
                        placeholder={provider.baseUrl}
                      />
                    </Field>

                    <div className="settings-card__actions">
                      <Button
                        variant="primary"
                        icon={Key}
                        onClick={() => handleSaveKey(provider.provider)}
                        loading={saving === provider.provider}
                        disabled={!draft.key.trim()}
                      >
                        Save key
                      </Button>
                      <Button
                        variant="ghost"
                        icon={Trash2}
                        onClick={() => handleDeleteKey(provider.provider)}
                        loading={saving === provider.provider}
                        disabled={!provider.hasKey}
                      >
                        Remove
                      </Button>
                      <Button
                        variant="secondary"
                        icon={Loader2}
                        onClick={() => handleTestKey(provider.provider)}
                        loading={testing === provider.provider}
                        disabled={!draft.key.trim() && !provider.hasKey}
                      >
                        Test connection
                      </Button>
                      {testForProvider && (
                        <p className="field__hint">
                          {testForProvider.ok ? "✓ Connection OK" : `✗ ${testForProvider.error || testForProvider.note || "Test failed"}`}
                        </p>
                      )}
                    </div>
                  </>
                )}

                {provider.auth === "none" && (
                  <div className="settings-card__actions">
                    <Button variant="secondary" onClick={() => handleTestKey(provider.provider)} loading={testing === provider.provider}>
                      Test connection
                    </Button>
                    {testForProvider && (
                      <p className="field__hint">
                        {testForProvider.ok ? "✓ Connection OK" : `✗ ${testForProvider.error || testForProvider.note || "Test failed"}`}
                      </p>
                    )}
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}

      </div>
    </Modal>
  );
}
