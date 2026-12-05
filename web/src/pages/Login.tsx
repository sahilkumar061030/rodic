import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BookOpenCheck,
  FileSearch,
  Lock,
  Scale,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import { Spinner } from "../components/Spinner";
import { useAuth } from "../hooks/useAuth";

const DEMO = [
  { email: "admin@demo.com", label: "Admin", detail: "Upload & replace" },
  { email: "engineer1@demo.com", label: "Engineer · PKG-1", detail: "Package 1 scope" },
  { email: "engineer2@demo.com", label: "Engineer · PKG-2", detail: "Package 2 scope" },
  { email: "headoffice@demo.com", label: "Head office", detail: "All packages" },
];

const POINTS = [
  {
    icon: <BookOpenCheck size={16} />,
    title: "Answers only from the corpus",
    body: "Every sentence is quoted from a clause and cited to its document and page.",
  },
  {
    icon: <Scale size={16} />,
    title: "Amendments resolved by date",
    body: "The circular in force on the date you ask about replaces the superseded clause.",
  },
  {
    icon: <ShieldCheck size={16} />,
    title: "Package isolation in SQL",
    body: "Restricted passages are excluded inside the query, never filtered after retrieval.",
  },
];

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("admin@demo.com");
  const [password, setPassword] = useState("Demo@1234");
  const [busy, setBusy] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setLocalError(null);
    try {
      await login(email, password);
      navigate("/", { replace: true });
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen bg-paper">
      {/* Story panel */}
      <section className="relative hidden w-[46%] max-w-[640px] flex-col justify-between overflow-hidden bg-ink p-10 text-white lg:flex xl:p-14">
        <div
          aria-hidden
          className="pointer-events-none absolute -left-32 top-0 h-96 w-96 rounded-full bg-brand-500/30 blur-3xl"
        />
        <div
          aria-hidden
          className="pointer-events-none absolute -bottom-40 -right-24 h-96 w-96 rounded-full bg-accent-500/25 blur-3xl"
        />

        <div className="relative">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/15">
              <FileSearch size={20} />
            </div>
            <div className="leading-tight">
              <div className="text-sm font-semibold">NH-XX Document Assistant</div>
              <div className="text-[11px] uppercase tracking-[0.14em] text-slate-400">
                Four-laning project corpus
              </div>
            </div>
          </div>

          <h1 className="mt-16 max-w-md text-[34px] font-semibold leading-[1.15] tracking-tight">
            Ask the contract.
            <br />
            <span className="bg-gradient-to-r from-brand-300 via-brand-200 to-accent-400 bg-clip-text text-transparent">
              Get the clause, not a guess.
            </span>
          </h1>
          <p className="mt-4 max-w-md text-sm leading-relaxed text-slate-400">
            Retrieval-augmented answers over 26 project PDFs — conditions of contract,
            specifications, quality manual, site instructions and amending circulars.
          </p>

          <ul className="mt-10 space-y-5">
            {POINTS.map((point) => (
              <li key={point.title} className="flex gap-3.5">
                <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white/[0.07] text-brand-200 ring-1 ring-white/10">
                  {point.icon}
                </span>
                <div>
                  <p className="text-[13px] font-semibold text-white">{point.title}</p>
                  <p className="mt-0.5 max-w-sm text-[12.5px] leading-relaxed text-slate-400">
                    {point.body}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="relative flex items-center gap-2 text-[11px] text-slate-500">
          <Sparkles size={13} />
          Fictional corpus · deterministic demo data · runs fully offline
        </div>
      </section>

      {/* Form panel */}
      <section className="flex flex-1 items-center justify-center px-5 py-10 sm:px-8">
        <div className="w-full max-w-[420px]">
          <div className="mb-7 lg:hidden">
            <div className="flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-accent-500 text-white shadow-glow">
                <FileSearch size={18} />
              </div>
              <div className="leading-tight">
                <div className="text-sm font-semibold">NH-XX Document Assistant</div>
                <div className="text-[11px] text-ink-muted">
                  Cited answers from project records
                </div>
              </div>
            </div>
          </div>

          <div className="card p-6 sm:p-7">
            <h2 className="text-xl font-semibold tracking-tight">Sign in</h2>
            <p className="mt-1 text-sm text-ink-muted">
              Use a demo account or your own credentials.
            </p>

            <form onSubmit={submit} className="mt-6 space-y-4">
              <div>
                <label className="label" htmlFor="email">
                  Email
                </label>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className="input"
                  autoComplete="username"
                  required
                />
              </div>
              <div>
                <label className="label" htmlFor="password">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  className="input"
                  autoComplete="current-password"
                  required
                />
              </div>

              {localError && (
                <p className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                  {localError}
                </p>
              )}

              <button type="submit" className="btn-accent w-full py-2.5" disabled={busy}>
                {busy ? <Spinner /> : <Lock size={15} />}
                {busy ? "Signing in…" : "Sign in"}
                {!busy && <ArrowRight size={15} />}
              </button>
            </form>

            <div className="mt-6 border-t border-slate-100 pt-4">
              <p className="mb-2.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-ink-muted">
                Demo accounts · password Demo@1234
              </p>
              <div className="grid grid-cols-2 gap-2">
                {DEMO.map((account) => (
                  <button
                    key={account.email}
                    type="button"
                    onClick={() => {
                      setEmail(account.email);
                      setPassword("Demo@1234");
                    }}
                    className={
                      "rounded-xl border px-3 py-2 text-left transition " +
                      (email === account.email
                        ? "border-brand-300 bg-brand-50/70"
                        : "border-slate-200/80 bg-white hover:border-slate-300 hover:bg-slate-50")
                    }
                  >
                    <div className="text-[12px] font-semibold text-ink">{account.label}</div>
                    <div className="text-[11px] text-ink-muted">{account.detail}</div>
                  </button>
                ))}
              </div>
            </div>
          </div>

          <p className="mt-4 text-center text-[11px] text-ink-muted">
            JWT session · 8 hour expiry · bcrypt password hashing
          </p>
        </div>
      </section>
    </div>
  );
}
