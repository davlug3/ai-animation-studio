import type { Approvals } from "./types";

export interface StepDefinition {
  id: string;
  number: number;
  title: string;
  shortTitle: string;
  description: string;
}

export const STEPS: StepDefinition[] = [
  {
    id: "step-project",
    number: 1,
    title: "Start or open a project",
    shortTitle: "Project",
    description: "Create a new assisted session, or reopen an existing one.",
  },
  {
    id: "step-workflow",
    number: 2,
    title: "Follow the guided workflow",
    shortTitle: "Next step",
    description:
      "Answer the short interview, then work stage by stage. The page tells you what is missing next.",
  },
  {
    id: "step-prompt",
    number: 3,
    title: "Copy the JSON contract for this stage",
    shortTitle: "Contract",
    description:
      "Send this JSON input contract to ChatGPT, Google Flow, Runway, Veo, or your chosen external app.",
  },
  {
    id: "step-chat",
    number: 4,
    title: "Ask questions and request revisions",
    shortTitle: "Chat",
    description:
      "Use this for clarifications or targeted fixes. Import the actual stage JSON in step 5. Name the shot when a change is shot-specific.",
  },
  {
    id: "step-output",
    number: 5,
    title: "Bring the result back",
    shortTitle: "Import",
    description:
      "Validate or import the stage-output JSON, then attach any downloaded file. Record where it came from and what rights apply.",
  },
  {
    id: "step-shots",
    number: 6,
    title: "Review the shotlist",
    shortTitle: "Shots",
    description:
      "Keep stable shot IDs, copy per-shot prompts, and revise only the shots that need work.",
  },
  {
    id: "step-package",
    number: 7,
    title: "Assemble, review, and package",
    shortTitle: "Package",
    description:
      "Build a local preview, inspect the actual media, then create a portable package with checksums.",
  },
  {
    id: "step-rights",
    number: 8,
    title: "Record rights and disclosure",
    shortTitle: "Rights",
    description:
      "Record the facts about disclosure, voice consent, music, images, attribution, and third-party sources.",
  },
  {
    id: "step-approvals",
    number: 9,
    title: "Record human approvals",
    shortTitle: "Approvals",
    description:
      "Only check what you actually reviewed. Approval is a human decision, not independent verification.",
  },
  {
    id: "step-outputs",
    number: 10,
    title: "Review saved outputs",
    shortTitle: "Outputs",
    description:
      "Everything returned by the external app appears here with source, rights, and approval status.",
  },
];

export const STEP_BY_ID = Object.fromEntries(STEPS.map((step) => [step.id, step]));

export interface AppOption {
  value: string;
  label: string;
  short: string;
  description: string;
}

export const APP_OPTIONS: AppOption[] = [
  {
    value: "chatgpt",
    label: "ChatGPT",
    short: "Plan and write",
    description: "Best for research, structure, scripts, shot planning, and review notes.",
  },
  {
    value: "google-flow",
    label: "Google Flow",
    short: "Generate video manually",
    description: "Manual handoff. Download results and add the local file or URL here.",
  },
  {
    value: "runway",
    label: "Runway",
    short: "Generate video manually",
    description: "Manual handoff. Record the model, references, seed, and settings you used.",
  },
  {
    value: "google-veo",
    label: "Google Veo",
    short: "Generate video",
    description: "Use it in a supported Google product or a separately configured API.",
  },
  {
    value: "other",
    label: "Other external AI",
    short: "Record any app",
    description: "Record the app, model, exact contract/prompt, inputs, rights, and limitations.",
  },
];

export const APP_BY_VALUE = Object.fromEntries(APP_OPTIONS.map((item) => [item.value, item]));

export interface AspectOption {
  value: string;
  label: string;
  recommendation: string;
  recommended?: boolean;
}

export const ASPECT_OPTIONS: AspectOption[] = [
  {
    value: "9:16",
    label: "9:16 vertical",
    recommendation: "Reels, TikTok, Shorts",
    recommended: true,
  },
  {
    value: "16:9",
    label: "16:9 horizontal",
    recommendation: "YouTube, presentations",
  },
  {
    value: "1:1",
    label: "1:1 square",
    recommendation: "Feed posts",
  },
  {
    value: "4:5",
    label: "4:5 portrait",
    recommendation: "Instagram feed",
  },
  {
    value: "3:4",
    label: "3:4 portrait",
    recommendation: "Editorial and tablet",
  },
  {
    value: "auto",
    label: "Auto",
    recommendation: "Decide per shot",
  },
];

export interface OutputTypeOption {
  value: string;
  label: string;
  description: string;
  recommended?: boolean;
}

export const OUTPUT_TYPE_OPTIONS: OutputTypeOption[] = [
  { value: "video", label: "Video", description: "Finished video or clips", recommended: true },
  { value: "image", label: "Image", description: "Stills, mockups, or references" },
  { value: "audio", label: "Audio", description: "Voice, music, or sound design" },
  { value: "mixed", label: "Mixed", description: "Video, audio, stills, and text" },
  { value: "text", label: "Text", description: "Script, plan, or research only" },
];

export const STYLE_SUGGESTIONS = [
  "Clean product demo",
  "Warm explainer",
  "Upbeat social ad",
  "Cinematic documentary",
  "Playful animation",
  "Calm and minimal",
];

