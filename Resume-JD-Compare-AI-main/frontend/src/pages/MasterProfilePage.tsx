import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Copy,
  FileText,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useRef, useState } from "react";

import { Hero } from "../components/layout/Hero";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Skeleton,
  Textarea,
  Toast,
  WindowCard,
} from "../components/ui";
import {
  deleteProfileDocument,
  listProfileDocuments,
  tailorProfileToJd,
  uploadProfileDocuments,
  type DocType,
  type TailorResponse,
} from "../lib/api";

const DOC_TYPE_OPTIONS: Array<{ value: DocType; label: string }> = [
  { value: "project_readme", label: "Project README" },
  { value: "internship_note", label: "Internship Notes" },
  { value: "certificate", label: "Certificate" },
  { value: "achievement", label: "Achievement" },
  { value: "general", label: "General Document" },
];

export function MasterProfilePage() {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [dragging, setDragging] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [docType, setDocType] = useState<DocType>("project_readme");
  const [jdText, setJdText] = useState("");
  const [tailorResult, setTailorResult] = useState<TailorResponse | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const docsQuery = useQuery({
    queryKey: ["master-profile-documents"],
    queryFn: listProfileDocuments,
  });

  const uploadMutation = useMutation({
    mutationFn: () => uploadProfileDocuments(selectedFiles, docType),
    onSuccess: (res) => {
      setSelectedFiles([]);
      setToastMessage(
        `Indexed ${res.uploaded.length} document${res.uploaded.length === 1 ? "" : "s"}`
      );
      queryClient.invalidateQueries({ queryKey: ["master-profile-documents"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (fileName: string) => deleteProfileDocument(fileName),
    onSuccess: (res) => {
      setToastMessage(`Removed ${res.deleted_file}`);
      queryClient.invalidateQueries({ queryKey: ["master-profile-documents"] });
    },
  });

  const tailorMutation = useMutation({
    mutationFn: () => tailorProfileToJd(jdText),
    onSuccess: (data) => {
      setTailorResult(data);
    },
  });

  const handleFilesPicked = (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    setSelectedFiles(Array.from(fileList));
  };

  const handleCopy = async (text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setToastMessage(label);
    } catch {
      setToastMessage("Unable to access clipboard.");
    }
  };

  const documents = docsQuery.data?.documents ?? [];

  return (
    <div className="space-y-6">
      <Hero
        eyebrow="STEP 4 · ZERO-FABRICATION EVIDENCE VAULT"
        title="Master Profile & Grounded Bullet Tailor"
        subtitle="Upload project READMEs, internship notes, certificates, and achievements into Qdrant. Tailor resume bullets to any JD using only verified snippets—missing skills become gaps instead of hallucinations."
      />

      <WindowCard address="prepops.app/profile/documents">
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-mono text-lg font-bold text-slate-900">
                Upload Evidence Documents
              </h2>
              <select
                aria-label="Document type"
                value={docType}
                onChange={(event) => setDocType(event.target.value as DocType)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 font-mono text-xs font-semibold text-slate-800 focus:border-teal focus:outline-none"
              >
                {DOC_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div
              role="button"
              tabIndex={0}
              onClick={() => fileInputRef.current?.click()}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  fileInputRef.current?.click();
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
                handleFilesPicked(event.dataTransfer.files);
              }}
              className={`flex min-h-[180px] flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center transition-colors cursor-pointer ${
                dragging
                  ? "border-teal bg-teal-soft"
                  : "border-slate-300 bg-slate-50 hover:border-teal hover:bg-slate-100/70"
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,.md,.txt,.docx"
                className="hidden"
                onChange={(event) => handleFilesPicked(event.target.files)}
              />
              <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-periwinkle-soft text-periwinkle-ink">
                <UploadCloud className="h-5 w-5" />
              </div>
              <p className="mt-2 font-mono text-sm font-bold text-slate-900">
                Drag & drop multiple files
              </p>
              <p className="mt-1 text-xs text-slate-500">
                PDF, Markdown (.md), TXT, or DOCX · Re-uploading overwrites cleanly
              </p>
            </div>

            {selectedFiles.length > 0 && (
              <div className="space-y-2">
                <div className="flex flex-wrap gap-2">
                  {selectedFiles.map((file) => (
                    <Badge key={file.name} tone="periwinkle">
                      <FileText className="h-3 w-3" />
                      {file.name}
                    </Badge>
                  ))}
                </div>
                <Button
                  disabled={uploadMutation.isPending}
                  onClick={() => uploadMutation.mutate()}
                >
                  {uploadMutation.isPending
                    ? "Indexing into master_profile..."
                    : `Upload & Index ${selectedFiles.length} File${selectedFiles.length === 1 ? "" : "s"}`}
                </Button>
              </div>
            )}

            {uploadMutation.isError && (
              <ErrorBanner
                title="Upload failed"
                message={uploadMutation.error.message}
              />
            )}
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-mono text-lg font-bold text-slate-900">
                Indexed Knowledge Base ({documents.length})
              </h2>
              <Badge tone="teal">collection: master_profile</Badge>
            </div>

            {docsQuery.isLoading && (
              <div className="space-y-2.5">
                <Skeleton className="h-14 w-full" />
                <Skeleton className="h-14 w-full" />
              </div>
            )}

            {docsQuery.isError && (
              <ErrorBanner
                title="Could not load documents"
                message={docsQuery.error.message}
              />
            )}

            {!docsQuery.isLoading && documents.length === 0 && (
              <EmptyState
                icon={<FileText className="h-5 w-5" />}
                title="No documents indexed yet"
                description="Upload project READMEs, internship notes, or certificates on the left to build your Master Profile."
              />
            )}

            {documents.length > 0 && (
              <div className="space-y-2.5 max-h-[300px] overflow-y-auto pr-1">
                {documents.map((doc) => (
                  <Card
                    key={doc.source_file}
                    className="flex items-center justify-between gap-3 p-3.5"
                  >
                    <div className="min-w-0">
                      <p className="font-mono text-sm font-bold text-slate-900 truncate">
                        {doc.source_file}
                      </p>
                      <div className="mt-1 flex flex-wrap gap-1.5">
                        <Badge tone="cream">{doc.doc_type}</Badge>
                        <Badge tone="neutral">{doc.chunk_count} chunks</Badge>
                      </div>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={deleteMutation.isPending}
                      onClick={() => deleteMutation.mutate(doc.source_file)}
                      aria-label={`Delete ${doc.source_file}`}
                    >
                      <Trash2 className="h-3.5 w-3.5 text-danger" />
                      Delete
                    </Button>
                  </Card>
                ))}
              </div>
            )}
          </div>
        </div>
      </WindowCard>

      <WindowCard address="prepops.app/profile/tailor">
        <div className="space-y-4">
          <div>
            <h2 className="font-mono text-lg font-bold text-slate-900">
              Tailor to a JD
            </h2>
            <p className="text-xs text-slate-500">
              Extracts JD requirements, retrieves matching chunks from your Master Profile, and writes bullets strictly from verified text.
            </p>
          </div>

          <Textarea
            id="tailor-jd-textarea"
            rows={6}
            value={jdText}
            onChange={(event) => setJdText(event.target.value)}
            placeholder="Paste a target job description to generate grounded, source-cited resume bullets..."
          />

          <div className="flex justify-end">
            <Button
              size="lg"
              disabled={!jdText.trim() || tailorMutation.isPending}
              onClick={() => tailorMutation.mutate()}
            >
              <Sparkles className="h-4 w-4" />
              {tailorMutation.isPending
                ? "Tailoring from Evidence..."
                : "Generate Grounded Bullets"}
            </Button>
          </div>
        </div>

        {tailorMutation.isError && (
          <div className="mt-4">
            <ErrorBanner
              title="Tailoring failed"
              message={tailorMutation.error.message}
            />
          </div>
        )}

        {tailorMutation.isPending && (
          <div className="mt-6 space-y-3">
            <Skeleton className="h-24 w-full" />
            <Skeleton className="h-24 w-full" />
          </div>
        )}

        {tailorResult && !tailorMutation.isPending && (
          <div className="mt-6 space-y-6 pt-6 border-t border-slate-200">
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-mono text-base font-bold text-slate-900">
                  Tailored Bullets ({tailorResult.bullets.length})
                </h3>
                {tailorResult.bullets.length > 0 && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      handleCopy(
                        tailorResult.bullets.map((b) => `• ${b.text}`).join("\n"),
                        "All bullets copied"
                      )
                    }
                  >
                    <Copy className="h-3.5 w-3.5" />
                    Copy all bullets
                  </Button>
                )}
              </div>

              {tailorResult.bullets.length > 0 ? (
                <div className="space-y-3">
                  {tailorResult.bullets.map((bullet, idx) => (
                    <Card key={idx} className="space-y-3">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <Badge tone="lime">{bullet.requirement}</Badge>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleCopy(bullet.text, "Bullet copied")}
                        >
                          <Copy className="h-3.5 w-3.5" />
                          Copy
                        </Button>
                      </div>

                      <p className="text-sm font-medium text-slate-900 leading-relaxed">
                        • {bullet.text}
                      </p>

                      {bullet.sources.length > 0 && (
                        <details className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5">
                          <summary className="cursor-pointer font-mono text-xs font-semibold text-teal">
                            Source ({bullet.sources[0].file} · {bullet.sources[0].section})
                          </summary>
                          <div className="mt-2.5 space-y-2">
                            {bullet.sources.map((src, sIdx) => (
                              <div
                                key={sIdx}
                                className="rounded-lg border border-slate-200 bg-white p-2.5 text-xs text-slate-700"
                              >
                                <p className="font-mono font-bold text-slate-900">
                                  {src.file} ({src.section})
                                </p>
                                <p className="mt-1 whitespace-pre-wrap text-slate-600">
                                  {src.snippet}
                                </p>
                              </div>
                            ))}
                          </div>
                        </details>
                      )}
                    </Card>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={<AlertTriangle className="h-5 w-5" />}
                  title="No supported bullets generated"
                  description="None of the extracted JD requirements met the evidence similarity threshold in your uploaded documents."
                />
              )}
            </div>

            <div className="space-y-3 pt-4 border-t border-slate-200">
              <h3 className="font-mono text-base font-bold text-danger-ink">
                Gaps — No Supporting Evidence ({tailorResult.gaps.length})
              </h3>
              {tailorResult.gaps.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {tailorResult.gaps.map((gap, idx) => (
                    <Badge key={idx} tone="orange">
                      {gap.requirement}
                    </Badge>
                  ))}
                </div>
              ) : (
                <Badge tone="lime">No skill gaps for this JD</Badge>
              )}
            </div>
          </div>
        )}
      </WindowCard>

      <Toast
        message={toastMessage}
        tone="success"
        onDismiss={() => setToastMessage(null)}
      />
    </div>
  );
}
