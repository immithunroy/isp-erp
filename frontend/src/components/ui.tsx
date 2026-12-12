import { type ReactNode } from "react";
import { ApiError } from "../lib/api";
import { Card } from "./Card";
import { Spinner } from "./Spinner";
import logo from "../assets/qb-logo.png";

export function BrandMark({
  size = 26,
  withText = true,
  light = false,
  subtitle = "ISP Operations ERP",
}: {
  size?: number;
  withText?: boolean;
  light?: boolean;
  subtitle?: string;
}) {
  return (
    <div className="flex items-center gap-3">
      <div
        className={
          "flex items-center justify-center rounded-2xl " +
          (light ? "bg-white/10 ring-1 ring-white/15" : "bg-white/70 shadow-emboss-sm")
        }
        style={{ width: size + 8, height: size + 8 }}
      >
        <img src={logo} alt="Quantum Broadband" style={{ height: size, width: "auto" }} />
      </div>
      {withText && (
        <div className="leading-tight">
          <div className={"font-brand text-lg tracking-wide " + (light ? "text-white" : "text-primary-800")}>
            QUANTUM
          </div>
          <div
            className={
              "text-[11px] font-semibold uppercase tracking-[0.18em] " +
              (light ? "text-white/70" : "text-success-700")
            }
          >
            {subtitle}
          </div>
        </div>
      )}
    </div>
  );
}

export function Field({
  label,
  error,
  children,
  hint,
}: {
  label: string;
  error?: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <div className="space-y-1">
      <label className="label">{label}</label>
      {children}
      {error ? (
        <p className="text-xs text-danger-600">{error}</p>
      ) : hint ? (
        <p className="help">{hint}</p>
      ) : null}
    </div>
  );
}

export function ErrorState({ error }: { error: unknown }) {
  const msg = error instanceof ApiError ? error.detail ?? error.title : "Failed to load.";
  return <Card className="card-pad text-center text-sm text-danger-700">{msg}</Card>;
}

export function NoAccess() {
  return (
    <Card className="card-pad mx-auto max-w-2xl text-center text-sm text-gray-500">
      You don&apos;t have permission to view this page.
    </Card>
  );
}

export function LoadingState() {
  return (
    <div className="py-10 text-center text-gray-500">
      <Spinner />
    </div>
  );
}

export function EmptyState({ text }: { text: string }) {
  return <Card className="card-pad text-center text-sm text-gray-500">{text}</Card>;
}

export function PageHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <header className="page-header">
      <div className="min-w-0">
        <h1 className="page-title truncate">{title}</h1>
        {subtitle && <p className="page-subtitle">{subtitle}</p>}
      </div>
      {action}
    </header>
  );
}

export function ServerError({ error }: { error: unknown }) {
  if (!error) return null;
  const msg = error instanceof ApiError ? error.detail ?? error.title : "Something went wrong.";
  return (
    <p className="rounded-xl border border-danger-100 bg-danger-50 p-2 text-sm text-danger-700">{msg}</p>
  );
}
