import { useMutation } from "@tanstack/react-query";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { useLocation } from "react-router-dom";

import { Hero } from "../components/layout/Hero";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  ScoreRing,
  Skeleton,
  Textarea,
  WindowCard,
  type BadgeTone,
  type ScoreRingTone,
} from "../components/ui";
import {
  checkScamJd,
  type ScamCheckResponse,
  type ScamFlag,
  type ScamSeverity,
  type ScamVerdict,
} from "../lib/api";

const VERDICT_RING_TONE: Record<ScamVerdict, ScoreRingTone> = {
  "Looks OK": "lime",
  "Be careful": "orange",
  "Likely scam": "danger",
};

const VERDICT_BADGE_TONE: Record<ScamVerdict, BadgeTone> = {
  "Looks OK": "lime",
  "Be careful": "orange",
  "Likely scam": "danger",
};

const SEVERITY_BADGE_TONE: Record<ScamSeverity, BadgeTone> = {
  high: "danger",
  medium: "orange",
  low: "periwinkle",
};

function highlightJdQuotes(jdText: string, flags: ScamFlag[]): ReactNode {
  const quotes = Array.from(
    new Set(flags.map((f) => f.quote).filter((q) => q && jdText.includes(q)))
  ).sort((a, b) => b.length - a.length);

  if (quotes.length === 0) {
    return jdText;
  }

  const escaped = quotes.map((q) =>
    q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
  );
  const pattern = new RegExp(`(${escaped.join("|")})`, "g");
  const parts = jdText.split(pattern);

  return parts.map((part, idx) => {
    const matched = quotes.some((q) => q === part);
    if (!matched) {
      return <span key={idx}>{part}</span>;
    }
    return (
      <mark
        key={idx}
        className="rounded bg-danger-soft text-danger-ink px-1 py-0.5 font-semibold"
      >
        {part}
      </mark>
    );
  });
}

