import { CheckCircle2, Info, AlertTriangle, X } from "lucide-react";

export type ToastTone = "success" | "info" | "warning";

interface ToastProps {
  message: string | null;
  tone?: ToastTone;
  onDismiss: () => void;
}

const TONE_MAP: Record<ToastTone, string> = {
  success: "bg-lime text-lime-ink border-[#65b536]",
  info: "bg-periwinkle-soft text-periwinkle-ink border-periwinkle",
  warning: "bg-cream text-slate-900 border-orange/40",
};

export function Toast({ message, tone = "success", onDismiss }: ToastProps) {
  if (!message) return null;

  const Icon =
    tone === "success"
      ? CheckCircle2
      : tone === "warning"
        ? AlertTriangle
        : Info;

  return (
    <div className="fixed bottom-5 right-5 z-50 max-w-sm">
      <div
        className={`flex items-center gap-3 rounded-xl border px-4 py-3 font-mono text-xs font-semibold ${TONE_MAP[tone]}`}
        role="status"
      >
        <Icon className="h-4 w-4 shrink-0" />
        <span className="flex-1">{message}</span>
        <button
          type="button"
          onClick={onDismiss}
          className="p-0.5 rounded hover:bg-black/10 cursor-pointer"
          aria-label="Dismiss notification"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}
