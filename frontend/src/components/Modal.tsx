import { type ReactNode, useEffect } from "react";

export interface ModalProps {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
  size?: "sm" | "md" | "lg";
}

const sizeClasses: Record<NonNullable<ModalProps["size"]>, string> = {
  sm: "max-w-sm",
  md: "max-w-lg",
  lg: "max-w-3xl",
};

export function Modal({ open, title, onClose, children, footer, size = "md" }: ModalProps) {
  useEffect(() => {
    if (!open) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="z-modal fixed inset-0 flex items-center justify-center p-4">
      <div
        className="absolute inset-0 bg-black/40 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={
          "relative z-10 w-full rounded-2xl border border-white/75 bg-white/90 shadow-emboss backdrop-blur-xl " + sizeClasses[size]
        }
      >
        <div className="flex items-center justify-between border-b border-white/70 px-5 py-4">
          <h2 className="font-brand text-base text-gray-900">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            className="btn btn-ghost btn-icon p-1.5 text-gray-400 hover:text-gray-700"
            aria-label="Close"
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 16 16"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path d="M3 3l10 10M13 3L3 13" strokeLinecap="round" />
            </svg>
          </button>
        </div>
        <div className="max-h-[calc(92vh-7.5rem)] overflow-y-auto px-5 py-4">{children}</div>
        {footer && (
          <div className="flex items-center justify-end gap-2 border-t border-white/70 px-5 py-4">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}