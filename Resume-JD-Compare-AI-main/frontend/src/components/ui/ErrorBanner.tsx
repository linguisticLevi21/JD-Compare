import { AlertOctagon } from "lucide-react";

interface ErrorBannerProps {
  title?: string;
  message: string;
}

export function ErrorBanner({
  title = "Request failed",
  message,
}: ErrorBannerProps) {
  return (
    <div
      className="flex items-start gap-3 rounded-2xl border border-danger/40 bg-danger-soft px-4 py-3.5 text-danger-ink"
      role="alert"
    >
      <AlertOctagon className="h-5 w-5 shrink-0 mt-0.5" />
      <div className="min-w-0">
        <p className="font-mono text-xs font-bold uppercase tracking-wide">
          {title}
        </p>
        <p className="mt-0.5 text-sm break-words">{message}</p>
      </div>
    </div>
  );
}
