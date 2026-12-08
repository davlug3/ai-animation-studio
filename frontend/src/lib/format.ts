export function formatDate(value?: number | null): string {
  if (!value) return "Not recorded";
  const date = new Date(value * 1000);
  if (Number.isNaN(date.getTime())) return "Not recorded";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function formatDuration(seconds?: number): string {
  if (!seconds || seconds < 1) return "Not set";
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  return remainder ? `${minutes}m ${remainder}s` : `${minutes}m`;
}

export function formatBytes(value?: number): string {
  if (!value) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let amount = value;
  let index = 0;
  while (amount >= 1024 && index < units.length - 1) {
    amount /= 1024;
    index += 1;
  }
  return `${amount.toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

export function pretty(value?: string | null): string {
  return String(value || "pending")
    .replaceAll("_", " ")
    .replaceAll("-", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function answerText(value: unknown): string {
  if (value === true) return "true";
  if (value === false) return "false";
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "object") return JSON.stringify(value, null, 2);
  return String(value);
}

export function attributionLines(value: unknown): string {
  if (!Array.isArray(value)) return value ? String(value) : "";
  return value
    .map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object") {
        const record = item as Record<string, unknown>;
        return String(record.name || record.title || JSON.stringify(record));
      }
      return String(item);
    })
    .filter(Boolean)
    .join("\n");
}

export function thirdPartyLines(value: unknown): string {
  if (!Array.isArray(value)) return "";
  return value
    .map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object") {
        const record = item as Record<string, unknown>;
        return [record.name || "", record.license || "", record.source || ""].join(" | ");
      }
      return String(item);
    })
    .filter(Boolean)
    .join("\n");
}

export function parseAttribution(value: string): string[] {
  return value
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
}

export function parseThirdParty(
  value: string,
): Array<{ name: string; license: string; source: string }> {
  return value
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [name, license, source] = line.split("|").map((part) => part.trim());
      return {
        name: name || "",
        license: license || "pending",
        source: source || "",
      };
    });
}

export function stageLabel(stages: Array<{ id: string; title: string }>, id: string): string {
  return stages.find((stage) => stage.id === id)?.title || pretty(id);
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
