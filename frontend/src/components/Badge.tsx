import { type ReactNode } from "react";
import { cn } from "../lib/utils";

const SUCCESS = new Set(["paid", "active", "completed", "approved", "accepted", "ok", "open", "received", "in_progress", "in use"]);
const WARNING = new Set(["partial", "pending", "suspended", "draft", "issued-pending", "low"]);
const INFO = new Set(["sent", "issued", "viewed", "info"]);
const DANGER = new Set(["overdue", "terminated", "rejected", "reversed", "cancelled", "failed", "faulty", "closed"]);

function toneFor(children: ReactNode): string {
  const text = typeof children === "string" || typeof children === "number"
    ? String(children).trim().toLowerCase().replace(/\s+/g, "_")
    : "";
  if (SUCCESS.has(text)) return "badge-success";
  if (WARNING.has(text)) return "badge-warning";
  if (INFO.has(text)) return "badge-info";
  if (DANGER.has(text)) return "badge-danger";
  return "badge-gray";
}

export function Badge({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <span className={cn("badge", toneFor(children), className)}>
      {children}
    </span>
  );
}
