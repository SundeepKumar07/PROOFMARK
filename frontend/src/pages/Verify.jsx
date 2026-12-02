import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { verifyDocument } from "../api/client";
import ErrorAlert from "../components/ErrorAlert";
import PageTitle from "../components/PageTitle";
import Spinner from "../components/Spinner";

export default function Verify() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [documentId, setDocumentId] = useState(
    searchParams.get("document_id") ?? ""
  );
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!documentId.trim()) {
      setError("Please enter a Document ID.");
      return;
    }
    if (!file) {
      setError("Please select a PDF file to verify.");
      return;
    }

    const formData = new FormData();
    formData.append("document_id", documentId.trim());
    formData.append("file", file);

    setLoading(true);
    try {
      const result = await verifyDocument(formData);
      navigate("/result", { state: { result } });
    } catch (err) {
      setError(err?.message || "Verification failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-2xl">
      <PageTitle
        title="Verify Document"
        subtitle="Submit a PDF and its Document ID to verify file integrity and signature authenticity."
      />

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-lg border border-slate-200 bg-white p-6"
      >
        <ErrorAlert message={error} />

        <div>
          <label
            htmlFor="verify-doc-id"
            className="block text-sm font-medium text-slate-700"
          >
            Document ID (UUID)
          </label>
          <input
            id="verify-doc-id"
            type="text"
            required
            value={documentId}
            onChange={(e) => setDocumentId(e.target.value)}
            placeholder="e.g. 550e8400-e29b-41d4-a716-446655440000"
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label
            htmlFor="verify-file"
            className="block text-sm font-medium text-slate-700"
          >
            PDF File to Verify
          </label>
          <input
            id="verify-file"
            type="file"
            accept=".pdf,application/pdf"
            required
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="mt-1 block w-full text-sm text-slate-700 file:mr-4 file:rounded-md file:border-0 file:bg-indigo-50 file:px-4 file:py-2 file:text-sm file:font-medium file:text-indigo-700 hover:file:bg-indigo-100"
          />
        </div>

        <div className="pt-2">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
          >
            {loading ? <Spinner label="Verifying..." /> : "Verify Document"}
          </button>
        </div>
      </form>
    </div>
  );
}
