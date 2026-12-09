import { Download } from "lucide-react";

import { Badge, Button, Card } from "../../components/ui";
import type { AnalyzeResponse } from "../../lib/api";

interface TechnicalTabProps {
  data: AnalyzeResponse;
}

export function TechnicalTab({ data }: TechnicalTabProps) {
  const metrics = data.metrics || {};
  const usage = metrics.usage_summary;
  const nodeEntries = Object.entries(metrics).filter(
    ([key, val]) =>
      key !== "usage_summary" && typeof val === "object" && val !== null
  ) as Array<[string, Record<string, unknown>]>;

  const totalExecutionMs = nodeEntries.reduce(
    (sum, [, details]) =>
      sum + (typeof details.execution_time_ms === "number" ? details.execution_time_ms : 0),
    0
  );

  const indexMetrics = (metrics.index_resume as Record<string, unknown> | undefined) || {};

  const handleExportJson = () => {
    const blob = new Blob([JSON.stringify(data, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "resumepilot_analysis.json";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <p className="font-mono text-xs uppercase text-slate-500">Executed Nodes</p>
          <p className="mt-2 font-mono text-2xl font-extrabold text-slate-900">
            {nodeEntries.length}
          </p>
        </Card>
        <Card>
          <p className="font-mono text-xs uppercase text-slate-500">Execution Time</p>
          <p className="mt-2 font-mono text-2xl font-extrabold text-slate-900">
            {totalExecutionMs.toFixed(0)} ms
          </p>
        </Card>
        <Card>
          <p className="font-mono text-xs uppercase text-slate-500">Resume Chunks</p>
          <p className="mt-2 font-mono text-2xl font-extrabold text-slate-900">
            {String(indexMetrics.total_chunks ?? "—")}
          </p>
        </Card>
      </div>

      {usage && (
        <Card className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-mono text-base font-bold text-slate-900">
              LLM Usage & Cost
            </h3>
            <Badge tone="periwinkle">
              {usage.models.join(", ") || "Configured LLM"}
            </Badge>
          </div>
          <div className="grid gap-3 sm:grid-cols-4 text-sm">
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">LLM Calls</p>
              <p className="font-mono font-bold text-slate-900">{usage.llm_calls}</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Input Tokens</p>
              <p className="font-mono font-bold text-slate-900">
                {usage.input_tokens.toLocaleString()}
              </p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Output Tokens</p>
              <p className="font-mono font-bold text-slate-900">
                {usage.output_tokens.toLocaleString()}
              </p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Est. Cost (USD)</p>
              <p className="font-mono font-bold text-slate-900">
                {usage.estimated_cost_usd !== null
                  ? `$${usage.estimated_cost_usd.toFixed(6)}`
                  : "N/A"}
              </p>
            </div>
          </div>
        </Card>
      )}

      <Card className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-mono text-base font-bold text-slate-900">
            RAG & LangGraph Pipeline
          </h3>
          <Button variant="outline" size="sm" onClick={handleExportJson}>
            <Download className="h-3.5 w-3.5" />
            Download Complete Analysis JSON
          </Button>
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            "1. extract_profile",
            "2. index_resume (Qdrant)",
            "3. analyze_job",
            "4. retrieve_evidence",
            "5. match_resume",
            "6. generate_suggestions",
          ].map((step) => (
            <Badge key={step} tone="neutral">
              {step}
            </Badge>
          ))}
        </div>
      </Card>
    </div>
  );
}
