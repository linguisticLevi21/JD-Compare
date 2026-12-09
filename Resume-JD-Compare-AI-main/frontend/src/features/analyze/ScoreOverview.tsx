import { Badge, Card, ScoreRing, WindowCard } from "../../components/ui";
import type { AnalyzeResponse } from "../../lib/api";

interface ScoreOverviewProps {
  data: AnalyzeResponse;
}

export function ScoreOverview({ data }: ScoreOverviewProps) {
  const { candidate, job, matching } = data;
  const matched = matching.matched_skills || [];
  const partial = matching.partially_matched_skills || [];
  const missing = matching.missing_skills || [];
  const totalAssessed = matched.length + partial.length + missing.length;
  const score = Math.max(0, Math.min(100, Math.round(matching.match_score || 0)));

  const ringTone =
    score >= 70 ? "lime" : score >= 45 ? "orange" : "danger";

  return (
    <WindowCard
      address="prepops.app/analyze/compatibility"
      headerRight={<Badge tone="periwinkle">{candidate.name || "Candidate"}</Badge>}
    >
      <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1.5">
          <Badge tone="cream">Compatibility Snapshot</Badge>
          <h2 className="font-mono text-xl md:text-2xl font-extrabold text-slate-900">
            {job.job_title || "Job Position"}
          </h2>
          <p className="text-sm text-slate-600">
            {job.company || "Company not specified"} ·{" "}
            {job.location || "Location not specified"}
          </p>
          <p className="text-xs text-slate-500 pt-1">
            AI compatibility estimate only; missing evidence does not prove you lack a skill.
          </p>
        </div>

        <ScoreRing score={score} label="Match" tone={ringTone} size="md" />
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="bg-slate-50/60">
          <p className="font-mono text-xs uppercase text-slate-500">Match Score</p>
          <p className="mt-2 font-mono text-2xl font-extrabold text-slate-900">
            {score}%
          </p>
          <p className="mt-1 text-xs text-slate-600">AI-estimated compatibility</p>
        </Card>

        <Card className="bg-lime-soft/50 border-lime/40">
          <p className="font-mono text-xs uppercase text-lime-ink">Skills Matched</p>
          <p className="mt-2 font-mono text-2xl font-extrabold text-lime-ink">
            {matched.length}/{totalAssessed}
          </p>
          <p className="mt-1 text-xs text-lime-ink">Skills with resume evidence</p>
        </Card>

        <Card className="bg-orange-soft/70 border-orange/30">
          <p className="font-mono text-xs uppercase text-orange-ink">Partial Matches</p>
          <p className="mt-2 font-mono text-2xl font-extrabold text-orange-ink">
            {partial.length}
          </p>
          <p className="mt-1 text-xs text-orange-ink">Evidence can be strengthened</p>
        </Card>

        <Card className="bg-danger-soft/70 border-danger/30">
          <p className="font-mono text-xs uppercase text-danger-ink">Skill Gaps</p>
          <p className="mt-2 font-mono text-2xl font-extrabold text-danger-ink">
            {missing.length}
          </p>
          <p className="mt-1 text-xs text-danger-ink">No clear resume evidence</p>
        </Card>
      </div>
    </WindowCard>
  );
}
