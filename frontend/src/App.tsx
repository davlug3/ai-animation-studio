import {
  ArrowRight,
  Clapperboard,
  Moon,
  Plus,
  Sliders,
  Sparkles,
  Sun,
} from "lucide-react";
import {
  type FormEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import {
  ApiError,
  addOutput,
  advanceSession,
  answerQuestion,
  approveOutput,
  approveSession,
  assembleSession,
  createSession,
  getDocument,
  getNext,
  getProjects,
  getPrompt,
  getQuestions,
  getShots,
  importStageOutput,
  validateStageOutput,
  packageSession,
  reviseShot,
  saveRights,
  sendMessage,
  deleteSettingsKey,
  getSettingsKeys,
  setSettingsKey,
  testSettingsKey,
} from "./lib/api";
import { scrollToStep } from "./lib/clipboard";
import {
  APP_BY_VALUE,
  DEFAULT_CREATE_FORM,
  EXAMPLE_BRIEFS,
  type CreateForm,
} from "./lib/data";
import { answerText, pretty, stageLabel } from "./lib/format";
import type {
  AssistedDocument,
  ContractErrorItem,
  MessageMode,
  NextStep,
  Output,
  OutputFormState,
  PackageResult,
  PromptPack,
  Question,
  QuestionsResult,
  Shot,
  StageValidationResult,
} from "./lib/types";
import { ApprovalsPanel } from "./components/ApprovalsPanel";
import { ChatPanel } from "./components/ChatPanel";
import { NextAction } from "./components/NextAction";
import { OutputFormPanel } from "./components/OutputForm";
import { OutputsPanel } from "./components/OutputsPanel";
import { PackagePanel } from "./components/PackagePanel";
import { ProjectPanel } from "./components/ProjectPanel";
import { PromptPanel } from "./components/PromptPanel";
import { QuestionsPanel } from "./components/QuestionsPanel";
import { Rail } from "./components/Rail";
import { RightsPanel } from "./components/RightsPanel";
import { SettingsPanel } from "./components/SettingsPanel";
import { ShotsPanel } from "./components/ShotsPanel";
import { StatusBar, type StatusMessage } from "./components/StatusBar";
import { WorkflowPanel } from "./components/WorkflowPanel";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Spinner,
} from "./components/ui";

type Theme = "light" | "dark";

function errorText(error: unknown): string {
  if (error instanceof Error && error.message) return error.message;
  return String(error || "Something went wrong");
}

function readPreference(key: string): string {
  try {
    return window.localStorage.getItem(key) || "";
  } catch {
    return "";
  }
}

function writePreference(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Preferences are optional; the page must still work in private modes.
  }
}

function preferredTheme(): Theme {
  const stored = readPreference("reeler-assisted-theme");
  if (stored === "light" || stored === "dark") return stored;
  return window.matchMedia?.("(prefers-color-scheme: light)").matches
    ? "light"
    : "dark";
}

function outputKindForStage(stage: string): string {
  if (stage === "production" || stage === "render" || stage === "final") return "video";
  if (stage === "audio") return "audio";
  if (stage === "storyboard" || stage === "mockups") return "image";
  if (stage === "shotlist") return "text";
  return "text";
}

function makeOutputForm(stage: string, app: string): OutputFormState {
  return {
    stage: stage || "intent",
    kind: outputKindForStage(stage || "intent"),
    shot: "",
    audioKind: "",
    content: "",
    jsonPath: "",
    path: "",
    sourceUrl: "",
    provider: app || "chatgpt",
    model: "",
    source: "",
    rights: "pending",
    consent: "pending",
    notes: "",
  };
}

function contractErrors(error: unknown): ContractErrorItem[] {
  return error instanceof ApiError ? error.errors : [];
}

