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
  "Editorial fashion",
  "Retro film",
  "Futuristic tech",
  "Soft lifestyle",
  "Gritty handheld",
  "Bright stop-motion",
  "Premium studio",
  "Paper cut-out",
  "Natural light",
  "Graphic motion",
  "Vintage newsreel",
  "Cozy home",
  "Bold typographic",
  "Quiet observational",
];

export const DURATION_PRESETS = [
  { value: 10, label: "10s", note: "Single idea" },
  { value: 15, label: "15s", note: "Tight social cut" },
  { value: 20, label: "20s", note: "Quick teaser" },
  { value: 30, label: "30s", note: "Recommended default" },
  { value: 45, label: "45s", note: "Short explainer" },
  { value: 60, label: "60s", note: "Explainer" },
  { value: 90, label: "90s", note: "Longer story" },
  { value: 120, label: "2m", note: "Mini documentary" },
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
  {
    id: "launch",
    label: "Quiet launch film",
    description: "An understated launch piece built around one product detail.",
    prompt:
      "A 30-second vertical launch film for a small indie skincare brand. Calm, tactile, and premium. Show texture and packaging only; no before/after or medical claims. Use only cleared visuals and music.",
    style: "Premium studio",
    duration: 30,
    aspect: "9:16",
  },
  {
    id: "tutorial",
    label: "Practical tutorial",
    description: "A short horizontal walkthrough with clear on-screen steps.",
    prompt:
      "A 45-second horizontal tutorial for a free budgeting app. Show three simple steps with readable on-screen text and a calm voiceover. No financial promises or invented statistics.",
    style: "Clean product demo",
    duration: 45,
    aspect: "16:9",
  },
  {
    id: "nonprofit",
    label: "Community appeal",
    description: "A warm local appeal that avoids identifiable faces.",
    prompt:
      "A 30-second vertical awareness piece for a neighborhood tool library. Warm, practical, and local. Show hands, tools, and shared workspaces, not identifiable faces. No invented impact numbers.",
    style: "Quiet observational",
    duration: 30,
    aspect: "9:16",
  },
  {
    id: "travel",
    label: "Travel mood piece",
    description: "A slow, atmospheric vertical piece with natural sound.",
    prompt:
      "A 20-second vertical travel mood piece for a coastal train route. Slow observational pacing, natural light, and ambient sound. No identifiable passengers and no third-party logos.",
    style: "Natural light",
    duration: 20,
    aspect: "9:16",
  },
  {
    id: "food",
    label: "Recipe teaser",
    description: "A tight vertical food teaser focused on process and texture.",
    prompt:
      "A 30-second vertical recipe teaser for a one-pan dinner. Show ingredients, hands, and texture in natural light. Keep the steps realistic and leave room for a caption-safe area. No health claims.",
    style: "Cozy home",
    duration: 30,
    aspect: "9:16",
  },
];

export type SuggestionMode = "replace" | "append";

export interface Suggestion {
  id: string;
  label: string;
  detail: string;
  prompt?: string;
  style?: string;
  duration?: number;
  aspect?: string;
  outputType?: string;
  mode?: SuggestionMode;
}

export interface SuggestionGroup {
  id: string;
  label: string;
  description: string;
  items: Suggestion[];
}

const HOOK_SUGGESTIONS = [
  "Opening: start with the result, then show the process.",
  "Opening: begin on one small, specific detail.",
  "Opening: use a single continuous camera move.",
  "Opening: lead with a surprising comparison.",
  "Opening: open on hands doing the work.",
  "Opening: start with a quiet ambient moment before the first cut.",
  "Opening: use one bold on-screen statement.",
  "Opening: begin with a before/after cut.",
  "Opening: open on a character entering frame from the side.",
  "Opening: start with a timer or countdown.",
  "Opening: lead with a familiar frustration.",
  "Opening: make the first frame work with the sound off.",
];

const AUDIENCE_SUGGESTIONS = [
  "Audience: busy students.",
  "Audience: first-time buyers.",
  "Audience: small business owners.",
  "Audience: new gardeners.",
  "Audience: remote workers.",
  "Audience: parents of young children.",
  "Audience: local community members.",
  "Audience: hobbyist makers.",
];

const CONSTRAINT_SUGGESTIONS = [
  "Constraint: no recognizable faces.",
  "Constraint: no invented facts or statistics.",
  "Constraint: no third-party logos without clearance.",
  "Constraint: keep captions inside the safe area.",
  "Constraint: use only original or licensed music.",
  "Constraint: no medical or financial claims.",
  "Constraint: keep the product label readable.",
  "Constraint: avoid rapid flashing or strobe.",
  "Constraint: leave room for a disclosure line.",
  "Constraint: keep the edit under the requested length.",
];

export const SUGGESTION_GROUPS: SuggestionGroup[] = [
  {
    id: "briefs",
    label: "Starter briefs",
    description: "Complete editable briefs that fill the whole setup form.",
    items: EXAMPLE_BRIEFS.map((example) => ({
      id: `brief-${example.id}`,
      label: example.label,
      detail: example.description,
      prompt: example.prompt,
      style: example.style,
      duration: example.duration,
      aspect: example.aspect,
      mode: "replace",
    })),
  },
  {
    id: "styles",
    label: "Visual styles",
    description: "Set the style field, then keep editing the brief.",
    items: STYLE_SUGGESTIONS.map((style, index) => ({
      id: `style-${index}`,
      label: style,
      detail: "Set the style field.",
      style,
      mode: "replace",
    })),
  },
  {
    id: "hooks",
    label: "Opening hooks",
    description: "Append a direction for the first few seconds.",
    items: HOOK_SUGGESTIONS.map((prompt, index) => ({
      id: `hook-${index}`,
      label: prompt.replace(/^Opening: /, ""),
      detail: "Append an opening direction to the brief.",
      prompt,
      mode: "append",
    })),
  },
  {
    id: "audiences",
    label: "Audiences",
    description: "Append a specific audience to the brief.",
    items: AUDIENCE_SUGGESTIONS.map((prompt, index) => ({
      id: `audience-${index}`,
      label: prompt.replace(/^Audience: /, ""),
      detail: "Append an audience line to the brief.",
      prompt,
      mode: "append",
    })),
  },
  {
    id: "constraints",
    label: "Constraints",
    description: "Append a hard production or rights constraint.",
    items: CONSTRAINT_SUGGESTIONS.map((prompt, index) => ({
      id: `constraint-${index}`,
      label: prompt.replace(/^Constraint: /, ""),
      detail: "Append a constraint line to the brief.",
      prompt,
      mode: "append",
    })),
  },
];

export type SuggestionFocus = "briefs" | "styles" | "hooks" | "audiences" | "constraints";

export const SUGGESTION_FOCUSES: Array<{
  value: SuggestionFocus;
  label: string;
  hint: string;
}> = [
  {
    value: "briefs",
    label: "Full briefs",
    hint: "Complete editable briefs with prompt, style, length, and aspect.",
  },
  {
    value: "styles",
    label: "Styles",
    hint: "Short visual-style names for the style field.",
  },
  {
    value: "hooks",
    label: "Opening hooks",
    hint: "Opening directions to append to the brief.",
  },
  {
    value: "audiences",
    label: "Audiences",
    hint: "Specific audience lines to append.",
  },
  {
    value: "constraints",
    label: "Constraints",
    hint: "Rights, safety, or production limits to append.",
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
