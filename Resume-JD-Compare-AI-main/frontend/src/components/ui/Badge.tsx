import type { ReactNode } from "react";

export type BadgeTone =
  | "lime"
  | "orange"
  | "periwinkle"
  | "danger"
  | "teal"
  | "cream"
  | "neutral";

interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}

const TONE_CLASSES: Record<BadgeTone, string> = {
  lime: "bg-lime text-lime-ink border border-[#65b536]",
  orange: "bg-orange-soft text-orange-ink border border-orange/40",
  periwinkle: "bg-periwinkle-soft text-periwinkle-ink border border-periwinkle",
  danger: "bg-danger-soft text-danger-ink border border-danger/40",
  teal: "bg-teal-soft text-teal border border-teal/30",
  cream: "bg-cream text-slate-900 border border-orange/25",
  neutral: "bg-slate-100 text-slate-700 border border-slate-200",
};

export function Badge({
  tone = "neutral",
  children,
  className = "",
}: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg font-mono text-xs font-semibold ${TONE_CLASSES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
