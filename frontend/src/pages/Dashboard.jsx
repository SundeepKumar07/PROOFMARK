import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listDocuments, listVerifications } from "../api/client";
import ErrorAlert from "../components/ErrorAlert";
import PageTitle from "../components/PageTitle";
import Spinner from "../components/Spinner";

export default function Dashboard() {
  const [docs, setDocs] = useState([]);
  const [docsTotal, setDocsTotal] = useState(0);
  const [verifs, setVerifs] = useState([]);
  const [verifsTotal, setVerifsTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    Promise.all([listDocuments(5, 0), listVerifications(5, 0)])
      .then(([docData, verifData]) => {
        if (!active) return;
        setDocs(docData.items);
        setDocsTotal(docData.total);
        setVerifs(verifData.items);
        setVerifsTotal(verifData.total);
      })
      .catch((err) => {
        if (!active) return;
        setError(err?.message || "Failed to load dashboard data.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <PageTitle
        title="Dashboard"
        subtitle="Overview of registered documents and recent verification activity."
      />

      <ErrorAlert message={error} />

      {loading ? (
        <Spinner label="Loading dashboard..." />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-200 bg-white p-5">
              <p className="text-xs font-medium text-slate-500">
                Registered Documents
              </p>
              <p className="mt-1 text-2xl font-semibold text-slate-900">
                {docsTotal}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-5">
              <p className="text-xs font-medium text-slate-500">
                Verification Attempts
              </p>
              <p className="mt-1 text-2xl font-semibold text-slate-900">
                {verifsTotal}
              </p>
            </div>
            <div className="flex flex-col justify-center gap-2 rounded-lg border border-slate-200 bg-white p-5">
              <Link
                to="/register"
                className="rounded-md bg-indigo-600 px-3 py-1.5 text-center text-sm font-medium text-white hover:bg-indigo-700"
              >
                Register PDF
              </Link>
              <Link
                to="/verify"
                className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-center text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Verify PDF
              </Link>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-lg border border-slate-200 bg-white p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">
                  Recent Documents
                </h2>
                <Link
                  to="/history"
                  className="text-xs font-medium text-indigo-600 hover:text-indigo-700"
                >
                  View all
                </Link>
              </div>
              {docs.length === 0 ? (
                <p className="text-sm text-slate-500">
                  No documents registered yet.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100 text-sm">
                  {docs.map((doc) => (
                    <li
                      key={doc.document_id}
                      className="flex items-center justify-between gap-2 py-2.5"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-slate-900">
                          {doc.title}
                        </p>
                        <p className="truncate text-xs text-slate-500">
                          {doc.owner_name} · {doc.document_type}
                        </p>
                      </div>
                      <Link
                        to={`/verify?document_id=${encodeURIComponent(doc.document_id)}`}
                        className="shrink-0 rounded border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        Verify
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="rounded-lg border border-slate-200 bg-white p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">
                  Recent Verifications
                </h2>
                <Link
                  to="/history"
                  className="text-xs font-medium text-indigo-600 hover:text-indigo-700"
                >
                  View all
                </Link>
              </div>
              {verifs.length === 0 ? (
                <p className="text-sm text-slate-500">
                  No verification attempts yet.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100 text-sm">
                  {verifs.map((v) => (
                    <li
                      key={v.id}
                      className="flex items-center justify-between gap-2 py-2.5"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-slate-900">
                          {v.document_title || v.submitted_document_id}
                        </p>
                        <p className="truncate text-xs text-slate-500">
                          {v.submitted_filename}
                        </p>
                      </div>
                      <span className="shrink-0 rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        {v.final_result}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
