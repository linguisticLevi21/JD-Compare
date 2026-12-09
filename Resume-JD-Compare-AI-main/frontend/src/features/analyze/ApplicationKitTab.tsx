import { useMutation } from "@tanstack/react-query";
import { Copy, Download, Mail } from "lucide-react";
import { useState } from "react";

import {
  Badge,
  Button,
  Card,
  ErrorBanner,
  Input,
  Skeleton,
} from "../../components/ui";
import {
  generateEmail,
  type AnalyzeResponse,
  type ApplicationEmail,
} from "../../lib/api";

interface ApplicationKitTabProps {
  analysis: AnalyzeResponse;
  onCopy: (text: string, label: string) => void;
}

export function ApplicationKitTab({ analysis, onCopy }: ApplicationKitTabProps) {
  const [recipient, setRecipient] = useState("");
  const [generated, setGenerated] = useState<ApplicationEmail | null>(null);

  const mutation = useMutation({
    mutationFn: () =>
      generateEmail({
        recipient: recipient.trim(),
        candidate_profile: analysis.candidate,
        job_profile: analysis.job,
        matching_result: analysis.matching,
      }),
    onSuccess: (res) => {
      setGenerated(res.application_email);
    },
  });

  const handleDownload = () => {
    if (!generated) return;
    const text = `To: ${generated.recipient}\nSubject: ${generated.subject}\n\n${generated.email_body}`;
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "application_email.txt";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-mono text-base font-bold text-slate-900">
              Prepare Application Email
            </h3>
            <p className="text-xs text-slate-500">
              Drafts a grounded email from your profile; never sends automatically.
            </p>
          </div>
          <Badge tone="periwinkle">
            {analysis.job.job_title || "Target Role"}
          </Badge>
        </div>

        <div className="grid gap-4 md:grid-cols-[1fr_auto] md:items-end">
          <Input
            id="recruitment-email"
            type="email"
            label="Company Recruitment Email"
            value={recipient}
            onChange={(event) => setRecipient(event.target.value)}
            placeholder="careers@company.com"
          />
          <Button
            disabled={!recipient.trim() || mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            <Mail className="h-4 w-4" />
            {mutation.isPending ? "Drafting..." : "Generate Application Email"}
          </Button>
        </div>
      </Card>

      {mutation.isError && (
        <ErrorBanner
          title="Email generation failed"
          message={mutation.error.message}
        />
      )}

      {mutation.isPending && (
        <Card className="space-y-3">
          <Skeleton className="h-5 w-48" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-24 w-full" />
        </Card>
      )}

      {generated && !mutation.isPending && (
        <Card className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
            <h4 className="font-mono text-sm font-bold text-slate-900">
              Generated Draft
            </h4>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => onCopy(generated.email_body, "Email body copied")}
              >
                <Copy className="h-3.5 w-3.5" />
                Copy body
              </Button>
              <Button variant="secondary" size="sm" onClick={handleDownload}>
                <Download className="h-3.5 w-3.5" />
                Download .txt
              </Button>
            </div>
          </div>

          <div className="space-y-2 text-sm">
            <p>
              <strong className="font-mono text-xs uppercase text-slate-500 mr-2">
                To:
              </strong>
              {generated.recipient}
            </p>
            <p>
              <strong className="font-mono text-xs uppercase text-slate-500 mr-2">
                Subject:
              </strong>
              {generated.subject}
            </p>
          </div>

          <pre className="whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-4 font-sans text-sm text-slate-800">
            {generated.email_body}
          </pre>

          {generated.key_highlights.length > 0 && (
            <div className="space-y-2">
              <p className="font-mono text-xs font-bold uppercase text-slate-600">
                Key Highlights Used
              </p>
              <div className="flex flex-wrap gap-2">
                {generated.key_highlights.map((item, idx) => (
                  <Badge key={idx} tone="teal">
                    {item}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
