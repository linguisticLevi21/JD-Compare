import { Badge, Card } from "../../components/ui";
import type { CandidateProfile } from "../../lib/api";

interface MyProfileTabProps {
  candidate: CandidateProfile;
}

export function MyProfileTab({ candidate }: MyProfileTabProps) {
  return (
    <div className="space-y-5">
      <div className="grid gap-5 md:grid-cols-2">
        <Card className="space-y-2 text-sm text-slate-700">
          <h3 className="font-mono text-base font-bold text-slate-900">
            Personal Information
          </h3>
          <p><strong>Name:</strong> {candidate.name || "—"}</p>
          <p><strong>Email:</strong> {candidate.email || "—"}</p>
          <p><strong>Phone:</strong> {candidate.phone || "—"}</p>
          <p><strong>Location:</strong> {candidate.location || "—"}</p>
        </Card>

        <Card className="space-y-3">
          <h3 className="font-mono text-base font-bold text-slate-900">
            Education
          </h3>
          {candidate.education.length > 0 ? (
            candidate.education.map((edu, idx) => (
              <div key={idx} className="border-l-2 border-teal pl-3 text-sm">
                <p className="font-semibold text-slate-900">{edu.degree}</p>
                <p className="text-xs text-slate-600">
                  {edu.institution} · {edu.graduation_year}
                  {edu.grade ? ` · ${edu.grade}` : ""}
                </p>
              </div>
            ))
          ) : (
            <p className="text-sm text-slate-500">No education entries found.</p>
          )}
        </Card>
      </div>

      <Card className="space-y-3">
        <h3 className="font-mono text-base font-bold text-slate-900">
          Professional Experience
        </h3>
        {candidate.experience.length > 0 ? (
          candidate.experience.map((exp, idx) => (
            <details
              key={idx}
              open={idx === 0}
              className="rounded-xl border border-slate-200 bg-slate-50 p-4"
            >
              <summary className="cursor-pointer font-mono text-sm font-bold text-slate-900">
                {exp.role || "Role"} · {exp.company || "Company"}{" "}
                <span className="font-normal text-xs text-slate-500">
                  ({exp.duration})
                </span>
              </summary>
              <ul className="mt-2.5 space-y-1.5 text-sm text-slate-700 list-disc pl-5">
                {exp.responsibilities.map((item, rIdx) => (
                  <li key={rIdx}>{item}</li>
                ))}
              </ul>
            </details>
          ))
        ) : (
          <p className="text-sm text-slate-500">No work experience entries extracted.</p>
        )}
      </Card>

      {candidate.projects.length > 0 && (
        <Card className="space-y-3">
          <h3 className="font-mono text-base font-bold text-slate-900">
            Projects
          </h3>
          <div className="grid gap-3 md:grid-cols-2">
            {candidate.projects.map((project, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-slate-200 p-4 space-y-2"
              >
                <p className="font-mono text-sm font-bold text-slate-900">
                  {project.name}
                </p>
                <p className="text-xs text-slate-600 leading-relaxed">
                  {project.description}
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {project.technologies.map((tech) => (
                    <Badge key={tech} tone="periwinkle">
                      {tech}
                    </Badge>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      <Card>
        <h3 className="font-mono text-base font-bold text-slate-900">
          Extracted Technical Skills
        </h3>
        <div className="mt-3 flex flex-wrap gap-2">
          {candidate.skills.map((skill) => (
            <Badge key={skill} tone="teal">
              {skill}
            </Badge>
          ))}
        </div>
      </Card>
    </div>
  );
}