export const DURATION_PRESETS = [
  { value: 15, label: "15s", note: "Tight social cut" },
  { value: 30, label: "30s", note: "Recommended default" },
  { value: 60, label: "60s", note: "Explainer" },
  { value: 90, label: "90s", note: "Longer story" },
];

export interface ExampleBrief {
  id: string;
  label: string;
  description: string;
  prompt: string;
  style: string;
  duration: number;
  aspect: string;
}

export const EXAMPLE_BRIEFS: ExampleBrief[] = [
  {
    id: "product",
    label: "Product teaser",
    description: "A short vertical social cut with a clean product-demo feel.",
    prompt:
      "A 20-second vertical teaser for a reusable water bottle for busy students. Upbeat and clean. Show the bottle in real use; no fake claims. I will provide the logo and product photo.",
    style: "Clean product demo",
    duration: 20,
    aspect: "9:16",
  },
  {
    id: "explainer",
    label: "Factual explainer",
    description: "A sourced horizontal explainer with no invented claims.",
    prompt:
      "A 60-second horizontal explainer for new gardeners about one common watering mistake. Practical, warm, factual, and sourced. No human faces.",
    style: "Warm explainer",
    duration: 60,
    aspect: "16:9",
  },
  {
    id: "story",
    label: "Social story",
    description: "A natural, cinematic vertical story using only cleared visuals.",
    prompt:
      "A 30-second vertical social story about a community repair cafe. Cinematic but natural; show hands and tools, not identifiable faces. Use only original or licensed visuals.",
    style: "Cinematic documentary",
    duration: 30,
    aspect: "9:16",
  },
];

export const OUTPUT_KINDS = [
  "text",
  "transcript",
  "image",
  "video",
  "audio",
  "file",
  "url",
  "prompt",
];

export const AUDIO_KINDS = [
  { value: "", label: "Auto / not audio" },
  { value: "voiceover", label: "Voiceover" },
  { value: "tts", label: "TTS" },
  { value: "music", label: "Music" },
  { value: "ambience", label: "Ambience" },
  { value: "foley", label: "Foley" },
  { value: "sfx", label: "SFX" },
];

export const RIGHTS_STATUS_OPTIONS = [
  { value: "pending", label: "Pending" },
  { value: "original", label: "Original" },
  { value: "licensed", label: "Licensed" },
  { value: "public-domain", label: "Public domain" },
  { value: "generated-provider-terms", label: "Generated + provider terms" },
  { value: "approved", label: "Approved" },
  { value: "not-required", label: "Not required" },
  { value: "unknown", label: "Unknown" },
];

export const CONSENT_OPTIONS = [
  { value: "pending", label: "Pending" },
  { value: "approved", label: "Approved" },
  { value: "script-provided", label: "Script provided" },
  { value: "not-required", label: "Not required" },
  { value: "unknown", label: "Unknown" },
];

export const APPROVAL_ITEMS: Array<{
  key: keyof Approvals;
  label: string;
  description: string;
}> = [
  {
    key: "research",
    label: "Research checked",
    description: "Sources and open questions were reviewed.",
  },
  {
    key: "factual",
    label: "Facts checked",
    description: "Factual claims are separated from fiction.",
  },
  {
    key: "rights",
    label: "Rights + attribution",
    description: "Licenses, attribution, and disclosure were checked.",
  },
  {
    key: "voice_consent",
    label: "Voice / likeness consent",
    description: "Voice and image consent were checked.",
  },
  {
    key: "music",
    label: "Music rights",
    description: "Music and SFX rights were checked.",
  },
  {
    key: "visual",
    label: "Visual review",
    description: "The actual images or video were reviewed.",
  },
  {
    key: "audio",
    label: "Listening + sync",
    description: "The actual audio was heard and sync was checked.",
  },
  {
    key: "render",
    label: "Output + QA",
    description: "The exported output and technical QA were checked.",
  },
  {
    key: "captions",
    label: "Captions",
    description: "Captions and on-screen text were checked.",
  },
  {
    key: "release",
    label: "Release / disclosure",
    description: "Disclosure and release readiness were checked.",
  },
];

export const NEXT_ACTION_LABELS: Record<string, string> = {
  answer_questions: "Answer the interview",
  advance: "Advance the stage",
  produce_stage_output: "Copy the stage JSON, then import the result",
  review_or_accept: "Review and accept the returned output",
  package: "Build the final package",
  complete: "No further stage",
};

export const STAGE_STATUS_LABELS: Record<string, string> = {
  not_started: "Not started",
  in_progress: "In progress",
  output_added: "Output added",
  accepted: "Accepted",
  revision_requested: "Revision requested",
};

export const STAGE_STATUS_TONE: Record<
  string,
  "neutral" | "info" | "success" | "warning" | "danger"
> = {
  not_started: "neutral",
  in_progress: "info",
  output_added: "warning",
  accepted: "success",
  revision_requested: "danger",
};

export const DEFAULT_CREATE_FORM = {
  prompt: "",
  app: "chatgpt",
  style: "",
  duration: 30,
  aspect: "9:16",
  outputType: "video",
};

export type CreateForm = typeof DEFAULT_CREATE_FORM;
