import type { ReactNode } from "react";

interface WindowCardProps {
  address: string;
  children: ReactNode;
  headerRight?: ReactNode;
  className?: string;
}

export function WindowCard({
  address,
  children,
  headerRight,
  className = "",
}: WindowCardProps) {
  return (
    <section
      className={`bg-white border border-slate-200 rounded-t-[20px] md:rounded-t-[40px] rounded-b-[20px] md:rounded-b-[28px] overflow-hidden ${className}`}
    >
      <div className="flex items-center justify-between gap-4 px-5 py-4 md:px-8 md:py-5 border-b border-divider/60 bg-white">
        <div className="flex items-center gap-2 shrink-0" aria-hidden="true">
          <span className="h-3.5 w-3.5 rounded-full bg-dot-red" />
          <span className="h-3.5 w-3.5 rounded-full bg-dot-yellow" />
          <span className="h-3.5 w-3.5 rounded-full bg-dot-green" />
        </div>
        <div className="flex items-center gap-3 min-w-0">
          {headerRight}
          <span className="font-mono text-xs md:text-sm text-slate-600 bg-white border border-slate-200 px-3 py-1 rounded-full truncate">
            {address}
          </span>
        </div>
      </div>
      <div className="p-5 md:p-8">{children}</div>
    </section>
  );
}
