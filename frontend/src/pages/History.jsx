import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listDocuments, listVerifications } from "../api/client";
import ErrorAlert from "../components/ErrorAlert";
import PageTitle from "../components/PageTitle";
import Spinner from "../components/Spinner";

const PAGE_SIZE = 10;

export default function History() {
  const [tab, setTab] = useState("documents");
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");

    const fetcher =
      tab === "documents"
        ? listDocuments(PAGE_SIZE, offset)
        : listVerifications(PAGE_SIZE, offset);

    fetcher
      .then((data) => {
        if (!active) return;
        setItems(data.items);
        setTotal(data.total);
      })
      .catch((err) => {
        if (!active) return;
        setError(err?.message || "Failed to load history.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [tab, offset]);

  function switchTab(nextTab) {
    setTab(nextTab);
    setOffset(0);
  }

  return (
    <div className="space-y-6">
      <PageTitle
        title="History"
        subtitle="Browse registered documents and verification logs."
      />

      <div className="flex gap-2 border-b border-slate-200">
        <button
          type="button"
          onClick={() => switchTab("documents")}
          className={`border-b-2 px-4 py-2 text-sm font-medium transition-colors ${
            tab === "documents"
              ? "border-indigo-600 text-indigo-700"
              : "border-transparent text-slate-600 hover:text-slate-900"
          }`}
        >
          Registered Documents
        </button>
        <button
          type="button"
          onClick={() => switchTab("verifications")}
          className={`border-b-2 px-4 py-2 text-sm font-medium transition-colors ${
            tab === "verifications"
              ? "border-indigo-600 text-indigo-700"
              : "border-transparent text-slate-600 hover:text-slate-900"
          }`}
        >
          Verification Logs
        </button>
      </div>

      <ErrorAlert message={error} />

      {loading ? (
        <Spinner label="Loading records..." />
      ) : items.length === 0 ? (
        <p className="text-sm text-slate-500">No records found.</p>
      ) : tab === "documents" ? (
        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Owner</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Registered</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((doc) => (
                <tr key={doc.document_id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {doc.title}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{doc.owner_name}</td>
                  <td className="px-4 py-3 text-slate-700">
                    {doc.document_type}
                  </td>
                  <td className="px-4 py-3 text-slate-500">
                    {new Date(doc.registered_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/verify?document_id=${encodeURIComponent(doc.document_id)}`}
                      className="rounded border border-slate-200 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-50"
                    >
                      Verify
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">File</th>
                <th className="px-4 py-3">Result</th>
                <th className="px-4 py-3">Verified At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((v) => (
                <tr key={v.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {v.document_title || (
                      <span className="font-mono text-xs text-slate-500">
                        {v.submitted_document_id}
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">
                    {v.submitted_filename}
                  </td>
                  <td className="px-4 py-3">
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                      {v.final_result}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-500">
                    {new Date(v.verified_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {!loading && total > 0 ? (
        <div className="flex items-center justify-between text-sm text-slate-600">
          <span>
            Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of{" "}
            {total}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={offset === 0}
              onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
              className="rounded border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={offset + PAGE_SIZE >= total}
              onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
              className="rounded border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
