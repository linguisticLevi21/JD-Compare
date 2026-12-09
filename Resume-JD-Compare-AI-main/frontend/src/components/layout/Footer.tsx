import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useState } from "react";

import { deleteAllData } from "../../lib/api";
import { Button, ErrorBanner, Modal, Toast } from "../ui";

export function Footer() {
  const queryClient = useQueryClient();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const wipeMutation = useMutation({
    mutationFn: deleteAllData,
    onSuccess: () => {
      setConfirmOpen(false);
      queryClient.invalidateQueries();
      setToastMessage("All applications and Master Profile data cleared");
    },
  });

  return (
    <footer className="border-t border-navy-800 bg-navy-950 py-8 mt-12">
      <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 md:flex-row md:items-center md:justify-between md:px-6">
        <div className="space-y-1">
          <p className="font-mono text-xs text-slate-400">
            PrepOps · Evidence-based resume matching, scam verification & tracker
          </p>
          <p className="text-xs text-slate-500">
            AI estimates are advisory only; original resumes are never modified.
          </p>
        </div>

        <Button
          variant="danger"
          size="sm"
          onClick={() => setConfirmOpen(true)}
          className="self-start md:self-auto"
        >
          <Trash2 className="h-3.5 w-3.5" />
          Delete all my data
        </Button>
      </div>

      <Modal
        open={confirmOpen}
        title="Delete All Stored Data?"
        onClose={() => setConfirmOpen(false)}
      >
        <div className="space-y-4">
          {wipeMutation.isError && (
            <ErrorBanner
              title="Cleanup failed"
              message={wipeMutation.error.message}
            />
          )}
          <p className="text-sm text-slate-700 leading-relaxed">
            This permanently deletes all tracked applications, status history,
            indexed Master Profile documents, and cached resume embeddings.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setConfirmOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              disabled={wipeMutation.isPending}
              onClick={() => wipeMutation.mutate()}
            >
              {wipeMutation.isPending ? "Deleting..." : "Confirm Delete All"}
            </Button>
          </div>
        </div>
      </Modal>

      <Toast
        message={toastMessage}
        tone="warning"
        onDismiss={() => setToastMessage(null)}
      />
    </footer>
  );
}
