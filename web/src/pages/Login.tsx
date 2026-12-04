import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileSearch, Lock } from "lucide-react";

import { Spinner } from "../components/Spinner";
import { useAuth } from "../hooks/useAuth";

const DEMO = [
  { email: "admin@demo.com", label: "Admin" },
  { email: "engineer1@demo.com", label: "Engineer · PKG-1" },
  { email: "engineer2@demo.com", label: "Engineer · PKG-2" },
  { email: "headoffice@demo.com", label: "Head office" },
];

export function LoginPage() {
  const { login, error } = useAuth();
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
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-b from-slate-50 to-slate-100 p-6">
      <div className="w-full max-w-md">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white">
            <FileSearch className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900">NH-XX Document Assistant</h1>
            <p className="text-xs text-slate-500">
              Cited answers from contract, specification and site records
            </p>
          </div>
        </div>

        <form onSubmit={submit} className="card space-y-4 p-6">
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

          {(localError || error) && (
            <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {localError ?? error}
            </p>
          )}

          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? <Spinner /> : <Lock className="h-4 w-4" />}
            {busy ? "Signing in…" : "Sign in"}
          </button>

          <div className="border-t border-slate-100 pt-3">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
              Demo accounts · password Demo@1234
            </p>
            <div className="flex flex-wrap gap-2">
              {DEMO.map((account) => (
                <button
                  key={account.email}
                  type="button"
                  onClick={() => {
                    setEmail(account.email);
                    setPassword("Demo@1234");
                  }}
                  className="rounded-full border border-slate-200 px-2.5 py-1 text-xs text-slate-600 hover:border-brand-300 hover:bg-brand-50"
                >
                  {account.label}
                </button>
              ))}
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
