import { useState } from "react";
import { Link } from "react-router-dom";
import { registerDocument } from "../api/client";
import ErrorAlert from "../components/ErrorAlert";
import PageTitle from "../components/PageTitle";
import Spinner from "../components/Spinner";

export default function Register() {
  const [title, setTitle] = useState("");
  const [ownerName, setOwnerName] = useState("");
  const [documentType, setDocumentType] = useState("Certificate");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [receipt, setReceipt] = useState(null);
  const [copied, setCopied] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setCopied(false);

    if (!file) {
      setError("Please select a PDF file.");
      return;
    }
    if (!title.trim() || !ownerName.trim() || !documentType.trim()) {
      setError("Title, owner name, and document type are required.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", title.trim());
    formData.append("owner_name", ownerName.trim());
    formData.append("document_type", documentType.trim());

    setLoading(true);
    try {
      const data = await registerDocument(formData);
      setReceipt(data);
    } catch (err) {
      setError(err?.message || "Failed to register document.");
    } finally {
      setLoading(false);
    }
  }

  async function handleCopyId() {
    if (!receipt?.document_id) return;
    try {
      await navigator.clipboard.writeText(receipt.document_id);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="max-w-2xl">
      <PageTitle
        title="Register Document"
        subtitle="Upload a PDF to compute its SHA-256 hash and sign its metadata with RSA-PSS."
      />

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-lg border border-slate-200 bg-white p-6"
      >
        <ErrorAlert message={error} />

        <div>
          <label
            htmlFor="reg-title"
            className="block text-sm font-medium text-slate-700"
          >
            Document Title
          </label>
          <input
            id="reg-title"
            type="text"
            maxLength={200}
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Official Transcript"
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label
            htmlFor="reg-owner"
            className="block text-sm font-medium text-slate-700"
          >
            Owner Name
          </label>
          <input
            id="reg-owner"
            type="text"
            maxLength={200}
            required
            value={ownerName}
            onChange={(e) => setOwnerName(e.target.value)}
            placeholder="e.g. Alice Smith"
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label
            htmlFor="reg-type"
            className="block text-sm font-medium text-slate-700"
          >
            Document Type
          </label>
          <input
            id="reg-type"
            type="text"
            maxLength={100}
            required
            value={documentType}
            onChange={(e) => setDocumentType(e.target.value)}
            placeholder="e.g. Certificate, Transcript, Degree"
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label
            htmlFor="reg-file"
            className="block text-sm font-medium text-slate-700"
          >
            PDF File
          </label>
          <input
            id="reg-file"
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
            {loading ? <Spinner label="Registering..." /> : "Register Document"}
          </button>
        </div>
      </form>

      {receipt ? (
        <section
          aria-label="Registration receipt"
          className="mt-6 rounded-lg border border-emerald-200 bg-emerald-50 p-6"
        >
          <h2 className="text-base font-semibold text-emerald-900">
            Document Registered Successfully
          </h2>
          <dl className="mt-4 space-y-2 text-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <dt className="font-medium text-emerald-800">Document ID</dt>
              <dd className="flex items-center gap-2 font-mono text-xs text-emerald-950">
                <span>{receipt.document_id}</span>
                <button
                  type="button"
                  onClick={handleCopyId}
                  className="rounded border border-emerald-300 bg-white px-2 py-0.5 text-xs font-sans font-medium text-emerald-800 hover:bg-emerald-100"
                >
                  {copied ? "Copied" : "Copy"}
                </button>
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="font-medium text-emerald-800">Title</dt>
              <dd className="text-emerald-950">{receipt.title}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="font-medium text-emerald-800">Owner</dt>
              <dd className="text-emerald-950">{receipt.owner_name}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="font-medium text-emerald-800">Algorithm</dt>
              <dd className="uppercase text-emerald-950">
                {receipt.hash_algorithm}
              </dd>
            </div>
            <div>
              <dt className="font-medium text-emerald-800">File Hash</dt>
              <dd className="mt-0.5 break-all font-mono text-xs text-emerald-950">
                {receipt.file_hash}
              </dd>
            </div>
          </dl>
          <div className="mt-4">
            <Link
              to={`/verify?document_id=${encodeURIComponent(receipt.document_id)}`}
              className="inline-flex items-center rounded-md bg-emerald-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-emerald-800"
            >
              Verify this document
            </Link>
          </div>
        </section>
      ) : null}
    </div>
  );
}
