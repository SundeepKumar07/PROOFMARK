import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { health } from "../api/client";
import Spinner from "../components/Spinner";

const STEPS = [
  {
    step: "01",
    title: "Register PDF",
    description:
      "Upload an official PDF. ProofMark computes its SHA-256 fingerprint without storing the file.",
  },
  {
    step: "02",
    title: "RSA-PSS Signature",
    description:
      "The canonical metadata and hash are signed with a 2048-bit RSA-PSS private key.",
  },
  {
    step: "03",
    title: "Instant Verification",
    description:
      "Submit any copy later with its Document ID to detect even a single-byte modification.",
  },
];

const HIGHLIGHTS = [
  {
    title: "Zero File Storage",
    detail: "Only cryptographic hashes and signatures are persisted.",
  },
  {
    title: "Tamper-Evident Records",
    detail: "Any database or metadata alteration fails RSA-PSS verification.",
  },
  {
    title: "Full Audit Trail",
    detail: "Every verification attempt is logged with timestamp and outcome.",
  },
];

export default function Home() {
  const [status, setStatus] = useState("loading");
  const [errorMessage, setErrorMessage] = useState("");

  useEffect(() => {
    let active = true;

    health()
      .then(() => {
        if (active) {
          setStatus("connected");
          setErrorMessage("");
        }
      })
      .catch((err) => {
        if (active) {
          setStatus("unreachable");
          setErrorMessage(err?.message || "Cannot reach the backend.");
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-14 pb-6">
      <section className="relative overflow-hidden rounded-2xl border border-slate-200 bg-gradient-to-br from-white via-slate-50 to-indigo-50/70 px-6 py-12 shadow-sm sm:px-10 sm:py-16">
        <div
          aria-hidden="true"
          className="animate-float-slow pointer-events-none absolute -right-12 -top-12 h-56 w-56 rounded-full bg-indigo-200/40 blur-3xl"
        />

        <div className="relative max-w-2xl">
          <div className="animate-fade-in-up inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700">
            <span className="h-1.5 w-1.5 rounded-full bg-indigo-600" />
            SHA-256 + RSA-PSS Document Integrity
          </div>

          <h1 className="animate-fade-in-up-delay-1 mt-4 text-3xl font-bold tracking-tight text-slate-900 sm:text-5xl">
            Prove your PDF hasn&apos;t been altered by a single byte.
          </h1>

          <p className="animate-fade-in-up-delay-2 mt-4 text-base leading-relaxed text-slate-600">
            ProofMark registers cryptographic fingerprints and digital
            signatures for official PDFs—allowing anyone to verify authenticity
            in seconds without exposing the original file.
          </p>

          <div className="animate-fade-in-up-delay-2 mt-8 flex flex-wrap items-center gap-3">
            <Link
              to="/register"
              className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-sm transition hover:-translate-y-0.5 hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
            >
              Register a Document
            </Link>
            <Link
              to="/verify"
              className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:-translate-y-0.5 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
            >
              Verify a Copy
            </Link>
          </div>
        </div>
      </section>

      <section aria-label="How ProofMark works" className="space-y-4">
        <h2 className="text-lg font-semibold text-slate-900">How it works</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          {STEPS.map((item) => (
            <div
              key={item.step}
              className="rounded-xl border border-slate-200 bg-white p-5 transition duration-200 hover:-translate-y-0.5 hover:border-indigo-200 hover:shadow-sm"
            >
              <span className="font-mono text-xs font-semibold text-indigo-600">
                {item.step}
              </span>
              <h3 className="mt-2 text-base font-semibold text-slate-900">
                {item.title}
              </h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
                {item.description}
              </p>
            </div>
          ))}
        </div>
      </section>

      <section aria-label="Security properties" className="grid gap-4 sm:grid-cols-3">
        {HIGHLIGHTS.map((item) => (
          <div
            key={item.title}
            className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
          >
            <h3 className="text-sm font-semibold text-slate-900">
              {item.title}
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              {item.detail}
            </p>
          </div>
        ))}
      </section>

      <section
        aria-label="Backend connection status"
        className="rounded-xl border border-slate-200 bg-white px-5 py-4"
      >
        {status === "loading" ? (
          <Spinner label="Checking backend status..." />
        ) : status === "connected" ? (
          <div className="flex items-center gap-2 text-sm font-medium text-emerald-700">
            <span
              className="h-2.5 w-2.5 animate-pulse rounded-full bg-emerald-500"
              aria-hidden="true"
            />
            <span>Backend: connected</span>
          </div>
        ) : (
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-sm font-medium text-red-700">
              <span
                className="h-2.5 w-2.5 rounded-full bg-red-500"
                aria-hidden="true"
              />
              <span>Backend: unreachable</span>
            </div>
            {errorMessage ? (
              <p className="text-sm text-red-600">{errorMessage}</p>
            ) : null}
          </div>
        )}
      </section>
    </div>
  );
}
