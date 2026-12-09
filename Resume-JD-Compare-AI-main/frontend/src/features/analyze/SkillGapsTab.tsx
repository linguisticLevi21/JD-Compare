import { Badge, Card } from "../../components/ui";
import type { MatchingResult, ResumeSuggestions } from "../../lib/api";

interface SkillGapsTabProps {
  matching: MatchingResult;
  suggestions: ResumeSuggestions;
}

export function SkillGapsTab({ matching, suggestions }: SkillGapsTabProps) {
  return (
    <div className="space-y-5">
      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <h3 className="font-mono text-base font-bold text-danger-ink">
            Missing Skills ({matching.missing_skills.length})
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            No clear evidence found in your resume.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {matching.missing_skills.length > 0 ? (
              matching.missing_skills.map((skill) => (
                <Badge key={skill} tone="danger">
                  {skill}
                </Badge>
              ))
            ) : (
              <Badge tone="lime">No missing skills identified</Badge>
            )}
          </div>
        </Card>

        <Card>
          <h3 className="font-mono text-base font-bold text-orange-ink">
            Partial Matches ({matching.partially_matched_skills.length})
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            Listed in skills or academics, needs project/work proof.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {matching.partially_matched_skills.length > 0 ? (
              matching.partially_matched_skills.map((skill) => (
                <Badge key={skill} tone="orange">
                  {skill}
                </Badge>
              ))
            ) : (
              <p className="text-sm text-slate-500">None flagged.</p>
            )}
          </div>
        </Card>
      </div>

      <Card>
        <h3 className="font-mono text-base font-bold text-slate-900">
          Demonstrated / Matched Skills ({matching.matched_skills.length})
        </h3>
        <div className="mt-3 flex flex-wrap gap-2">
          {matching.matched_skills.length > 0 ? (
            matching.matched_skills.map((skill) => (
              <Badge key={skill} tone="lime">
                {skill}
              </Badge>
            ))
          ) : (
            <p className="text-sm text-slate-500">
              No skills directly demonstrated in experience or projects.
            </p>
          )}
        </div>
      </Card>

      {suggestions.missing_requirements.length > 0 && (
        <Card>
          <h3 className="font-mono text-base font-bold text-slate-900">
            What Should You Work On?
          </h3>
          <ul className="mt-3 space-y-2 text-sm text-slate-700 list-disc pl-5">
            {suggestions.missing_requirements.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