export default function App() {
  const [theme, setTheme] = useState<Theme>(preferredTheme);
  const [status, setStatus] = useState<StatusMessage | null>(null);
  const statusCounter = useRef(0);
  const announce = useCallback((text: string, kind: StatusMessage["kind"] = "info") => {
    statusCounter.current += 1;
    setStatus({ text, kind, id: statusCounter.current });
  }, []);

  const [projects, setProjects] = useState<string[]>([]);
  const [projectsLoading, setProjectsLoading] = useState(true);
  const [selectedId, setSelectedId] = useState("");
  const [doc, setDoc] = useState<AssistedDocument | null>(null);
  const [docLoading, setDocLoading] = useState(false);
  const [docError, setDocError] = useState<string | null>(null);
  const [dataNonce, setDataNonce] = useState(0);
  const [refreshing, setRefreshing] = useState(false);
  const [refreshingNext, setRefreshingNext] = useState(false);
  const [openGroup, setOpenGroup] = useState<"plan" | "capture" | "release" | null>("plan");
  const syncStageRef = useRef(true);

  const [nextStep, setNextStep] = useState<NextStep | null>(null);
  const [stage, setStage] = useState("intent");
  const [shot, setShot] = useState("");
  const [app, setApp] = useState(() => readPreference("reeler-assisted-app") || "chatgpt");
  const [mode, setMode] = useState<MessageMode>(() =>
    readPreference("reeler-assisted-mode") === "in_chat" ? "in_chat" : "handoff",
  );

  const [questions, setQuestions] = useState<QuestionsResult | null>(null);
  const [questionsLoading, setQuestionsLoading] = useState(false);
  const [questionsError, setQuestionsError] = useState<string | null>(null);
  const [questionDrafts, setQuestionDrafts] = useState<Record<string, string>>({});
  const [questionErrors, setQuestionErrors] = useState<Record<string, string | undefined>>({});
  const [savingQuestionId, setSavingQuestionId] = useState<string | null>(null);

  const [shots, setShots] = useState<Shot[]>([]);
  const [shotsLoading, setShotsLoading] = useState(false);
  const [promptPack, setPromptPack] = useState<PromptPack | null>(null);
  const [promptLoading, setPromptLoading] = useState(false);
  const [promptError, setPromptError] = useState<string | null>(null);
  const [promptNonce, setPromptNonce] = useState(0);

  const [createForm, setCreateForm] = useState<CreateForm>({ ...DEFAULT_CREATE_FORM });
  const [createErrors, setCreateErrors] = useState<{ prompt?: string; duration?: string }>({});
  const [creating, setCreating] = useState(false);
  const promptRef = useRef<HTMLTextAreaElement | null>(null);
  const durationRef = useRef<HTMLInputElement | null>(null);

  const [chatDraft, setChatDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [revising, setRevising] = useState(false);
  const messageRef = useRef<HTMLTextAreaElement | null>(null);

  const [outputForm, setOutputForm] = useState<OutputFormState>(() =>
    makeOutputForm("intent", "chatgpt"),
  );
  const [outputSaving, setOutputSaving] = useState(false);
  const [stageImporting, setStageImporting] = useState(false);
  const [stageValidating, setStageValidating] = useState(false);
  const [stageValidation, setStageValidation] = useState<StageValidationResult | null>(null);
  const [contractErrorItems, setContractErrorItems] = useState<ContractErrorItem[]>([]);
  const [outputError, setOutputError] = useState<string | null>(null);
  const [outputBusyId, setOutputBusyId] = useState<string | null>(null);

  const [rightsSaving, setRightsSaving] = useState(false);
  const [approvalsSaving, setApprovalsSaving] = useState(false);
  const [advancing, setAdvancing] = useState(false);
  const [assembling, setAssembling] = useState(false);
  const [packaging, setPackaging] = useState(false);
  const [requireRelease, setRequireRelease] = useState(false);
  const [packageResult, setPackageResult] = useState<PackageResult | null>(null);
  const [packageError, setPackageError] = useState<string | null>(null);

  const [reviewer, setReviewer] = useState("");
  const [approvalNote, setApprovalNote] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", theme === "dark" ? "#121614" : "#f5f6f5");
    writePreference("reeler-assisted-theme", theme);
  }, [theme]);

  useEffect(() => {
    writePreference("reeler-assisted-app", app);
  }, [app]);

  useEffect(() => {
    writePreference("reeler-assisted-mode", mode);
  }, [mode]);

  const loadProjects = useCallback(
    async (select?: string) => {
      setProjectsLoading(true);
      try {
        const list = await getProjects();
        setProjects(list);
        setSelectedId((current) => {
          if (select && list.includes(select)) return select;
          if (current && list.includes(current)) return current;
          return list[0] || "";
        });
      } catch (error) {
        announce(`Could not load sessions: ${errorText(error)}`, "error");
      } finally {
        setProjectsLoading(false);
      }
    },
    [announce],
  );

  useEffect(() => {
    void loadProjects();
  }, [loadProjects]);

  useEffect(() => {
    syncStageRef.current = true;
    setShot("");
    setDoc(null);
    setDocError(null);
    setPackageResult(null);
    setPackageError(null);
    setQuestionDrafts({});
    setQuestionErrors({});
    setChatDraft("");
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) {
      setDoc(null);
      setNextStep(null);
      setDocLoading(false);
      return;
    }
    let cancelled = false;
    setDocLoading(true);
    setDocError(null);
    getDocument(selectedId)
      .then((nextDoc) => {
        if (cancelled) return;
        setDoc(nextDoc);
        setNextStep(nextDoc.next);
        if (syncStageRef.current) {
          setStage(nextDoc.session.current_stage || "intent");
          setApp(nextDoc.session.app || "chatgpt");
          setReviewer(nextDoc.session.reviewer || "");
          setApprovalNote("");
          setOutputForm(makeOutputForm(nextDoc.session.current_stage || "intent", nextDoc.session.app || "chatgpt"));
          syncStageRef.current = false;
        }
      })
      .catch((error) => {
        if (cancelled) return;
        setDocError(errorText(error));
        setDoc(null);
        announce(`Could not load session: ${errorText(error)}`, "error");
      })
      .finally(() => {
        if (!cancelled) setDocLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId, dataNonce, announce]);

  useEffect(() => {
    if (!selectedId) {
      setQuestions(null);
      setQuestionsError(null);
      setQuestionsLoading(false);
      return;
    }
    let cancelled = false;
    setQuestionsLoading(true);
    setQuestionsError(null);
    getQuestions(selectedId, stage)
      .then((result) => {
        if (!cancelled) setQuestions(result);
      })
      .catch((error) => {
        if (cancelled) return;
        setQuestions(null);
        setQuestionsError(errorText(error));
      })
      .finally(() => {
        if (!cancelled) setQuestionsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId, stage, dataNonce]);

  useEffect(() => {
    if (!selectedId) {
      setShots([]);
      setShotsLoading(false);
      return;
    }
    let cancelled = false;
    setShotsLoading(true);
    getShots(selectedId, app)
      .then((result) => {
        if (!cancelled) setShots(result);
      })
      .catch(() => {
        if (!cancelled) setShots([]);
      })
      .finally(() => {
        if (!cancelled) setShotsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId, app, dataNonce]);

  useEffect(() => {
    if (!selectedId) {
      setPromptPack(null);
      setPromptLoading(false);
      setPromptError(null);
      return;
    }
    let cancelled = false;
    setPromptLoading(true);
    setPromptError(null);
    getPrompt(selectedId, stage, shot, app, mode)
      .then((result) => {
        if (!cancelled) setPromptPack(result);
      })
      .catch((error) => {
        if (cancelled) return;
        setPromptPack(null);
        setPromptError(errorText(error));
      })
      .finally(() => {
        if (!cancelled) setPromptLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId, stage, shot, app, mode, dataNonce, promptNonce]);

  useEffect(() => {
    if (!questions) return;
    setQuestionDrafts((current) => {
      let changed = false;
      const next = { ...current };
      for (const question of questions.questions) {
        if (!(question.id in next)) {
          next[question.id] = answerText(question.answer);
          changed = true;
        }
      }
      return changed ? next : current;
    });
  }, [questions]);

  const stages = doc?.session.stages || [];
  const stageTitle = stageLabel(stages, stage);
  const currentStageTitle = doc
    ? stageLabel(stages, doc.session.current_stage)
    : stageTitle;
  const nextStageTitle = nextStep?.next_stage
    ? stageLabel(stages, nextStep.next_stage)
    : undefined;
  const appLabel = APP_BY_VALUE[app]?.label || pretty(app);
  const acceptedCount = doc
    ? doc.session.outputs.filter((output) => output.approved).length
    : 0;
  const blockerCount = doc?.evaluation.blockers?.length || 0;

  function handleSelectProject(id: string) {
    if (!id || id === selectedId) return;
    announce(`Loading ${id}…`, "loading");
    setSelectedId(id);
  }

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const errors: typeof createErrors = {};
    if (!createForm.prompt.trim()) {
      errors.prompt = "Describe what you want to make before creating a session.";
    }
    if (
      !Number.isFinite(createForm.duration) ||
      createForm.duration < 1 ||
      createForm.duration > 3600
    ) {
      errors.duration = "Enter a length between 1 and 3600 seconds.";
    }
    setCreateErrors(errors);
    if (errors.prompt) {
      promptRef.current?.focus();
      return;
    }
    if (errors.duration) {
      durationRef.current?.focus();
      return;
    }

    setCreating(true);
    try {
      const created = await createSession({
        prompt: createForm.prompt.trim(),
        app: createForm.app,
        style: createForm.style.trim(),
        duration_seconds: Math.round(createForm.duration),
        aspect_ratio: createForm.aspect,
        output_type: createForm.outputType,
      });
      setCreateForm((current) => ({ ...current, prompt: "" }));
      setCreateErrors({});
      await loadProjects(created.id);
      announce("Session created. Answer the short interview to continue.", "success");
      window.setTimeout(() => scrollToStep("step-workflow"), 80);
    } catch (error) {
      announce(`Could not create the session: ${errorText(error)}`, "error");
    } finally {
      setCreating(false);
    }
  }

  function handleExample(id: string) {
    const item = EXAMPLE_BRIEFS.find((candidate) => candidate.id === id);
    if (!item) return;
    setCreateForm((current) => ({
      ...current,
      prompt: item.prompt,
      style: item.style,
      duration: item.duration,
      aspect: item.aspect,
    }));
    setCreateErrors({});
    announce(`Filled the form with “${item.label}”. Edit it before creating.`, "info");
    promptRef.current?.focus();
  }

  function handleCreateFormChange(patch: Partial<CreateForm>) {
    setCreateForm((current) => ({ ...current, ...patch }));
    if (patch.prompt !== undefined && createErrors.prompt) {
      setCreateErrors((current) => ({ ...current, prompt: undefined }));
    }
    if (patch.duration !== undefined && createErrors.duration) {
      setCreateErrors((current) => ({ ...current, duration: undefined }));
    }
  }

  function handleModeChange(value: MessageMode) {
    setMode(value);
    announce(
      value === "in_chat"
        ? "In-chat mode selected. The assistant still returns the same JSON output envelope."
        : "Manual handoff selected. Copy the stage JSON input contract into the external app.",
      "info",
    );
  }

  function syncOutputStage(nextStage: string, nextShot?: string) {
    setOutputForm((current) => {
      if (
        current.content.trim() ||
        current.path.trim() ||
        current.sourceUrl.trim()
      ) {
        return current;
      }
      return {
        ...current,
        stage: nextStage,
        kind: outputKindForStage(nextStage),
        shot: nextShot !== undefined ? nextShot : current.shot,
      };
    });
  }

  function handleStageSelect(id: string, scroll = true) {
    setStage(id);
    setShot("");
    syncOutputStage(id, "");
    if (scroll) window.setTimeout(() => scrollToStep("step-prompt"), 20);
  }

  function handleShotChange(value: string) {
    const nextShot = value.trim();
    setShot(nextShot);
    syncOutputStage(stage, nextShot);
  }

  function handleAppChange(value: string) {
    setApp(value);
  }

  function handleQuestionDraft(id: string, value: string) {
    setQuestionDrafts((current) => ({ ...current, [id]: value }));
    if (questionErrors[id]) {
      setQuestionErrors((current) => ({ ...current, [id]: undefined }));
    }
  }

  async function handleSaveAnswer(question: Question, raw: string) {
    if (!selectedId) return;
    let value: unknown = raw;
    let message: string | undefined;
    if (question.required && !raw.trim()) {
      message = "This answer is required.";
    } else if (question.type === "number") {
      const numeric = Number(raw);
      if (!Number.isFinite(numeric) || numeric < 1 || numeric > 3600) {
        message = "Enter a number between 1 and 3600.";
      } else {
        value = numeric;
      }
    } else if (question.type === "boolean") {
      if (raw !== "true" && raw !== "false") {
        message = "Choose true or false.";
      } else {
        value = raw === "true";
      }
    } else if (question.type === "choice" && !raw.trim()) {
      message = "Choose an option.";
    }
    if (message) {
      setQuestionErrors((current) => ({ ...current, [question.id]: message }));
      document.getElementById(`question-${question.id}`)?.focus();
      return;
    }

    setSavingQuestionId(question.id);
    try {
      await answerQuestion(selectedId, question.id, value);
      setQuestionErrors((current) => ({ ...current, [question.id]: undefined }));
      announce("Answer saved. Later contracts will reuse it.", "success");
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not save the answer: ${errorText(error)}`, "error");
    } finally {
      setSavingQuestionId(null);
    }
  }

  async function handleChat(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedId || !chatDraft.trim() || sending) return;
    const message = chatDraft.trim();
    setSending(true);
    try {
      const result = await sendMessage({
        id: selectedId,
        message,
        stage,
        app,
        mode,
      });
      setChatDraft("");
      if (result.next_stage && result.next_stage !== stage) {
        setStage(result.next_stage);
        syncOutputStage(result.next_stage, "");
        announce("The guide replied and changed the current stage.", "success");
      } else {
        announce("The guide replied in the conversation.", "success");
      }
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not send the message: ${errorText(error)}`, "error");
    } finally {
      setSending(false);
    }
  }

  async function handleRevise() {
    if (!selectedId || !chatDraft.trim() || revising) return;
    const message = chatDraft.trim();
    setRevising(true);
    try {
      const result = await reviseShot({
        id: selectedId,
        message,
        stage: shot ? "revision" : stage,
        shot,
        mode,
      });
      setChatDraft("");
      setStage("revision");
      syncOutputStage("revision", shot);
      if (result.prompt_pack) setPromptPack(result.prompt_pack);
      announce(
        "Targeted revision recorded. Visual, render, and release approvals were cleared.",
        "success",
      );
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not record the revision: ${errorText(error)}`, "error");
    } finally {
      setRevising(false);
    }
  }

  function validateOutput(): string | null {
    if (!selectedId) return "Open or create a session first.";
    if (!outputForm.path.trim() && !outputForm.sourceUrl.trim()) {
      return "Add a local file path or a source URL.";
    }
    return null;
  }

  function validateStageJson(): string | null {
    if (!selectedId) return "Open or create a session first.";
    if (!outputForm.stage) return "Choose a stage.";
    if (!outputForm.content.trim() && !outputForm.jsonPath.trim()) {
      return "Paste the stage JSON envelope or add a .json file path.";
    }
    return null;
  }

  async function handleSaveOutput(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedId) return;
    const validation = validateOutput();
    if (validation) {
      setOutputError(validation);
      document.getElementById("output-path")?.focus();
      return;
    }
    setOutputError(null);
    setContractErrorItems([]);
    setStageValidation(null);
    setOutputSaving(true);
    try {
      await addOutput({
        id: selectedId,
        stage: outputForm.stage,
        kind: outputForm.kind,
        shot: outputForm.shot,
        provider: outputForm.provider || app,
        model: outputForm.model,
        rights: outputForm.rights,
        consent: outputForm.consent,
        source: outputForm.source,
        notes: outputForm.notes,
        audio_kind: outputForm.audioKind,
        content: "",
        path: outputForm.path,
        source_url: outputForm.sourceUrl,
      });
      announce("Output saved. It stays unapproved until you accept it in step 10.", "success");
      setOutputForm((current) => ({
        ...current,
        path: "",
        sourceUrl: "",
        source: "",
        notes: "",
      }));
      setDataNonce((value) => value + 1);
    } catch (error) {
      setOutputError(errorText(error));
      announce(`Could not save the output: ${errorText(error)}`, "error");
    } finally {
      setOutputSaving(false);
    }
  }

  async function handleValidateStageImport() {
    if (!selectedId) return;
    const validation = validateStageJson();
    if (validation) {
      setOutputError(validation);
      document.getElementById("output-content")?.focus();
      return;
    }
    setOutputError(null);
    setContractErrorItems([]);
    setStageValidation(null);
    setStageValidating(true);
    try {
      const result = await validateStageOutput({
        id: selectedId,
        stage: outputForm.stage,
        content: outputForm.content,
        path: outputForm.jsonPath,
      });
      setStageValidation(result);
      announce(`Contract valid for ${result.stage}: ${result.status}.`, "success");
    } catch (error) {
      setOutputError(errorText(error));
      setContractErrorItems(contractErrors(error));
      announce(`Contract check failed: ${errorText(error)}`, "error");
    } finally {
      setStageValidating(false);
    }
  }

  async function handleStageImport() {
    if (!selectedId) return;
    const validation = validateStageJson();
    if (validation) {
      setOutputError(validation);
      document.getElementById("output-content")?.focus();
      return;
    }
    setOutputError(null);
    setContractErrorItems([]);
    setStageValidation(null);
    setStageImporting(true);
    try {
      const result = (await importStageOutput({
        id: selectedId,
        stage: outputForm.stage,
        shot: outputForm.shot,
        provider: outputForm.provider || app,
        model: outputForm.model,
        rights: outputForm.rights,
        consent: outputForm.consent,
        source: outputForm.source,
        notes: outputForm.notes,
        audio_kind: outputForm.audioKind,
        content: outputForm.content,
        path: outputForm.jsonPath,
      })) as { output?: Output; shots?: Shot[] };
      const count = result.shots?.length || 0;
      announce(
        count
          ? `Contract-valid shotlist imported with ${count} shots.`
          : "Contract-valid stage output imported.",
        "success",
      );
      setOutputForm((current) => ({
        ...current,
        content: "",
        jsonPath: "",
      }));
      setDataNonce((value) => value + 1);
    } catch (error) {
      setOutputError(errorText(error));
      setContractErrorItems(contractErrors(error));
      announce(`Could not import the stage output: ${errorText(error)}`, "error");
    } finally {
      setStageImporting(false);
    }
  }

  async function handleAdvance() {
    if (!selectedId) return;
    setAdvancing(true);
    try {
      const result = await advanceSession(selectedId);
      if (result.action === "advanced" && typeof result.stage === "string") {
        setStage(result.stage);
        syncOutputStage(result.stage, "");
        announce(`Advanced to ${stageLabel(stages, result.stage)}.`, "success");
      } else if (result.message) {
        announce(String(result.message), result.action === "complete" ? "success" : "info");
      }
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not advance the stage: ${errorText(error)}`, "error");
    } finally {
      setAdvancing(false);
    }
  }

  async function handleApproveOutput(outputId: string, reject: boolean) {
    if (!selectedId) return;
    if (!reject && !reviewer.trim()) {
      announce("Add your reviewer name in step 9 before accepting an output.", "error");
      scrollToStep("step-approvals");
      window.setTimeout(() => document.getElementById("reviewer")?.focus(), 250);
      return;
    }
    setOutputBusyId(outputId);
    try {
      await approveOutput({
        id: selectedId,
        output_id: outputId,
        reject,
        reviewer: reviewer.trim(),
        note: approvalNote.trim(),
      });
      announce(
        reject
          ? "Output marked for revision. Visual, render, and release approvals were cleared."
          : "Output accepted by a named reviewer. This does not prove quality or rights.",
        reject ? "info" : "success",
      );
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not update the output: ${errorText(error)}`, "error");
    } finally {
      setOutputBusyId(null);
    }
  }

  async function handleSaveRights(payload: Record<string, unknown>) {
    if (!selectedId) return;
    setRightsSaving(true);
    try {
      await saveRights({ id: selectedId, ...payload });
      announce("Rights and disclosure facts saved. Release approval is still separate.", "success");
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not save rights: ${errorText(error)}`, "error");
    } finally {
      setRightsSaving(false);
    }
  }

  async function handleSaveApprovals(values: Record<string, boolean>) {
    if (!selectedId) return;
    if (Object.values(values).some(Boolean) && !reviewer.trim()) {
      announce("Add your reviewer name before recording human approvals.", "error");
      scrollToStep("step-approvals");
      window.setTimeout(() => document.getElementById("reviewer")?.focus(), 250);
      return;
    }
    setApprovalsSaving(true);
    try {
      await approveSession({
        id: selectedId,
        ...values,
        reviewer: reviewer.trim(),
        note: approvalNote.trim(),
      });
      announce("Human approvals recorded. This record does not independently verify the media.", "success");
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not save approvals: ${errorText(error)}`, "error");
    } finally {
      setApprovalsSaving(false);
    }
  }

  async function handleAssemble() {
    if (!selectedId) return;
    setAssembling(true);
    try {
      const result = await assembleSession(selectedId);
      announce(
        `Local preview assembled from ${result.clips || 1} clip(s). Review the actual media; assembly is not approval.`,
        "success",
      );
      setDataNonce((value) => value + 1);
    } catch (error) {
      announce(`Could not assemble a preview: ${errorText(error)}`, "error");
    } finally {
      setAssembling(false);
    }
  }

  async function handlePackage() {
    if (!selectedId) return;
    setPackaging(true);
    setPackageError(null);
    try {
      const result = await packageSession(selectedId, requireRelease);
      setPackageResult(result);
      announce("Package created. Verify the manifest and media before publishing.", "success");
      setDataNonce((value) => value + 1);
    } catch (error) {
      const message = errorText(error);
      setPackageError(message);
      announce(`Could not create the package: ${message}`, "error");
    } finally {
      setPackaging(false);
    }
  }

  async function handleRefreshAll(message = "Session refreshed.") {
    if (!selectedId) return;
    setRefreshing(true);
    try {
      const [nextDoc, nextQuestions, nextShots] = await Promise.all([
        getDocument(selectedId),
        getQuestions(selectedId, stage),
        getShots(selectedId, app),
      ]);
      setDoc(nextDoc);
      setDocError(null);
      setNextStep(nextDoc.next);
      setQuestions(nextQuestions);
      setQuestionsError(null);
      setShots(nextShots);
      setPromptError(null);
      setPromptNonce((value) => value + 1);
      announce(message, "success");
    } catch (error) {
      setDocError(errorText(error));
      announce(`Could not refresh: ${errorText(error)}`, "error");
    } finally {
      setRefreshing(false);
    }
  }

  async function handleRefreshNext() {
    if (!selectedId) return;
    setRefreshingNext(true);
    try {
      const result = await getNext(selectedId);
      setNextStep(result);
      announce("Next-action guidance refreshed.", "success");
    } catch (error) {
      announce(`Could not refresh guidance: ${errorText(error)}`, "error");
    } finally {
      setRefreshingNext(false);
    }
  }

  function handleNextAction(action: string, next: NextStep) {
    if (action === "advance") {
      void handleAdvance();
      return;
    }
    if (action === "produce_stage_output") {
      if (next.stage) {
        setStage(next.stage);
        syncOutputStage(next.stage, "");
      }
      announce("Copy the stage JSON contract, then import the returned output in step 5.", "info");
      scrollToStep("step-prompt");
      return;
    }
    if (action === "review_or_accept") {
      scrollToStep("step-outputs");
      return;
    }
    if (action === "package") {
      scrollToStep("step-package");
      return;
    }
    if (action === "answer_questions") {
      scrollToStep("step-workflow");
      return;
    }
    if (action === "complete") {
      announce("No further guided stage remains. Review the package and release gate.", "info");
      scrollToStep("step-package");
      return;
    }
    scrollToStep("step-workflow");
  }

  function handleOpenShotPrompt(shotId: string) {
    setStage("production");
    setShot(shotId);
    syncOutputStage("production", shotId);
    setPromptNonce((value) => value + 1);
    scrollToStep("step-prompt");
  }

  function handleReviseShot(shotId: string) {
    setShot(shotId);
    setStage("revision");
    syncOutputStage("revision", shotId);
    setChatDraft(
      `Revise ${shotId} only. Keep accepted shots and stable shot ids unchanged. Explain exactly what to change, then return a fresh reeler.assisted.stage-output envelope and preserve the baseline.`,
    );
    scrollToStep("step-chat");
    window.setTimeout(() => messageRef.current?.focus(), 250);
  }

  function handleRequestShotlist() {
    setStage("shotlist");
    syncOutputStage("shotlist", "");
    setChatDraft(
      "Invent a complete original shotlist with stable shot ids, shot numbers, duration, camera, framing, motion, location, subjects, action, audio, negative constraints, and per-shot production prompts. Return exactly one reeler.assisted.stage-output envelope with stage=shotlist and data.shots matching the supplied schema. No prose outside the JSON.",
    );
    announce("Shotlist request ready in step 4.", "info");
    scrollToStep("step-chat");
    window.setTimeout(() => messageRef.current?.focus(), 250);
  }

  function toggleTheme() {
    setTheme((current) => (current === "dark" ? "light" : "dark"));
  }

  const showSessionLoading = Boolean(selectedId) && docLoading && !doc;
  const showNoSession = !selectedId && !projectsLoading;
  const themeLabel = theme === "dark" ? "light" : "dark";

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>

      <header className="topbar">
        <div className="topbar__inner">
          <a className="brand" href="/assisted" aria-label="Reeler Assisted home">
            <span className="brand__mark" aria-hidden="true">
              <Clapperboard size={18} />
            </span>
            <span>
              Reeler <strong>Assisted</strong>
            </span>
          </a>
          <nav className="topbar__nav" aria-label="Primary">
            <a href="/">Studio</a>
            <a href="/pipeline">Pipeline</a>
            <a href="/assisted" aria-current="page">
              Assisted
            </a>
          </nav>
          <div className="topbar__actions">
            <Badge tone="info" icon={Sparkles}>
              Local-first
            </Badge>
            <button
              type="button"
              className="icon-button"
              onClick={toggleTheme}
              aria-label={`Switch to ${themeLabel} theme`}
              title={`Switch to ${themeLabel} theme`}
            >
              {theme === "dark" ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
            </button>
            <Button
              size="sm"
              variant="primary"
              icon={Plus}
              onClick={() => scrollToStep("step-project")}
            >
              New session
            </Button>
            <Button
              size="sm"
              variant="secondary"
              icon={Sliders}
              onClick={() => setSettingsOpen(true)}
            >
              Settings
            </Button>
          </div>
        </div>
      </header>

      <StatusBar status={status} onClose={() => setStatus(null)} />

      <main id="main" className="page">
        <section className="hero">
          <div className="hero__copy">
            <p className="eyebrow">
              <span className="film-leader" aria-hidden="true" />
              External-AI production
            </p>
            <h1>Make a finished piece with the AI tools you already use.</h1>
            <p className="hero__lede">
              A guided bridge between your brief and ChatGPT, Flow, Runway, or Veo.
              Keep every JSON contract, returned output, right, revision, and human approval in one local session.
            </p>
            <div className="hero__actions">
              <Button
                variant="primary"
                size="lg"
                icon={doc ? ArrowRight : Plus}
                onClick={() =>
                  scrollToStep(doc ? "step-workflow" : "step-project")
                }
              >
                {doc ? `Continue with ${currentStageTitle}` : "Start a session"}
              </Button>
              <Button
                variant="secondary"
                size="lg"
                icon={Clapperboard}
                onClick={() =>
                  scrollToStep(doc ? "step-package" : "step-project")
                }
              >
                Review + package
              </Button>
            </div>
            <p className="hero__note">
              No API key and no Blender render are required. Nothing is approved automatically.
            </p>
          </div>
          <div className="hero__stats" aria-label="Session at a glance">
            <div>
              <span>Sessions</span>
              <strong>{projects.length}</strong>
            </div>
            <div>
              <span>Accepted outputs</span>
              <strong>{acceptedCount}</strong>
            </div>
            <div>
              <span>Release blockers</span>
              <strong>{blockerCount}</strong>
            </div>
          </div>
        </section>

        <div className="workspace">
          <div className="workspace__main">
            <ProjectPanel
              projects={projects}
              selectedId={selectedId}
              onSelect={handleSelectProject}
              onRefresh={() => void loadProjects()}
              refreshing={projectsLoading}
              loading={projectsLoading}
              form={createForm}
              onFormChange={handleCreateFormChange}
              onExample={handleExample}
              onCreate={handleCreate}
              creating={creating}
              errors={createErrors}
              promptRef={promptRef}
              durationRef={durationRef}
              onAnnounce={announce}
              onOpenSettings={() => setSettingsOpen(true)}
            />

            {showSessionLoading ? (
              <Card className="waiting-card">
                <Spinner label="Loading the assisted session" />
              </Card>
            ) : doc ? (
              <>
                <details
                  className="step-group"
                  open={openGroup === "plan"}
                  onToggle={(event) => {
                    const isOpen = (event.currentTarget as HTMLDetailsElement).open;
                    setOpenGroup((current) => (isOpen ? "plan" : current === "plan" ? null : current));
                  }}
                >
                  <summary className="step-group__summary">
                    <span className="step-group__eyebrow">Steps 2–4</span>
                    <span className="step-group__title">Plan the stage</span>
                    <span className="step-group__meta">Workflow, JSON contract, chat guide</span>
                  </summary>
                  <div className="step-group__body">
                    <p className="step-group__note">
                      Start with the next action, copy that stage’s JSON contract,
                      and use the chat only for clarifications or revisions.
                    </p>
                    <WorkflowPanel
                      stages={stages}
                      currentStage={doc.session.current_stage}
                      activeStage={stage}
                      mode={mode}
                      onModeChange={handleModeChange}
                      onStageSelect={(id) => handleStageSelect(id)}
                      onAdvance={() => void handleAdvance()}
                      advancing={advancing}
                      onRefresh={() => void handleRefreshAll("Workflow refreshed.")}
                      refreshing={refreshing}
                    >
                      <NextAction
                        next={nextStep}
                        stageTitle={currentStageTitle}
                        nextStageTitle={nextStageTitle}
                        onAction={handleNextAction}
                        onRefresh={() => void handleRefreshNext()}
                        refreshing={refreshingNext}
                        actionBusy={advancing}
                      />

                      <QuestionsPanel
                        stageTitle={stageTitle}
                        result={questions}
                        loading={questionsLoading}
                        error={questionsError}
                        drafts={questionDrafts}
                        errors={questionErrors}
                        savingId={savingQuestionId}
                        onDraftChange={handleQuestionDraft}
                        onSave={(question, value) => void handleSaveAnswer(question, value)}
                      />
                    </WorkflowPanel>

                    <PromptPanel
                      stages={stages}
                      stage={stage}
                      shots={shots}
                      shot={shot}
                      app={app}
                      prompt={promptPack}
                      loading={promptLoading}
                      error={promptError}
                      onStageChange={(id) => {
                        setStage(id);
                        setShot("");
                        syncOutputStage(id, "");
                      }}
                      onShotChange={handleShotChange}
                      onAppChange={handleAppChange}
                      onRefresh={() => setPromptNonce((value) => value + 1)}
                      onCopied={() => announce("Prompt copied to the clipboard.", "success")}
                      onCopyFailed={() =>
                        announce("Copy failed. Select the contract text and copy it manually.", "error")
                      }
                    />

                    <ChatPanel
                      messages={doc.session.conversation}
                      stageTitle={stageTitle}
                      shot={shot}
                      mode={mode}
                      draft={chatDraft}
                      onDraftChange={setChatDraft}
                      onSend={handleChat}
                      onRevise={() => void handleRevise()}
                      sending={sending}
                      revising={revising}
                      messageRef={messageRef}
                    />
                  </div>
                </details>

                <details
                  className="step-group"
                  open={openGroup === "capture"}
                  onToggle={(event) => {
                    const isOpen = (event.currentTarget as HTMLDetailsElement).open;
                    setOpenGroup((current) => (isOpen ? "capture" : current === "capture" ? null : current));
                  }}
                >
                  <summary className="step-group__summary">
                    <span className="step-group__eyebrow">Steps 5–6</span>
                    <span className="step-group__title">Bring results back</span>
                    <span className="step-group__meta">Import JSON, attach artifacts, review shots</span>
                  </summary>
                  <div className="step-group__body">
                    <p className="step-group__note">
                      Validate the stage JSON first, then attach any downloaded
                      files or URLs separately. Nothing here is approved yet.
                    </p>
                    <OutputFormPanel
                      stages={stages}
                      form={outputForm}
                      onChange={(patch) => {
                        setOutputForm((current) => ({ ...current, ...patch }));
                        setOutputError(null);
                        setContractErrorItems([]);
                        setStageValidation(null);
                      }}
                      onSubmit={handleSaveOutput}
                      onStageImport={() => void handleStageImport()}
                      onValidate={() => void handleValidateStageImport()}
                      saving={outputSaving}
                      importing={stageImporting}
                      validating={stageValidating}
                      error={outputError}
                      contractErrors={contractErrorItems}
                      validation={stageValidation}
                    />

                    <ShotsPanel
                      shots={shots}
                      loading={shotsLoading}
                      appName={appLabel}
                      shotApprovals={doc.session.shot_approvals || {}}
                      onOpenPrompt={handleOpenShotPrompt}
                      onReviseShot={handleReviseShot}
                      onRequestShotlist={handleRequestShotlist}
                      onCopied={() => announce("Shot prompt copied.", "success")}
                      onCopyFailed={() =>
                        announce("Copy failed. Select the prompt text and copy it manually.", "error")
                      }
                    />
                  </div>
                </details>

                <details
                  className="step-group"
                  open={openGroup === "release"}
                  onToggle={(event) => {
                    const isOpen = (event.currentTarget as HTMLDetailsElement).open;
                    setOpenGroup((current) => (isOpen ? "release" : current === "release" ? null : current));
                  }}
                >
                  <summary className="step-group__summary">
                    <span className="step-group__eyebrow">Steps 7–10</span>
                    <span className="step-group__title">Package and release</span>
                    <span className="step-group__meta">
                      Package, rights, approvals, saved outputs
                      {blockerCount ? ` · ${blockerCount} blocker${blockerCount === 1 ? "" : "s"}` : ""}
                    </span>
                  </summary>
                  <div className="step-group__body">
                    <p className="step-group__note">
                      Review the real output and rights first, then record human
                      approval before packaging or release.
                    </p>
                    <PackagePanel
                      reviewUrl={doc.review_url}
                      onAssemble={() => void handleAssemble()}
                      onPackage={() => void handlePackage()}
                      assembling={assembling}
                      packaging={packaging}
                      requireRelease={requireRelease}
                      onRequireRelease={setRequireRelease}
                      packageResult={packageResult}
                      error={packageError}
                    />

                    <RightsPanel
                      key={doc.id}
                      rights={doc.session.rights || {}}
                      saving={rightsSaving}
                      onSave={(payload) => void handleSaveRights(payload)}
                    />

                    <ApprovalsPanel
                      key={doc.id}
                      approvals={doc.session.approvals || {}}
                      evaluation={doc.evaluation}
                      reviewer={reviewer}
                      note={approvalNote}
                      onReviewerChange={setReviewer}
                      onNoteChange={setApprovalNote}
                      onSave={(values) => void handleSaveApprovals(values)}
                      saving={approvalsSaving}
                      onRefresh={() => void handleRefreshAll("Release checks refreshed.")}
                      refreshing={refreshing}
                    />

                    <OutputsPanel
                      outputs={doc.session.outputs as Output[]}
                      stages={stages}
                      loading={docLoading}
                      reviewer={reviewer}
                      busyId={outputBusyId}
                      onApprove={(outputId, reject) => void handleApproveOutput(outputId, reject)}
                      onRefresh={() => void handleRefreshAll("Outputs refreshed.")}
                      refreshing={refreshing}
                      onCopied={() => announce("Output text copied.", "success")}
                      onCopyFailed={() =>
                        announce("Copy failed. Select the output text and copy it manually.", "error")
                      }
                    />
                  </div>
                </details>
              </>
            ) : (
              <Card className="waiting-card">
                <EmptyState
                  icon={Clapperboard}
                  title={
                    showNoSession
                      ? "Create or open a session to unlock the guided steps"
                      : "Session unavailable"
                  }
                  action={
                    <div className="button-row">
                      <Button
                        variant="primary"
                        icon={Plus}
                        onClick={() => scrollToStep("step-project")}
                      >
                        Start a session
                      </Button>
                      {selectedId ? (
                        <Button
                          variant="secondary"
                          onClick={() => void handleRefreshAll("Session retry requested.")}
                          loading={refreshing}
                        >
                          Try again
                        </Button>
                      ) : null}
                    </div>
                  }
                >
                  {docError ? (
                    <p className="inline-error" role="alert">
                      {docError}
                    </p>
                  ) : (
                    <p>
                      The ten numbered steps, JSON contract handoff, output intake, rights record, approvals, and package tools appear after a session is open.
                    </p>
                  )}
                </EmptyState>
              </Card>
            )}
          </div>

          <aside className="workspace__rail" aria-label="Workflow summary">
            <Rail doc={doc} next={nextStep} onGoTo={scrollToStep} />
          </aside>
        </div>

        <footer className="page-footer">
          <span>Reeler Assisted</span>
          <span>Nothing here is visual, factual, rights, audio, or release approval.</span>
        </footer>

        {settingsOpen && (
          <SettingsPanel
            open={settingsOpen}
            onClose={() => setSettingsOpen(false)}
            onAnnounce={(text, kind = "info") => announce(text, kind)}
          />
        )}

      </main>
    </div>
  );
}
