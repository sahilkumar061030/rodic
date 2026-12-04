import { useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileUp, History, RefreshCw, Upload } from "lucide-react";

import { api } from "../api/client";
import type { ProjectDocument } from "../api/types";
import { EmptyState } from "../components/EmptyState";
import { ErrorState } from "../components/ErrorState";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";

const DOC_TYPES = [
  "contract",
  "specification",
  "quality_manual",
  "minutes",
  "circular",
] as const;

export function AdminDocumentsPage() {
  const queryClient = useQueryClient();
  const [error, setError] = useState<string | null>(null);
  const [openUpload, setOpenUpload] = useState(false);
  const [versionsFor, setVersionsFor] = useState<string | null>(null);

  const documents = useQuery({
    queryKey: ["documents"],
    queryFn: () => api.documents(),
    refetchInterval: (query) => {
      const data = query.state.data as ProjectDocument[] | undefined;
      return data?.some((d) => d.status === "queued" || d.status === "processing")
        ? 3000
        : false;
    },
  });

  const versions = useQuery({
    queryKey: ["versions", versionsFor],
    queryFn: () => api.versions(versionsFor!),
    enabled: Boolean(versionsFor),
  });

  const upload = useMutation({
    mutationFn: (form: FormData) => api.upload(form),
    onSuccess: () => {
      setOpenUpload(false);
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const replace = useMutation({
    mutationFn: ({ id, form }: { id: string; form: FormData }) => api.replace(id, form),
    onSuccess: () => {
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const grouped = useMemo(() => {
    const data = documents.data ?? [];
    return [...data].sort((a, b) => a.title.localeCompare(b.title));
  }, [documents.data]);

  return (
    <div className="mx-auto max-w-6xl px-4 py-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">Documents</h1>
          <p className="text-sm text-slate-500">
            Upload, watch indexing, replace with a corrected version.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            className="btn-ghost"
            onClick={() => documents.refetch()}
            disabled={documents.isFetching}
          >
            <RefreshCw className={`h-4 w-4 ${documents.isFetching ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <button className="btn-primary" onClick={() => setOpenUpload((value) => !value)}>
            <FileUp className="h-4 w-4" />
            Upload PDF
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4">
          <ErrorState title="Action failed" message={error} onRetry={() => setError(null)} />
        </div>
      )}

      {openUpload && (
        <UploadForm
          busy={upload.isPending}
          onSubmit={(form) => upload.mutate(form)}
          onCancel={() => setOpenUpload(false)}
        />
      )}

      <div className="card overflow-hidden">
        {documents.isPending && (
          <div className="flex items-center gap-2 p-6 text-sm text-slate-500">
            <Spinner /> Loading documents…
          </div>
        )}

        {documents.isError && (
          <div className="p-4">
            <ErrorState
              message={(documents.error as Error).message}
              onRetry={() => documents.refetch()}
            />
          </div>
        )}

        {documents.isSuccess && grouped.length === 0 && (
          <div className="p-4">
            <EmptyState
              icon={<FileUp className="h-8 w-8" />}
              title="No documents yet"
              description="Upload a PDF to start indexing. The worker will extract text, tables and OCR, then embed it."
            />
          </div>
        )}

        {grouped.length > 0 && (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-2 font-medium">Title</th>
                <th className="px-4 py-2 font-medium">Type</th>
                <th className="px-4 py-2 font-medium">Scope</th>
                <th className="px-4 py-2 font-medium">Effective</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {grouped.map((document) => (
                <tr key={document.id} className="border-b border-slate-100 last:border-0">
                  <td className="px-4 py-2">
                    <div className="font-medium text-slate-800">{document.title}</div>
                    <div className="text-xs text-slate-400">
                      {document.current_version
                        ? `v${document.current_version.version_no} · ${document.current_version.page_count} pp · ${document.current_version.chunk_count} chunks`
                        : "no indexed version"}
                    </div>
                  </td>
                  <td className="px-4 py-2 text-slate-600">{document.doc_type}</td>
                  <td className="px-4 py-2 text-slate-600">
                    {document.package_code ?? "all"}
                  </td>
                  <td className="px-4 py-2 text-slate-600">{document.effective_date}</td>
                  <td className="px-4 py-2">
                    <StatusBadge status={document.status} reason={document.status_reason} />
                    {document.status === "failed" && document.status_reason && (
                      <div className="mt-1 max-w-xs text-xs text-red-600">
                        {document.status_reason}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-2 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        className="btn-ghost px-2 py-1 text-xs"
                        onClick={() =>
                          setVersionsFor(versionsFor === document.id ? null : document.id)
                        }
                      >
                        <History className="h-3.5 w-3.5" /> Versions
                      </button>
                      <label className="btn-ghost cursor-pointer px-2 py-1 text-xs">
                        <Upload className="h-3.5 w-3.5" /> Replace
                        <input
                          type="file"
                          accept="application/pdf"
                          className="hidden"
                          onChange={(event) => {
                            const file = event.target.files?.[0];
                            if (!file) return;
                            const form = new FormData();
                            form.append("file", file);
                            replace.mutate({ id: document.id, form });
                            event.target.value = "";
                          }}
                        />
                      </label>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {versionsFor && (
        <div className="card mt-4 p-4">
          <h3 className="mb-2 text-sm font-semibold text-slate-800">Version history</h3>
          {versions.isPending && (
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <Spinner /> Loading versions…
            </div>
          )}
          {versions.isError && <ErrorState message={(versions.error as Error).message} />}
          {versions.data && versions.data.length === 0 && (
            <p className="text-sm text-slate-500">No versions recorded.</p>
          )}
          <ul className="space-y-2">
            {versions.data?.map((version) => (
              <li
                key={version.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 px-3 py-2 text-sm"
              >
                <span className="font-medium text-slate-700">
                  v{version.version_no} {version.is_active ? "(active)" : ""}
                </span>
                <StatusBadge status={version.status} reason={version.failure_reason} />
                <span className="font-mono text-xs text-slate-400">
                  {String(version.sha256).slice(0, 12)}…
                </span>
                <span className="text-xs text-slate-500">{version.page_count} pp</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function UploadForm({
  busy,
  onSubmit,
  onCancel,
}: {
  busy: boolean;
  onSubmit: (form: FormData) => void;
  onCancel: () => void;
}) {
  const formRef = useRef<HTMLFormElement>(null);
  const [fileName, setFileName] = useState<string>("");

  return (
    <form
      ref={formRef}
      className="card mb-4 grid gap-3 p-4 md:grid-cols-2"
      onSubmit={(event) => {
        event.preventDefault();
        if (!formRef.current) return;
        onSubmit(new FormData(formRef.current));
        formRef.current.reset();
        setFileName("");
      }}
    >
      <div className="md:col-span-2">
        <label className="label" htmlFor="title">
          Title
        </label>
        <input id="title" name="title" className="input" required minLength={3} />
      </div>

      <div>
        <label className="label" htmlFor="doc_type">
          Document type
        </label>
        <select id="doc_type" name="doc_type" className="input" defaultValue="specification">
          {DOC_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="label" htmlFor="package_scope">
          Package scope
        </label>
        <select id="package_scope" name="package_scope" className="input" defaultValue="">
          <option value="">All packages</option>
          <option value="PKG-1">PKG-1</option>
          <option value="PKG-2">PKG-2</option>
        </select>
        <p className="mt-1 text-[11px] text-slate-400">
          Package ids must exist in the database; the seed uses PKG-1…PKG-4.
        </p>
      </div>

      <div>
        <label className="label" htmlFor="issue_date">
          Issue date
        </label>
        <input id="issue_date" name="issue_date" type="date" className="input" required />
      </div>

      <div>
        <label className="label" htmlFor="effective_date">
          Effective date
        </label>
        <input id="effective_date" name="effective_date" type="date" className="input" required />
      </div>

      <div className="md:col-span-2">
        <label className="label" htmlFor="file">
          PDF file
        </label>
        <input
          id="file"
          name="file"
          type="file"
          accept="application/pdf"
          required
          className="block w-full text-sm text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-brand-50 file:px-3 file:py-2 file:text-brand-700"
          onChange={(event) => setFileName(event.target.files?.[0]?.name ?? "")}
        />
        {fileName && <p className="mt-1 text-xs text-slate-500">{fileName}</p>}
      </div>

      <div className="flex gap-2 md:col-span-2">
        <button type="submit" className="btn-primary" disabled={busy}>
          {busy ? <Spinner /> : <FileUp className="h-4 w-4" />}
          {busy ? "Uploading…" : "Upload and index"}
        </button>
        <button type="button" className="btn-ghost" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}
