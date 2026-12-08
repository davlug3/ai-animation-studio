import type {
  AssistedDocument,
  ContractErrorItem,
  NextStep,
  PackageResult,
  PromptPack,
  QuestionsResult,
  Shot,
  StageValidationResult,
} from "./types";

export class ApiError extends Error {
  status: number;
  errors: ContractErrorItem[];

  constructor(message: string, status: number, errors: ContractErrorItem[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
  }
}

async function request<T>(path: string, data?: unknown): Promise<T> {
  const response = await fetch(path, {
    cache: data === undefined ? "no-store" : undefined,
    ...(data === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }),
  });
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok) {
    const body =
      payload && typeof payload === "object" ? (payload as { error?: unknown; errors?: ContractErrorItem[] }) : {};
    const message = body.error !== undefined ? String(body.error) : `Request failed (${response.status})`;
    throw new ApiError(message, response.status, Array.isArray(body.errors) ? body.errors : []);
  }
  return payload as T;
}

function query(params: Record<string, string | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value) search.set(key, value);
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

export function getProjects(): Promise<string[]> {
  return request<string[]>("/api/assisted/projects");
}

export function getDocument(id: string): Promise<AssistedDocument> {
  return request<AssistedDocument>(`/api/assisted/document${query({ id })}`);
}

export function getQuestions(id: string, stage: string): Promise<QuestionsResult> {
  return request<QuestionsResult>(`/api/assisted/questions${query({ id, stage })}`);
}

export function getNext(id: string): Promise<NextStep> {
  return request<NextStep>(`/api/assisted/next${query({ id })}`);
}

export function getPrompt(
  id: string,
  stage: string,
  shot: string,
  app: string,
  mode: string,
): Promise<PromptPack> {
  return request<PromptPack>(
    `/api/assisted/prompt${query({ id, stage, shot, app, mode })}`,
  );
}

export function getShots(id: string, app?: string): Promise<Shot[]> {
  return request<Shot[]>(`/api/assisted/shots${query({ id, app })}`);
}

export function createSession(payload: {
  prompt: string;
  app: string;
  style: string;
  duration_seconds: number;
  aspect_ratio: string;
  output_type: string;
}): Promise<AssistedDocument> {
  return request<AssistedDocument>("/api/assisted/new", payload);
}

export function answerQuestion(
  id: string,
  questionId: string,
  value: unknown,
): Promise<Record<string, unknown>> {
  return request("/api/assisted/answer", {
    id,
    question_id: questionId,
    value,
  });
}

export function sendMessage(payload: {
  id: string;
  message: string;
  stage: string;
  app: string;
  mode: string;
}): Promise<{
  message: string;
  prompt?: PromptPack;
  suggested_prompt?: string;
  stage?: string;
  next_stage?: string;
  source?: string;
  questions?: QuestionsResult;
  next?: NextStep;
}> {
  return request("/api/assisted/chat", payload);
}

export function reviseShot(payload: {
  id: string;
  message: string;
  stage: string;
  shot: string;
  mode: string;
}): Promise<{
  prompt?: string;
  prompt_pack?: PromptPack;
  next?: NextStep;
  revision?: Record<string, unknown>;
  snapshot?: string;
}> {
  return request("/api/assisted/revise", payload);
}

export function addOutput(payload: Record<string, unknown>): Promise<unknown> {
  return request("/api/assisted/output", payload);
}

export function importStageOutput(
  payload: Record<string, unknown>,
): Promise<unknown> {
  return request("/api/assisted/stage-output", payload);
}

export function validateStageOutput(
  payload: Record<string, unknown>,
): Promise<StageValidationResult> {
  return request<StageValidationResult>(
    "/api/assisted/stage-output/validate",
    payload,
  );
}

export function approveOutput(payload: {
  id: string;
  output_id: string;
  reject: boolean;
  reviewer: string;
  note: string;
}): Promise<unknown> {
  return request("/api/assisted/approve-output", payload);
}

export function saveRights(payload: Record<string, unknown>): Promise<unknown> {
  return request("/api/assisted/rights", payload);
}

export function advanceSession(id: string): Promise<Record<string, unknown>> {
  return request("/api/assisted/advance", { id });
}

export function approveSession(
  payload: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  return request("/api/assisted/approve", payload);
}

export function assembleSession(id: string): Promise<{
  clips?: number;
  evaluation?: unknown;
  [key: string]: unknown;
}> {
  return request("/api/assisted/assemble", { id });
}

export function packageSession(
  id: string,
  requireRelease: boolean,
): Promise<PackageResult> {
  return request("/api/assisted/package", {
    id,
    require_release: requireRelease,
  });
}

export type ProviderStatus = {
  name: string;
  hasKey: boolean;
  maskedKey: string;
  baseUrl: string;
  auth: string;
  models: string[];
  env: string[];
};

export type SettingsKeysResult = {
  providers: Record<string, ProviderStatus>;
  order: string[];
};

export function getSettingsKeys(): Promise<SettingsKeysResult> {
  return request<SettingsKeysResult>("/api/settings/keys");
}

export function setSettingsKey(payload: {
  provider: string;
  key: string;
  base_url?: string;
}): Promise<SettingsKeysResult> {
  return request<SettingsKeysResult>("/api/settings/keys", payload);
}

export function deleteSettingsKey(provider: string): Promise<SettingsKeysResult> {
  return request<SettingsKeysResult>(`/api/settings/keys/${provider}/delete`, {});
}

export function testSettingsKey(payload: {
  provider: string;
  model?: string;
  base_url?: string;
}): Promise<Record<string, unknown>> {
  return request<Record<string, unknown>>(
    `/api/settings/keys/${payload.provider}/test`,
    { model: payload.model, base_url: payload.base_url },
  );
}

export type SuggestionProviderStatus = {
  configured: boolean;
  provider: string | null;
  name: string;
  model: string;
  supported: string[];
};

export type AiSuggestionItem = {
  id?: string;
  label?: string;
  detail?: string;
  prompt?: string;
  style?: string;
  duration?: number | null;
  aspect?: string;
  outputType?: string;
  mode?: "replace" | "append";
};

export type AiSuggestionsResult = {
  ok: boolean;
  source?: "ai";
  provider?: string;
  model?: string;
  focus?: string;
  items?: AiSuggestionItem[];
  warnings?: string[];
  code?: string;
  message?: string;
  supported?: string[];
};

export function getSuggestionProvider(): Promise<SuggestionProviderStatus> {
  return request<SuggestionProviderStatus>("/api/assisted/suggestions");
}

export function getAiSuggestions(payload: {
  brief: string;
  focus: string;
  style?: string;
  duration_seconds?: number;
  aspect_ratio?: string;
  output_type?: string;
  app?: string;
  count?: number;
}): Promise<AiSuggestionsResult> {
  return request<AiSuggestionsResult>("/api/assisted/suggestions", payload);
}
