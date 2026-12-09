import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Briefcase,
  CalendarClock,
  Kanban,
  Plus,
  Table2,
  Trash2,
} from "lucide-react";
import { useState, type FormEvent } from "react";

import { Hero } from "../components/layout/Hero";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  Modal,
  Skeleton,
  Textarea,
  Toast,
  WindowCard,
  type BadgeTone,
} from "../components/ui";
import {
  APPLICATION_STATUSES,
  createApplication,
  deleteApplication,
  listApplications,
  listUpcomingDeadlines,
  updateApplication,
  type ApplicationRecord,
  type ApplicationStatus,
} from "../lib/api";

const STATUS_BADGE_TONE: Record<ApplicationStatus, BadgeTone> = {
  Saved: "periwinkle",
  Applied: "teal",
  "OA Pending": "orange",
  "OA Done": "cream",
  Interview: "lime",
  Offer: "lime",
  Rejected: "danger",
};

export function ApplicationsPage() {
  const queryClient = useQueryClient();
  const [viewMode, setViewMode] = useState<"kanban" | "table">("kanban");
  const [companyFilter, setCompanyFilter] = useState("");
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [dragOverStatus, setDragOverStatus] = useState<ApplicationStatus | null>(
    null
  );
  const [addOpen, setAddOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // Add modal form state
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState<ApplicationStatus>("Saved");
  const [deadline, setDeadline] = useState("");
  const [matchScore, setMatchScore] = useState("");
  const [scamRisk, setScamRisk] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [notes, setNotes] = useState("");
  const [jdText, setJdText] = useState("");

  const appsQuery = useQuery({
    queryKey: ["applications", companyFilter],
    queryFn: () =>
      listApplications(
        companyFilter.trim() ? { company: companyFilter.trim() } : undefined
      ),
  });

  const deadlinesQuery = useQuery({
    queryKey: ["application-deadlines"],
    queryFn: () => listUpcomingDeadlines(7, true),
  });

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["applications"] });
    queryClient.invalidateQueries({ queryKey: ["application-deadlines"] });
  };

  const createMutation = useMutation({
    mutationFn: () =>
      createApplication({
        company: company.trim(),
        role: role.trim(),
        status,
        deadline: deadline.trim() || null,
        match_score: matchScore.trim() ? Number(matchScore) : null,
        scam_risk: scamRisk.trim() ? Number(scamRisk) : null,
        source_url: sourceUrl.trim(),
        notes: notes.trim(),
        jd_text: jdText.trim(),
      }),
    onSuccess: (created) => {
      setAddOpen(false);
      setCompany("");
      setRole("");
      setStatus("Saved");
      setDeadline("");
      setMatchScore("");
      setScamRisk("");
      setSourceUrl("");
      setNotes("");
      setJdText("");
      setToastMessage(`Added ${created.company} — ${created.role}`);
      invalidateAll();
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({
      id,
      nextStatus,
    }: {
      id: string;
      nextStatus: ApplicationStatus;
    }) => updateApplication(id, { status: nextStatus }),
    onSuccess: (updated) => {
      setToastMessage(`Moved ${updated.company} to ${updated.status}`);
      invalidateAll();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => deleteApplication(id),
    onSuccess: () => {
      setToastMessage("Application removed");
      invalidateAll();
    },
  });

  const handleAddSubmit = (event: FormEvent) => {
    event.preventDefault();
    createMutation.mutate();
  };

  const applications = appsQuery.data?.applications ?? [];
  const deadlines = deadlinesQuery.data?.deadlines ?? [];

  const handleDropOnColumn = (targetStatus: ApplicationStatus) => {
    setDragOverStatus(null);
    if (!draggedId) return;
    const item = applications.find((a) => a.id === draggedId);
    setDraggedId(null);
    if (!item || item.status === targetStatus) return;
    updateMutation.mutate({ id: item.id, nextStatus: targetStatus });
  };

  return (
    <div className="space-y-6">
      <Hero
        eyebrow="STEP 5 · SQLITE PERSISTENT PIPELINE"
        title="Applications Tracker & Deadlines"
        subtitle="Track every role from Saved to Offer, drag cards across stages with full SQLite status history, and stay ahead of upcoming or overdue deadlines."
      />

      <WindowCard address="prepops.app/applications/deadlines">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div className="flex items-center gap-2">
            <CalendarClock className="h-4 w-4 text-teal" />
            <h2 className="font-mono text-base font-bold text-slate-900">
              Upcoming Deadlines (Next 7 Days & Overdue)
            </h2>
          </div>
          <Badge tone="neutral">{deadlines.length} active</Badge>
        </div>

        {deadlinesQuery.isLoading ? (
          <Skeleton className="h-14 w-full" />
        ) : deadlines.length === 0 ? (
          <p className="text-sm text-slate-500">
            No deadlines due within the next 7 days.
          </p>
        ) : (
          <div className="flex gap-3 overflow-x-auto pb-1">
            {deadlines.map((item) => (
              <div
                key={item.id}
                className={`min-w-[230px] rounded-2xl border p-3.5 shrink-0 ${
                  item.is_overdue
                    ? "border-danger bg-danger-soft/70 text-danger-ink"
                    : "border-slate-200 bg-slate-50 text-slate-900"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold truncate">
                    {item.company}
                  </span>
                  <Badge tone={item.is_overdue ? "danger" : "orange"}>
                    {item.is_overdue
                      ? `Overdue ${Math.abs(item.days_remaining)}d`
                      : item.days_remaining === 0
                        ? "Due today"
                        : `In ${item.days_remaining}d`}
                  </Badge>
                </div>
                <p className="mt-1 text-xs font-medium truncate">{item.role}</p>
                <p className="mt-1 font-mono text-[11px] opacity-80">
                  Due: {item.deadline} · {item.status}
                </p>
              </div>
            ))}
          </div>
        )}
      </WindowCard>

      <WindowCard
        address="prepops.app/applications"
        headerRight={
          <Badge tone="periwinkle">{applications.length} tracked</Badge>
        }
      >
        <div className="flex flex-wrap items-center justify-between gap-3 pb-5 border-b border-slate-200">
          <div className="flex flex-wrap items-center gap-3 flex-1 min-w-[240px]">
            <div className="w-full sm:w-64">
              <Input
                aria-label="Filter by company"
                value={companyFilter}
                onChange={(event) => setCompanyFilter(event.target.value)}
                placeholder="Filter by company..."
              />
            </div>

            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => setViewMode("kanban")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-mono text-xs font-semibold cursor-pointer ${
                  viewMode === "kanban"
                    ? "bg-white text-slate-900"
                    : "text-slate-600"
                }`}
              >
                <Kanban className="h-3.5 w-3.5" />
                Kanban
              </button>
              <button
                type="button"
                onClick={() => setViewMode("table")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-mono text-xs font-semibold cursor-pointer ${
                  viewMode === "table"
                    ? "bg-white text-slate-900"
                    : "text-slate-600"
                }`}
              >
                <Table2 className="h-3.5 w-3.5" />
                Table
              </button>
            </div>
          </div>

          <Button onClick={() => setAddOpen(true)}>
            <Plus className="h-4 w-4" />
            Add application
          </Button>
        </div>

        {(appsQuery.isError || updateMutation.isError || deleteMutation.isError) && (
          <div className="mt-4">
            <ErrorBanner
              message={
                appsQuery.error?.message ||
                updateMutation.error?.message ||
                deleteMutation.error?.message ||
                "Operation failed."
              }
            />
          </div>
        )}

        {appsQuery.isLoading ? (
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            <Skeleton className="h-44" />
            <Skeleton className="h-44" />
            <Skeleton className="h-44" />
          </div>
        ) : applications.length === 0 ? (
          <div className="mt-6">
            <EmptyState
              icon={<Briefcase className="h-5 w-5" />}
              title="No tracked applications yet"
              description="Save a role directly from the Analyze page or click Add application to start tracking."
              action={
                <Button onClick={() => setAddOpen(true)}>
                  <Plus className="h-4 w-4" />
                  Add your first application
                </Button>
              }
            />
          </div>
        ) : viewMode === "kanban" ? (
          <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            {APPLICATION_STATUSES.map((colStatus) => {
              const colItems = applications.filter(
                (item) => item.status === colStatus
              );
              const isDropTarget = dragOverStatus === colStatus;
              return (
                <div
                  key={colStatus}
                  onDragOver={(event) => {
                    event.preventDefault();
                    setDragOverStatus(colStatus);
                  }}
                  onDragLeave={() => setDragOverStatus(null)}
                  onDrop={() => handleDropOnColumn(colStatus)}
                  className={`flex flex-col rounded-2xl border p-3 min-h-[220px] transition-colors ${
                    isDropTarget
                      ? "border-teal bg-teal-soft/60"
                      : "border-slate-200 bg-slate-50/70"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 pb-2.5 mb-2.5 border-b border-slate-200">
                    <Badge tone={STATUS_BADGE_TONE[colStatus]}>
                      {colStatus}
                    </Badge>
                    <span className="font-mono text-xs text-slate-500">
                      {colItems.length}
                    </span>
                  </div>

                  <div className="space-y-2.5 flex-1">
                    {colItems.map((item: ApplicationRecord) => (
                      <Card
                        key={item.id}
                        className="p-3.5 space-y-2 cursor-grab active:cursor-grabbing"
                      >
                        <div
                          draggable
                          onDragStart={() => setDraggedId(item.id)}
                          onDragEnd={() => {
                            setDraggedId(null);
                            setDragOverStatus(null);
                          }}
                          className="space-y-2"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div className="min-w-0">
                              <p className="font-mono text-xs font-bold text-slate-900 truncate">
                                {item.company}
                              </p>
                              <p className="text-xs text-slate-600 truncate">
                                {item.role}
                              </p>
                            </div>
                            <button
                              type="button"
                              onClick={() => deleteMutation.mutate(item.id)}
                              className="p-1 rounded text-slate-400 hover:text-danger hover:bg-danger-soft/60 cursor-pointer"
                              aria-label={`Delete ${item.company}`}
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>

                          <div className="flex flex-wrap gap-1.5">
                            {item.match_score !== null && (
                              <Badge tone="lime">
                                Match {item.match_score}%
                              </Badge>
                            )}
                            {item.scam_risk !== null && (
                              <Badge
                                tone={
                                  item.scam_risk >= 55
                                    ? "danger"
                                    : item.scam_risk >= 25
                                      ? "orange"
                                      : "teal"
                                }
                              >
                                Risk {item.scam_risk}
                              </Badge>
                            )}
                            {item.deadline && (
                              <Badge tone="neutral">{item.deadline}</Badge>
                            )}
                          </div>

                          <select
                            aria-label={`Status for ${item.company}`}
                            value={item.status}
                            onChange={(event) =>
                              updateMutation.mutate({
                                id: item.id,
                                nextStatus: event.target.value as ApplicationStatus,
                              })
                            }
                            className="w-full rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 font-mono text-[11px] font-semibold text-slate-700"
                          >
                            {APPLICATION_STATUSES.map((opt) => (
                              <option key={opt} value={opt}>
                                {opt}
                              </option>
                            ))}
                          </select>
                        </div>
                      </Card>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="mt-6 overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-slate-200 font-mono text-xs uppercase text-slate-500">
                  <th className="py-2.5 pr-4">Company</th>
                  <th className="py-2.5 pr-4">Role</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Match</th>
                  <th className="py-2.5 pr-4">Scam Risk</th>
                  <th className="py-2.5 pr-4">Deadline</th>
                  <th className="py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {applications.map((item) => (
                  <tr key={item.id}>
                    <td className="py-3 pr-4 font-mono font-bold text-slate-900">
                      {item.company}
                    </td>
                    <td className="py-3 pr-4 text-slate-700">{item.role}</td>
                    <td className="py-3 pr-4">
                      <select
                        aria-label={`Table status for ${item.company}`}
                        value={item.status}
                        onChange={(event) =>
                          updateMutation.mutate({
                            id: item.id,
                            nextStatus: event.target.value as ApplicationStatus,
                          })
                        }
                        className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 font-mono text-xs font-semibold text-slate-800"
                      >
                        {APPLICATION_STATUSES.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="py-3 pr-4">
                      {item.match_score !== null ? (
                        <Badge tone="lime">{item.match_score}%</Badge>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="py-3 pr-4">
                      {item.scam_risk !== null ? (
                        <Badge
                          tone={
                            item.scam_risk >= 55
                              ? "danger"
                              : item.scam_risk >= 25
                                ? "orange"
                                : "teal"
                          }
                        >
                          {item.scam_risk}/100
                        </Badge>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs text-slate-600">
                      {item.deadline || "—"}
                    </td>
                    <td className="py-3 text-right">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => deleteMutation.mutate(item.id)}
                      >
                        <Trash2 className="h-3.5 w-3.5 text-danger" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </WindowCard>

      <Modal
        open={addOpen}
        title="Add Application"
        onClose={() => setAddOpen(false)}
      >
        <form onSubmit={handleAddSubmit} className="space-y-3.5">
          {createMutation.isError && (
            <ErrorBanner
              title="Could not save application"
              message={createMutation.error.message}
            />
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              id="add-company"
              label="Company"
              required
              value={company}
              onChange={(event) => setCompany(event.target.value)}
              placeholder="Acme Cloud"
            />
            <Input
              id="add-role"
              label="Role"
              required
              value={role}
              onChange={(event) => setRole(event.target.value)}
              placeholder="Backend Engineer"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label
                htmlFor="add-status"
                className="block font-mono text-xs font-semibold uppercase tracking-wide text-slate-700"
              >
                Status
              </label>
              <select
                id="add-status"
                value={status}
                onChange={(event) =>
                  setStatus(event.target.value as ApplicationStatus)
                }
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900"
              >
                {APPLICATION_STATUSES.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
            <Input
              id="add-deadline"
              type="date"
              label="Deadline"
              value={deadline}
              onChange={(event) => setDeadline(event.target.value)}
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              id="add-match"
              type="number"
              min={0}
              max={100}
              label="Match Score (%)"
              value={matchScore}
              onChange={(event) => setMatchScore(event.target.value)}
              placeholder="0-100"
            />
            <Input
              id="add-scam"
              type="number"
              min={0}
              max={100}
              label="Scam Risk"
              value={scamRisk}
              onChange={(event) => setScamRisk(event.target.value)}
              placeholder="0-100"
            />
          </div>

          <Input
            id="add-url"
            label="Source URL"
            value={sourceUrl}
            onChange={(event) => setSourceUrl(event.target.value)}
            placeholder="https://..."
          />

          <Textarea
            id="add-notes"
            label="Notes"
            rows={2}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Referral, recruiter contact, interview notes..."
          />

          <Textarea
            id="add-jd"
            label="Job Description (optional)"
            rows={3}
            value={jdText}
            onChange={(event) => setJdText(event.target.value)}
          />

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={() => setAddOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? "Saving..." : "Save Application"}
            </Button>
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
