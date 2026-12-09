import { FileText, ShieldAlert, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Badge, Button, Textarea, WindowCard } from "../../components/ui";

interface AnalyzeInputCardProps {
  resumeFile: File | null;
  jdText: string;
  isLoading: boolean;
  onFileChange: (file: File | null) => void;
  onJdChange: (value: string) => void;
  onSubmit: () => void;
}

export function AnalyzeInputCard({
  resumeFile,
  jdText,
  isLoading,
  onFileChange,
  onJdChange,
  onSubmit,
}: AnalyzeInputCardProps) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  const handleFiles = (files: FileList | null) => {
    const picked = files?.[0];
    if (picked) {
      onFileChange(picked);
    }
  };

  return (
    <WindowCard address="prepops.app/analyze">
      <div className="grid gap-6 md:grid-cols-2">
        <div className="space-y-2">
          <span className="block font-mono text-xs font-semibold uppercase tracking-wide text-slate-700">
            Upload Resume (PDF or DOCX)
          </span>
          <div
            role="button"
            tabIndex={0}
            onClick={() => inputRef.current?.click()}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                inputRef.current?.click();
              }
            }}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => {
              event.preventDefault();
              setDragging(false);
              handleFiles(event.dataTransfer.files);
            }}
            className={`flex min-h-[210px] flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center transition-colors cursor-pointer ${
              dragging
                ? "border-teal bg-teal-soft"
                : "border-slate-300 bg-slate-50 hover:border-teal hover:bg-slate-100/70"
            }`}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              onChange={(event) => handleFiles(event.target.files)}
            />
            {resumeFile ? (
              <div className="space-y-2">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-lime text-lime-ink">
                  <FileText className="h-5 w-5" />
                </div>
                <p className="font-mono text-sm font-bold text-slate-900">
                  {resumeFile.name}
                </p>
                <Badge tone="teal">
                  {(resumeFile.size / 1024).toFixed(1)} KB · Click to replace
                </Badge>
              </div>
            ) : (
              <div className="space-y-2">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-periwinkle-soft text-periwinkle-ink">
                  <UploadCloud className="h-5 w-5" />
                </div>
                <p className="font-mono text-sm font-bold text-slate-900">
                  Drag & drop your resume here
                </p>
                <p className="text-xs text-slate-500">
                  or click to browse · PDF or DOCX (max 2 MB)
                </p>
              </div>
            )}
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between gap-2">
            <label
              htmlFor="analyze-jd-textarea"
              className="block font-mono text-xs font-semibold uppercase tracking-wide text-slate-700"
            >
              Job Description
            </label>
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                navigate("/scam-check", { state: { jdText } })
              }
              title="Run a scam check on this job description"
            >
              <ShieldAlert className="h-3.5 w-3.5 text-orange" />
              Scam check
            </Button>
          </div>
          <Textarea
            id="analyze-jd-textarea"
            rows={8}
            value={jdText}
            onChange={(event) => onJdChange(event.target.value)}
            placeholder="Paste the complete job description..."
          />
        </div>
      </div>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-200">
        <p className="text-xs text-slate-500">
          Your API keys stay on the server; your original resume is never altered.
        </p>
        <Button
          size="lg"
          disabled={isLoading || !resumeFile || !jdText.trim()}
          onClick={onSubmit}
        >
          {isLoading ? "Analyzing Resume..." : "Analyze My Resume"}
        </Button>
      </div>
    </WindowCard>
  );
}
