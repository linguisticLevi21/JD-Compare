interface HeroProps {
  eyebrow: string;
  title: string;
  subtitle: string;
}

export function Hero({ eyebrow, title, subtitle }: HeroProps) {
  return (
    <section className="relative overflow-hidden py-8 md:py-12">
      {/* Flat geometric SVG shapes in top-right (hidden on mobile) */}
      <div
        className="hidden md:block pointer-events-none absolute right-0 top-2"
        aria-hidden="true"
      >
        <svg
          width="220"
          height="140"
          viewBox="0 0 220 140"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          {/* Donut ring */}
          <circle
            cx="164"
            cy="52"
            r="34"
            stroke="#7ED956"
            strokeWidth="16"
          />
          {/* Solid circle */}
          <circle cx="96" cy="40" r="18" fill="#FF7D01" />
          {/* Quarter circle */}
          <path d="M164 134 A46 46 0 0 1 210 88 L210 134 Z" fill="#A0BBFE" />
          {/* Accent dot */}
          <circle cx="122" cy="102" r="12" fill="#18606E" />
          <circle cx="72" cy="86" r="8" fill="#FFEBD0" />
        </svg>
      </div>

      <div className="relative max-w-3xl space-y-3">
        <span className="inline-block rounded-lg bg-navy-800 border border-teal/50 px-3 py-1 font-mono text-xs font-semibold text-periwinkle">
          {eyebrow}
        </span>
        <h1 className="font-mono text-2xl md:text-4xl font-extrabold tracking-tight text-white">
          {title}
        </h1>
        <p className="text-sm md:text-base text-slate-300 leading-relaxed max-w-2xl">
          {subtitle}
        </p>
      </div>
    </section>
  );
}