export function ScamCheckPage() {
  const location = useLocation();
  const initialJd =
    (location.state as { jdText?: string } | null)?.jdText ?? "";

  const [jdText, setJdText] = useState(initialJd);
  const [checkedJd, setCheckedJd] = useState("");
  const [result, setResult] = useState<ScamCheckResponse | null>(null);

  useEffect(() => {
    if (initialJd && !jdText) {
      setJdText(initialJd);
    }
  }, [initialJd, jdText]);

  const mutation = useMutation({
    mutationFn: () => checkScamJd(jdText),
    onSuccess: (data) => {
      setCheckedJd(jdText);
      setResult(data);
    },
  });

  return (
    <div className="space-y-6">
      <Hero
        eyebrow="RECRUITMENT SAFETY · SCAM DETECTOR"
        title="Inspect job descriptions for scam red flags before applying."
        subtitle="Deterministic rule checks plus verbatim-verified LLM inspection surface upfront fees, WhatsApp-only recruiters, personal HR emails, fake urgency, and sensitive document requests."
      />

      <WindowCard address="prepops.app/scam-check">
        <div className="space-y-4">
          <Textarea
            id="scam-jd-input"
            label="Paste Job Description"
            rows={7}
            value={jdText}
            onChange={(event) => setJdText(event.target.value)}
            placeholder="Paste a suspicious or unfamiliar job posting here..."
          />

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-200">
            <div className="flex flex-wrap gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  setJdText(
                    "Hiring urgent Data Entry! Pay Rs 2000 registration fee, contact on WhatsApp at 9876543210. Apply in 2 hours for guaranteed placement."
                  )
                }
              >
                Load scam example
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  setJdText(
                    "Job Title: Backend Engineer\nCompany: Acme Cloud (https://acmecloud.io)\nRequirements: Python, FastAPI, PostgreSQL, Git.\nApply at careers@acmecloud.io."
                  )
                }
              >
                Load safe example
              </Button>
            </div>

            <Button
              size="lg"
              disabled={!jdText.trim() || mutation.isPending}
              onClick={() => mutation.mutate()}
            >
              <ShieldAlert className="h-4 w-4" />
              {mutation.isPending ? "Scanning JD..." : "Check for Scam Signals"}
            </Button>
          </div>
        </div>
      </WindowCard>

      {mutation.isError && (
        <ErrorBanner
          title="Scam check failed"
          message={mutation.error.message}
        />
      )}

      {mutation.isPending && (
        <WindowCard address="prepops.app/scam-check/scanning">
          <div className="space-y-4">
            <Skeleton className="h-32 w-full" />
            <Skeleton className="h-24 w-full" />
          </div>
        </WindowCard>
      )}

      {!mutation.isPending && !result && !mutation.isError && (
        <WindowCard address="prepops.app/scam-check/ready">
          <EmptyState
            icon={<ShieldCheck className="h-5 w-5" />}
            title="Paste any job posting to audit"
            description="We score deterministic patterns and LLM red flags from 0 to 100 and highlight every exact suspicious line."
          />
        </WindowCard>
      )}

      {!mutation.isPending && result && (
        <div className="space-y-6">
          <WindowCard
            address="prepops.app/scam-check/verdict"
            headerRight={
              <Badge tone={VERDICT_BADGE_TONE[result.verdict]}>
                {result.verdict}
              </Badge>
            }
          >
            <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={VERDICT_BADGE_TONE[result.verdict]}>
                    Verdict: {result.verdict}
                  </Badge>
                  <Badge tone="neutral">
                    {result.flags.length} flag
                    {result.flags.length === 1 ? "" : "s"} detected
                  </Badge>
                </div>
                <h2 className="font-mono text-2xl font-extrabold text-slate-900">
                  Risk Score: {result.risk_score}/100
                </h2>
                <p className="text-sm text-slate-600 max-w-xl">
                  {result.verdict === "Likely scam"
                    ? "Multiple high-risk indicators detected. Do not pay fees, share OTPs/Aadhaar, or move to unofficial messaging."
                    : result.verdict === "Be careful"
                      ? "Some caution indicators found. Verify the employer domain and recruiter identity before sharing details."
                      : "No strong scam indicators found in this text. Still verify the company website independently."}
                </p>
                {result.breakdown.severity_counts && (
                  <div className="flex flex-wrap gap-2 pt-1">
                    <Badge tone="danger">
                      High: {result.breakdown.severity_counts.high ?? 0}
                    </Badge>
                    <Badge tone="orange">
                      Medium: {result.breakdown.severity_counts.medium ?? 0}
                    </Badge>
                    <Badge tone="periwinkle">
                      Low: {result.breakdown.severity_counts.low ?? 0}
                    </Badge>
                  </div>
                )}
              </div>

              <ScoreRing
                score={result.risk_score}
                label="Risk"
                tone={VERDICT_RING_TONE[result.verdict]}
                size="lg"
              />
            </div>
          </WindowCard>

          <WindowCard address="prepops.app/scam-check/flags">
            <h3 className="font-mono text-lg font-bold text-slate-900">
              Flagged Evidence ({result.flags.length})
            </h3>
            <p className="mt-1 text-xs text-slate-500">
              Every flag shows its severity, source (`rule` or `llm`), and the exact line from the job description.
            </p>

            {result.flags.length > 0 ? (
              <div className="mt-4 space-y-3">
                {result.flags.map((flag, idx) => (
                  <Card key={`${flag.rule}-${idx}`} className="space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone={SEVERITY_BADGE_TONE[flag.severity]}>
                          {flag.severity.toUpperCase()}
                        </Badge>
                        <span className="font-mono text-sm font-bold text-slate-900">
                          {flag.rule}
                        </span>
                      </div>
                      <Badge tone={flag.source === "rule" ? "teal" : "periwinkle"}>
                        source: {flag.source}
                      </Badge>
                    </div>

                    <p className="text-sm text-slate-700">{flag.explanation}</p>

                    <div className="rounded-xl border border-danger/30 bg-danger-soft/60 px-3.5 py-2.5 font-mono text-xs text-danger-ink">
                      &ldquo;{flag.quote}&rdquo;
                    </div>
                  </Card>
                ))}
              </div>
            ) : (
              <div className="mt-4">
                <EmptyState
                  icon={<ShieldCheck className="h-5 w-5" />}
                  title="No red flags detected"
                  description="Neither the deterministic rules nor the LLM found suspicious claims in this posting."
                />
              </div>
            )}

            {checkedJd && (
              <div className="mt-6 space-y-2 pt-5 border-t border-slate-200">
                <h4 className="font-mono text-xs font-bold uppercase tracking-wide text-slate-600">
                  Highlighted Job Description
                </h4>
                <pre className="whitespace-pre-wrap rounded-2xl border border-slate-200 bg-slate-50 p-4 font-sans text-sm text-slate-800 leading-relaxed">
                  {highlightJdQuotes(checkedJd, result.flags)}
                </pre>
              </div>
            )}
          </WindowCard>
        </div>
      )}
    </div>
  );
}
