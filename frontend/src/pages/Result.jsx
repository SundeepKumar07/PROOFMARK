import { Link, useLocation } from "react-router-dom";
import PageTitle from "../components/PageTitle";

const STATUS_STYLES = {
  "Matches Registered Record":
    "border-emerald-200 bg-emerald-50 text-emerald-900",
  "Does Not Match": "border-amber-200 bg-amber-50 text-amber-900",
  "Record Integrity Failure": "border-red-200 bg-red-50 text-red-900",
};

export default function Result() {
  const location = useLocation();
  const result = location.state?.result;

  if (!result) {
    return (
      <div>
        <PageTitle
          title="Verification Result"
          subtitle="No verification result to display."
        />
        <Link
          to="/verify"
          className="inline-flex items-center rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          Go to Verify
        </Link>
      </div>
    );
  }

  const bannerClass =
    STATUS_STYLES[result.final_result] ||
    "border-slate-200 bg-slate-50 text-slate-900";

  return (
    <div className="max-w-3xl space-y-6">
      <PageTitle
        title="Verification Result"
        subtitle="Cryptographic hash and RSA-PSS signature check outcome."
      />

      <div className={`rounded-lg border p-5 ${bannerClass}`}>
        <p className="text-xs font-medium uppercase tracking-wide opacity-75">
          Final Result
        </p>
        <p className="mt-1 text-xl font-semibold">{result.final_result}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium text-slate-500">Hash Match</p>
          <p
            className={`mt-1 text-sm font-semibold ${
              result.hash_match ? "text-emerald-700" : "text-red-700"
            }`}
          >
            {result.hash_match ? "Valid (Hashes Match)" : "Mismatch"}
          </p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium text-slate-500">
            RSA-PSS Signature
          </p>
          <p
            className={`mt-1 text-sm font-semibold ${
              result.signature_valid ? "text-emerald-700" : "text-red-700"
            }`}
          >
            {result.signature_valid ? "Valid Signature" : "Invalid Signature"}
          </p>
        </div>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-6">
        <dl className="space-y-3 text-sm">
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="font-medium text-slate-600">Document ID</dt>
            <dd className="font-mono text-xs text-slate-900">
              {result.document_id}
            </dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="font-medium text-slate-600">Title</dt>
            <dd className="text-slate-900">{result.title}</dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="font-medium text-slate-600">Owner</dt>
            <dd className="text-slate-900">{result.owner_name}</dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="font-medium text-slate-600">Document Type</dt>
            <dd className="text-slate-900">{result.document_type}</dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="font-medium text-slate-600">Algorithm</dt>
            <dd className="uppercase text-slate-900">{result.hash_algorithm}</dd>
          </div>
          <div>
            <dt className="font-medium text-slate-600">Registered Hash</dt>
            <dd className="mt-0.5 break-all font-mono text-xs text-slate-900">
              {result.registered_hash}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-slate-600">Submitted Hash</dt>
            <dd className="mt-0.5 break-all font-mono text-xs text-slate-900">
              {result.submitted_hash}
            </dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="font-medium text-slate-600">Registered At</dt>
            <dd className="text-slate-900">
              {new Date(result.registered_at).toLocaleString()}
            </dd>
          </div>
          <div className="flex flex-wrap justify-between gap-2">
            <dt className="font-medium text-slate-600">Verified At</dt>
            <dd className="text-slate-900">
              {new Date(result.verified_at).toLocaleString()}
            </dd>
          </div>
        </dl>
      </div>

      <div className="flex gap-3">
        <Link
          to="/verify"
          className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          Verify Another
        </Link>
        <Link
          to="/history"
          className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          View History
        </Link>
      </div>
    </div>
  );
}
