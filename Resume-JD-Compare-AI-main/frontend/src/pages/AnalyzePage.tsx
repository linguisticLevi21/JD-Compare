import { useMutation } from "@tanstack/react-query";
import { BookmarkPlus, ShieldAlert, Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { Hero } from "../components/layout/Hero";
import {
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  Modal,
  Skeleton,
  Tabs,
  Toast,
  WindowCard,
} from "../components/ui";
import { AnalyzeInputCard } from "../features/analyze/AnalyzeInputCard";
import { ApplicationKitTab } from "../features/analyze/ApplicationKitTab";
import { ImproveResumeTab } from "../features/analyze/ImproveResumeTab";
import { MyProfileTab } from "../features/analyze/MyProfileTab";
import { ScoreOverview } from "../features/analyze/ScoreOverview";
import { SkillGapsTab } from "../features/analyze/SkillGapsTab";
import { TechnicalTab } from "../features/analyze/TechnicalTab";
import {
  analyzeResume,
  checkScamJd,
  createApplication,
  type AnalyzeResponse,
} from "../lib/api";

const RESULT_TABS = [
  { id: "improve", label: "Improve My Resume" },
  { id: "gaps", label: "Skill Gaps" },
  { id: "email", label: "Application Kit" },
  { id: "profile", label: "My Profile" },
  { id: "technical", label: "Technical Analysis" },
];

export function AnalyzePage() {
  const navigate = useNavigate();
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [jdText, setJdText] = useState("");
  const [activeTab, setActiveTab] = useState("improve");
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // Save to tracker modal state
  const [saveOpen, setSaveOpen] = useState(false);
  const [saveCompany, setSaveCompany] = useState("");
  const [saveRole, setSaveRole] = useState("");
  const [saveDeadline, setSaveDeadline] = useState("");
  const [saveScamRisk, setSaveScamRisk] = useState<string>("");

  const mutation = useMutation({
    mutationFn: () => {
      if (!resumeFile) {
        throw new Error("Please upload a PDF or DOCX resume.");
      }
      return analyzeResume(resumeFile, jdText);
    },
    onSuccess: (data) => {
      setAnalysis(data);
      setActiveTab("improve");
    },
  });

  const scamQuickMutation = useMutation({
    mutationFn: () => checkScamJd(jdText),
    onSuccess: (res) => {
      setSaveScamRisk(String(res.risk_score));
    },
  });

  const saveMutation = useMutation({
    mutationFn: () => {
      if (!analysis) {
        throw new Error("Run an analysis first.");
      }
      return createApplication({
        company: saveCompany.trim() || "Unspecified Company",
        role: saveRole.trim() || analysis.job.job_title || "Target Role",
        jd_text: jdText,
        match_score: Math.max(
          0,
          Math.min(100, Math.round(analysis.matching.match_score || 0))
        ),
        scam_risk: saveScamRisk.trim() ? Number(saveScamRisk) : null,
        deadline: saveDeadline.trim() || null,
        status: "Saved",
      });
    },
    onSuccess: (saved) => {
      setSaveOpen(false);
      setToastMessage(`Saved ${saved.company} — ${saved.role} to tracker`);
    },
  });

  const openSaveModal = () => {
    if (!analysis) return;
    setSaveCompany(analysis.job.company || "");
    setSaveRole(analysis.job.job_title || "");
    setSaveDeadline("");
    setSaveScamRisk("");
    setSaveOpen(true);
  };

  const handleSaveSubmit = (event: FormEvent) => {
    event.preventDefault();
    saveMutation.mutate();
  };

  const handleCopy = async (text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setToastMessage(label);
    } catch {
      setToastMessage("Unable to access clipboard.");
    }
  };

  return (
    <div className="space-y-6">
      <Hero
        eyebrow="STEP 1 · EVIDENCE-BASED MATCHING"
        title="Compare your resume against any job description."
        subtitle="Upload a PDF or DOCX resume and paste a target JD. PrepOps extracts structured evidence, retrieves relevant chunks from Qdrant, and surfaces grounded improvements."
      />

      <AnalyzeInputCard
        resumeFile={resumeFile}
        jdText={jdText}
        isLoading={mutation.isPending}
        onFileChange={setResumeFile}
        onJdChange={setJdText}
        onSubmit={() => mutation.mutate()}
      />

      {mutation.isError && (
        <ErrorBanner
          title="Analysis failed"
          message={mutation.error.message}
        />
      )}

      {mutation.isPending && (
        <WindowCard address="prepops.app/analyze/running">
          <div className="space-y-4">
            <Skeleton className="h-7 w-64" />
            <div className="grid gap-4 sm:grid-cols-4">
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
            </div>
            <Skeleton className="h-44 w-full" />
          </div>
        </WindowCard>
      )}

      {!mutation.isPending && !analysis && !mutation.isError && (
        <WindowCard address="prepops.app/analyze/preview">
          <EmptyState
            icon={<Sparkles className="h-5 w-5" />}
            title="Ready when you are"
            description="Upload your resume and paste a job description above to generate your compatibility score, skill gaps, grounded rewrites, and application email."
          />
        </WindowCard>
      )}

      {!mutation.isPending && analysis && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-end gap-3">
            <Button variant="outline" onClick={() => navigate("/applications")}>
              View Applications
            </Button>
            <Button variant="secondary" onClick={openSaveModal}>
              <BookmarkPlus className="h-4 w-4" />
              Save to tracker
            </Button>
          </div>

          <ScoreOverview data={analysis} />

          <WindowCard address={`prepops.app/analyze/${activeTab}`}>
            <Tabs
              items={RESULT_TABS}
              activeId={activeTab}
              onChange={setActiveTab}
            />

            <div className="mt-6">
              {activeTab === "improve" && (
                <ImproveResumeTab
                  suggestions={analysis.suggestions}
                  onCopy={handleCopy}
                />
              )}
              {activeTab === "gaps" && (
                <SkillGapsTab
                  matching={analysis.matching}
                  suggestions={analysis.suggestions}
                />
              )}
              {activeTab === "email" && (
                <ApplicationKitTab analysis={analysis} onCopy={handleCopy} />
              )}
              {activeTab === "profile" && (
                <MyProfileTab candidate={analysis.candidate} />
              )}
              {activeTab === "technical" && <TechnicalTab data={analysis} />}
            </div>

            <Card className="mt-6 bg-slate-50">
              <p className="font-mono text-xs font-bold uppercase text-slate-700">
                Overall Evaluation
              </p>
              <p className="mt-1.5 text-sm text-slate-700 leading-relaxed">
                {analysis.matching.overall_analysis || "No summary provided."}
              </p>
              {analysis.matching.recommendation && (
                <p className="mt-2 text-xs text-slate-600">
                  <strong>Recommendation:</strong>{" "}
                  {analysis.matching.recommendation}
                </p>
              )}
            </Card>
          </WindowCard>
        </div>
      )}

      <Modal
        open={saveOpen}
        title="Save Application to Tracker"
        onClose={() => setSaveOpen(false)}
      >
        <form onSubmit={handleSaveSubmit} className="space-y-3.5">
          {saveMutation.isError && (
            <ErrorBanner
              title="Save failed"
              message={saveMutation.error.message}
            />
          )}
          <Input
            id="save-company"
            label="Company"
            required
            value={saveCompany}
            onChange={(event) => setSaveCompany(event.target.value)}
            placeholder="Company name"
          />
          <Input
            id="save-role"
            label="Role"
            required
            value={saveRole}
            onChange={(event) => setSaveRole(event.target.value)}
            placeholder="Job title"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              id="save-deadline"
              type="date"
              label="Deadline (optional)"
              value={saveDeadline}
              onChange={(event) => setSaveDeadline(event.target.value)}
            />
            <Input
              id="save-scam-risk"
              type="number"
              min={0}
              max={100}
              label="Scam Risk (optional)"
              value={saveScamRisk}
              onChange={(event) => setSaveScamRisk(event.target.value)}
              placeholder="0-100"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <Button
              variant="outline"
              size="sm"
              disabled={scamQuickMutation.isPending || !jdText.trim()}
              onClick={() => scamQuickMutation.mutate()}
            >
              <ShieldAlert className="h-3.5 w-3.5 text-orange" />
              {scamQuickMutation.isPending
                ? "Checking..."
                : "Compute scam risk"}
            </Button>
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setSaveOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={saveMutation.isPending}>
                {saveMutation.isPending ? "Saving..." : "Save to tracker"}
              </Button>
            </div>
          </div>
        </form>
      </Modal>

      <Toast
        message={toastMessage}
        tone="success"
        onDismiss={() => setToastMessage(null)}
      />
    </div>
  );
}
