import { Copy } from "lucide-react";

import { Badge, Button, Card } from "../../components/ui";
import type { ResumeSuggestions } from "../../lib/api";

interface ImproveResumeTabProps {
  suggestions: ResumeSuggestions;
  onCopy: (text: string, label: string) => void;
}

export function ImproveResumeTab({
  suggestions,
  onCopy,
}: ImproveResumeTabProps) {
  return (
    <div className="space-y-5">
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-mono text-base font-bold text-slate-900">
            1. Professional Summary
          </h3>
          {suggestions.summary_suggestion && (
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                onCopy(suggestions.summary_suggestion, "Summary copied")
              }
            >
              <Copy className="h-3.5 w-3.5" />
              Copy summary
            </Button>
          )}
        </div>
        <p className="mt-3 text-sm text-slate-700 leading-relaxed whitespace-pre-line">
          {suggestions.summary_suggestion || "No summary suggestion generated."}
        </p>
      </Card>

      <Card>
        <h3 className="font-mono text-base font-bold text-slate-900">
          2. Skills to Highlight
        </h3>
        <div className="mt-3 flex flex-wrap gap-2">
          {suggestions.skills_to_highlight.length > 0 ? (
            suggestions.skills_to_highlight.map((skill) => (
              <Badge key={skill} tone="lime">
                {skill}
              </Badge>
            ))
          ) : (
            <p className="text-sm text-slate-500">
              No verified skills selected to highlight.
            </p>
          )}
        </div>
      </Card>

      <Card>
        <h3 className="font-mono text-base font-bold text-slate-900">
          3. Improve Experience Descriptions
        </h3>
        <div className="mt-3 space-y-3">
          {suggestions.experience_improvements.length > 0 ? (
            suggestions.experience_improvements.map((item, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-sm text-slate-800"
              >
                <span className="font-mono text-xs font-bold text-teal mr-2">
                  #{idx + 1}
                </span>
                {item}
              </div>
            ))
          ) : (
            <p className="text-sm text-slate-500">
              No grounded experience rewrites were returned.
            </p>
          )}
        </div>
      </Card>

      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <h3 className="font-mono text-base font-bold text-slate-900">
            4. Projects You Could Build
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            Future project ideas, not completed experience.
          </p>
          <ul className="mt-3 space-y-2 text-sm text-slate-700 list-disc pl-5">
            {suggestions.project_suggestions.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </Card>

        <Card>
          <h3 className="font-mono text-base font-bold text-slate-900">
            5. General Recommendations
          </h3>
          <ul className="mt-3 space-y-2 text-sm text-slate-700 list-disc pl-5">
            {suggestions.general_recommendations.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </Card>
      </div>

      {suggestions.important_note && (
        <div className="rounded-xl border border-orange/40 bg-cream px-4 py-3 text-xs text-slate-800">
          <strong className="font-mono">Note:</strong>{" "}
          {suggestions.important_note}
        </div>
      )}
    </div>
  );
}
