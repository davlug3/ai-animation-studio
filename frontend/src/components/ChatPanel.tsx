import {
  Bot,
  ClipboardList,
  MessageSquare,
  Scissors,
  Send,
  ShieldCheck,
  Sparkles,
  User,
} from "lucide-react";
import { type FormEvent, type RefObject, useEffect, useRef } from "react";
import { formatDate } from "../lib/format";
import type { ConversationMessage, MessageMode } from "../lib/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  SectionHeader,
} from "./ui";

const QUICK_MESSAGES = [
  {
    id: "shotlist",
    label: "Shotlist JSON",
    icon: ClipboardList,
    message:
      "Invent a complete original shotlist with stable shot ids, pacing, camera, references, per-shot prompts, audio, rights, and negative constraints. Return exactly one reeler.assisted.stage-output envelope with stage=shotlist and data.shots matching the supplied schema. No prose outside the JSON.",
  },
  {
    id: "fact-check",
    label: "Fact-check",
    icon: ShieldCheck,
    message:
      "Check every factual claim in this stage against reliable sources. Separate verified facts, uncertainty, contradictions, and fiction. Do not invent citations.",
  },
  {
    id: "review",
    label: "Review checklist",
    icon: Sparkles,
    message:
      "Give me a practical review checklist for the actual returned output: prompt match, continuity, temporal artifacts, safe area, captions, audio sync, rights, and disclosure. Be specific to this project.",
  },
];

export function ChatPanel({
  messages,
  stageTitle,
  shot,
  mode,
  draft,
  onDraftChange,
  onSend,
  onRevise,
  sending,
  revising,
  messageRef,
}: {
  messages: ConversationMessage[];
  stageTitle: string;
  shot: string;
  mode: MessageMode;
  draft: string;
  onDraftChange: (value: string) => void;
  onSend: (event: FormEvent<HTMLFormElement>) => void;
  onRevise: () => void;
  sending: boolean;
  revising: boolean;
  messageRef: RefObject<HTMLTextAreaElement | null>;
}) {
  const conversationRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const node = conversationRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [messages.length]);

  return (
    <section className="section" id="step-chat" aria-labelledby="step-chat-title">
      <SectionHeader
        id="step-chat"
        step={4}
        title="Ask questions and request revisions"
        description="Use this for clarifications or targeted fixes. Chat replies are guidance; import the actual stage output JSON in step 5. Name the shot when a change is shot-specific; accepted shots should stay unchanged."
        aside={
          <Badge tone={mode === "in_chat" ? "accent" : "neutral"} icon={MessageSquare}>
            {mode === "in_chat" ? "In-chat mode" : "Handoff mode"}
          </Badge>
        }
      />

      <Card className="chat-card">
        {messages.length ? (
          <div
            className="conversation"
            ref={conversationRef}
            role="log"
            aria-label="Conversation"
            aria-live="polite"
          >
            {messages.map((message, index) => {
              const isUser = message.role === "user";
              return (
                <article
                  key={`${message.created || "message"}-${index}`}
                  className={`message ${isUser ? "message--user" : "message--assistant"}`}
                >
                  <div className="message__meta">
                    <span className="message__author">
                      {isUser ? (
                        <User size={14} aria-hidden="true" />
                      ) : (
                        <Bot size={14} aria-hidden="true" />
                      )}
                      {isUser ? "You" : "Guide"}
                    </span>
                    {message.stage ? <Badge tone="neutral">{message.stage}</Badge> : null}
                    {message.source && message.source !== "local-guide" ? (
                      <Badge tone="info">{message.source}</Badge>
                    ) : null}
                    <span>{formatDate(message.created)}</span>
                  </div>
                  <p>{message.content}</p>
                </article>
              );
            })}
          </div>
        ) : (
          <EmptyState
            icon={MessageSquare}
            title="No conversation yet"
            action={<span className="muted-copy">Start with the current stage, {stageTitle}.</span>}
          >
            <p>Talk through requirements, corrections, and targeted revisions here.</p>
          </EmptyState>
        )}

        <div className="quick-message-row" aria-label="Quick messages">
          {QUICK_MESSAGES.map((quick) => {
            const Icon = quick.icon;
            return (
              <button
                key={quick.id}
                type="button"
                className="choice-chip"
                onClick={() => onDraftChange(quick.message)}
              >
                <Icon size={14} aria-hidden="true" />
                {quick.label}
              </button>
            );
          })}
        </div>

        <form className="chat-form" onSubmit={onSend}>
          <div className="field">
            <label htmlFor="chat-message">
              Message <span className="muted-copy">— stage: {stageTitle}</span>
            </label>
            <textarea
              id="chat-message"
              ref={messageRef}
              value={draft}
              onChange={(event) => onDraftChange(event.target.value)}
              placeholder="Example: Revise shot_03 only. Keep the same voice and product, but make the camera slower."
              rows={4}
              onKeyDown={(event) => {
                if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
            />
            <p className="field__hint">
              Press Ctrl/⌘ + Enter to send. Revisions snapshot the session before
              changing approvals. A chat reply does not enter the session until
              you validate and import its stage JSON in step 5.
            </p>
          </div>
          <div className="chat-form__actions">
            <Button
              type="submit"
              variant="primary"
              icon={Send}
              loading={sending}
              disabled={!draft.trim()}
            >
              Send message
            </Button>
            <Button
              variant="secondary"
              icon={Scissors}
              onClick={onRevise}
              loading={revising}
              disabled={!draft.trim()}
            >
              Request targeted revision
            </Button>
            {shot ? <Badge tone="accent">Revision target: {shot}</Badge> : null}
          </div>
        </form>
      </Card>
    </section>
  );
}
