export type MessageRole = "user" | "assistant";

export interface ConversationMessage {
  role: MessageRole;
  content: string;
  created?: number;
  stage?: string;
  source?: string;
  prompt?: string;
}

export interface Stage {
  id: string;
  title: string;
  purpose?: string;
  output?: string;
  app?: string;
  status?: string;
  outputs?: string[];
  notes?: string;
}

export interface Output {
  id: string;
  created?: number;
  stage?: string;
  shot?: string | null;
  kind?: string;
  content?: string | null;
  path?: string | null;
  source_url?: string | null;
  provider?: string;
  model?: string | null;
  rights?: string;
  consent?: string;
  source?: string | null;
  notes?: string | null;
  approved?: boolean;
  approved_at?: number | null;
  approval_note?: string | null;
  visual_approval?: string;
  factual_verification?: string;
  artifact_verification?: string;
  renderer?: string;
  blender_used?: boolean;
  audio_kind?: string | null;
  sha256?: string;
  bytes?: number;
  url?: string | null;
  probe?: Record<string, unknown>;
  shotlist_import_error?: string;
  contract?: string;
  contract_version?: number;
  contract_status?: string;
  stage_data?: unknown;
}

export interface ContractErrorItem {
  path: string;
  code: string;
  message: string;
}

export interface ContractCoverageStage {
  outputs?: number;
  contract_valid?: number;
  unvalidated?: number;
  legacy?: number;
}

export interface ContractCoverage {
  contract?: string;
  contract_version?: number;
  outputs_total?: number;
  contract_valid?: number;
  unvalidated?: number;
  legacy?: number;
  stages?: Record<string, ContractCoverageStage>;
}

export interface StageValidationResult {
  ok: boolean;
  stage: string;
  contract: string;
  contract_version: number;
  status: string;
  summary: string;
  shot_count?: number;
  stage_data?: unknown;
  envelope?: Record<string, unknown>;
}

export interface ShotDetail {
  id?: string;
  shot_id?: string;
  shot_number?: number;
  title?: string;
  purpose?: string;
  duration_seconds?: number;
  camera?: string;
  location?: string;
  characters?: string[];
  action?: string;
  audio?: string;
  negative?: string;
  reference_images?: string[];
  prompt?: string;
  [key: string]: unknown;
}

export interface Shot {
  shot: string;
  shot_number?: number;
  title?: string;
  prompt?: string;
  shot_detail?: ShotDetail;
  stage_title?: string;
  app_name?: string;
  status?: string;
  message?: string;
  [key: string]: unknown;
}

export interface ShotApproval {
  status?: string;
  output_ids?: string[];
  approved_at?: number | null;
  reviewer?: string;
}

export interface RightsThirdParty {
  name?: string;
  license?: string;
  source?: string;
}

export interface Rights {
  status?: string;
  third_party?: Array<RightsThirdParty | string>;
  attribution?: Array<string | Record<string, unknown>>;
  voice_consent?: string;
  music_license?: string;
  image_video_rights?: string;
  disclosure?: string;
  ai_disclosure?: boolean | null;
  disclosure_text?: string;
}

export interface Approvals {
  research?: boolean;
  factual?: boolean;
  rights?: boolean;
  voice_consent?: boolean;
  visual?: boolean;
  audio?: boolean;
  render?: boolean;
  captions?: boolean;
  release?: boolean;
  music?: boolean;
}

export interface ReplyAnswer {
  value?: unknown;
  stage?: string;
  answered?: number;
}

export interface Session {
  id: string;
  created?: number;
  updated?: number;
  mode?: string;
  renderer?: string;
  blender_used?: boolean;
  app: string;
  app_profile?: Record<string, string>;
  prompt?: string;
  goal?: string;
  style?: string;
  duration_seconds?: number;
  aspect_ratio?: string;
  output_type?: string;
  brief?: Record<string, unknown>;
  answers?: Record<string, ReplyAnswer>;
  shot_approvals?: Record<string, ShotApproval>;
  reviewer?: string;
  reviewed_at?: number | null;
  current_stage: string;
  stages: Stage[];
  conversation: ConversationMessage[];
  outputs: Output[];
  rights: Rights;
  approvals: Approvals;
  shots: Shot[];
  revision_requests?: Array<Record<string, unknown>>;
  review_page?: string | null;
}

export interface Question {
  id: string;
  field?: string;
  question: string;
  type: "text" | "choice" | "number" | "boolean" | string;
  required?: boolean;
  options?: string[];
  help?: string;
  example?: string;
  suggestions?: string[];
  answer?: unknown;
  status?: string;
}

export interface QuestionsResult {
  stage: string;
  questions: Question[];
  missing_required: Question[];
  complete: boolean;
  next_question?: Question | null;
}

export interface NextOutputRef {
  id?: string;
  shot?: string | null;
  kind?: string;
  stage?: string;
}

export interface NextStep {
  action: string;
  stage?: string;
  next_stage?: string;
  message?: string;
  questions?: QuestionsResult;
  prompt?: string;
  output_contract?: string;
  schema?: unknown;
  outputs?: NextOutputRef[];
}

export interface Evaluation {
  mode?: string;
  renderer?: string;
  blender_used?: boolean;
  checks?: Record<string, boolean>;
  blockers?: string[];
  ready_to_publish?: boolean;
  release_gate?: string;
  release_checks?: Record<string, unknown>;
  release_blockers?: Array<Record<string, unknown>>;
  visual_approval?: string;
  factual_approval?: string;
  rights_approval?: string;
  shot_approvals?: Record<string, ShotApproval>;
  reviewer?: string | null;
  notes?: string[];
  release?: Record<string, unknown>;
  contract_coverage?: ContractCoverage;
  session?: Session;
}

export interface AssistedDocument {
  id: string;
  session: Session;
  evaluation: Evaluation;
  questions: QuestionsResult;
  next: NextStep;
  review_url?: string | null;
}

export interface PromptPack {
  stage: string;
  title: string;
  app: string;
  app_name: string;
  setup: string;
  handoff: string;
  prompt: string;
  copy_prompt?: string;
  output_contract?: string;
  input?: Record<string, unknown>;
  response_schema?: unknown;
  schema?: unknown;
  shot?: ShotDetail | null;
  per_shot?: boolean;
  mode?: string;
  questions?: QuestionsResult;
  limitations?: string;
}

export interface PackageResult {
  url: string;
  release_gate?: string;
  ready_to_publish?: boolean;
  [key: string]: unknown;
}

export interface OutputFormState {
  stage: string;
  kind: string;
  shot: string;
  audioKind: string;
  content: string;
  jsonPath: string;
  path: string;
  sourceUrl: string;
  provider: string;
  model: string;
  source: string;
  rights: string;
  consent: string;
  notes: string;
}

export type MessageMode = "handoff" | "in_chat";
