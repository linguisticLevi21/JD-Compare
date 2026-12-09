export type ScoreRingTone = "lime" | "orange" | "danger" | "periwinkle" | "teal";

interface ScoreRingProps {
  score: number;
  label?: string;
  tone?: ScoreRingTone;
  size?: "md" | "lg";
}

const STROKE_COLORS: Record<ScoreRingTone, string> = {
  lime: "#7ED956",
  orange: "#FF7D01",
  danger: "#FF5754",
  periwinkle: "#A0BBFE",
  teal: "#18606E",
};

const TEXT_COLORS: Record<ScoreRingTone, string> = {
  // Never put lime text directly on white; pair lime stroke with dark forest text.
  lime: "text-lime-ink",
  orange: "text-orange-ink",
  danger: "text-danger-ink",
  periwinkle: "text-periwinkle-ink",
  teal: "text-teal",
};

export function ScoreRing({
  score,
  label = "Score",
  tone = "teal",
  size = "md",
}: ScoreRingProps) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const px = size === "lg" ? 156 : 112;
  const strokeWidth = size === "lg" ? 12 : 10;
  const radius = (px - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - clamped / 100);

  return (
    <div className="inline-flex flex-col items-center gap-2">
      <div
        className="relative inline-flex items-center justify-center"
        style={{ width: px, height: px }}
      >
        <svg width={px} height={px} className="-rotate-90" aria-hidden="true">
          <circle
            cx={px / 2}
            cy={px / 2}
            r={radius}
            fill="none"
            stroke="#E2E8F0"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={px / 2}
            cy={px / 2}
            r={radius}
            fill="none"
            stroke={STROKE_COLORS[tone]}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span
            className={`font-mono font-extrabold ${
              size === "lg" ? "text-3xl" : "text-2xl"
            } ${TEXT_COLORS[tone]}`}
          >
            {clamped}%
          </span>
          <span className="font-mono text-[11px] uppercase tracking-wide text-slate-500">
            {label}
          </span>
        </div>
      </div>
    </div>
  );
}
