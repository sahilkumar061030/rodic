import type { ReactNode } from "react";
import { NavLink, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import {
  FileSearch,
  LogOut,
  MessageSquare,
  ScrollText,
  ShieldCheck,
  Sparkles,
  Star,
} from "lucide-react";

import { Spinner } from "./components/Spinner";
import { useAuth } from "./hooks/useAuth";
import { AdminDocumentsPage } from "./pages/AdminDocuments";
import { AdminFeedbackPage } from "./pages/AdminFeedback";
import { ChatPage } from "./pages/Chat";
import { LoginPage } from "./pages/Login";

function initials(name?: string) {
  if (!name) return "?";
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

function NavItem({
  to,
  icon,
  label,
  compact,
}: {
  to: string;
  icon: ReactNode;
  label: string;
  compact?: boolean;
}) {
  if (compact) {
    return (
      <NavLink
        to={to}
        end={to === "/"}
        className={({ isActive }) =>
          "flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold transition " +
          (isActive
            ? "bg-ink text-white shadow-card"
            : "bg-white text-ink-muted ring-1 ring-slate-200/80 hover:text-ink")
        }
      >
        {icon}
        {label}
      </NavLink>
    );
  }
  return (
    <NavLink
      to={to}
      end={to === "/"}
      className={({ isActive }) => "nav-link " + (isActive ? "nav-link-active" : "")}
    >
      {icon}
      {label}
    </NavLink>
  );
}

function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const isAdmin = user?.role === "admin";

  return (
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-[268px] flex-col overflow-hidden bg-ink px-4 py-5 lg:flex">
      <div
        aria-hidden
        className="pointer-events-none absolute -left-24 -top-24 h-64 w-64 rounded-full bg-brand-500/25 blur-3xl"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -bottom-32 -right-16 h-64 w-64 rounded-full bg-accent-500/20 blur-3xl"
      />

      <div className="relative flex items-center gap-2.5 px-1">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand-400 to-accent-500 text-white shadow-glow">
          <FileSearch size={18} />
        </div>
        <div className="leading-tight">
          <div className="text-[13px] font-semibold text-white">NH-XX Assistant</div>
          <div className="text-[11px] text-slate-400">Grounded document answers</div>
        </div>
      </div>

      <nav className="relative mt-7 space-y-1">
        <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          Workspace
        </p>
        <NavItem to="/" icon={<MessageSquare size={16} />} label="Ask documents" />
        {isAdmin && (
          <>
            <NavItem to="/admin/documents" icon={<ScrollText size={16} />} label="Documents" />
            <NavItem to="/admin/feedback" icon={<Star size={16} />} label="Feedback" />
          </>
        )}
      </nav>

      <div className="relative mt-6 rounded-2xl border border-white/10 bg-white/[0.04] p-3.5">
        <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-brand-200">
          <ShieldCheck size={14} />
          Access scoped
        </div>
        <p className="mt-1.5 text-[12px] leading-relaxed text-slate-400">
          {user?.role === "engineer"
            ? `Only ${user.packages.join(", ") || "assigned packages"} and shared documents reach the prompt.`
            : "Every passage is filtered in SQL before it reaches the model."}
        </p>
      </div>

      <div className="relative mt-auto">
        <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.05] p-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-slate-200 to-slate-400 text-[12px] font-bold text-ink">
            {initials(user?.name)}
          </div>
          <div className="min-w-0 flex-1 leading-tight">
            <div className="truncate text-[13px] font-semibold text-white">{user?.name}</div>
            <div className="truncate text-[11px] capitalize text-slate-400">
              {user?.role.replace("_", " ")}
            </div>
          </div>
          <button
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-white/10 hover:text-white"
            onClick={() => {
              logout();
              navigate("/login");
            }}
            title="Sign out"
            aria-label="Sign out"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </aside>
  );
}

function MobileBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const isAdmin = user?.role === "admin";

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 px-4 py-3 backdrop-blur lg:hidden">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-accent-500 text-white">
            <FileSearch size={16} />
          </div>
          <span className="text-sm font-semibold">NH-XX Assistant</span>
        </div>
        <button
          className="rounded-lg p-1.5 text-ink-muted hover:bg-slate-100"
          onClick={() => {
            logout();
            navigate("/login");
          }}
          aria-label="Sign out"
        >
          <LogOut size={16} />
        </button>
      </div>
      <nav className="mt-2.5 flex items-center gap-1.5 overflow-x-auto pb-0.5">
        <NavItem compact to="/" icon={<MessageSquare size={13} />} label="Ask" />
        {isAdmin && (
          <>
            <NavItem compact to="/admin/documents" icon={<ScrollText size={13} />} label="Documents" />
            <NavItem compact to="/admin/feedback" icon={<Star size={13} />} label="Feedback" />
          </>
        )}
      </nav>
    </header>
  );
}

export default function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-ink text-slate-300">
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/10">
          <Sparkles className="h-5 w-5 animate-pulse text-brand-300" />
        </div>
        <div className="flex items-center gap-2 text-sm">
          <Spinner /> Restoring session…
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <div className="min-h-screen lg:pl-[268px]">
      <Sidebar />
      <MobileBar />
      <main className="min-h-[calc(100vh-3.5rem)] lg:min-h-screen">
        <Routes>
          <Route path="/" element={<ChatPage />} />
          <Route
            path="/admin/documents"
            element={
              user.role === "admin" ? <AdminDocumentsPage /> : <Navigate to="/" replace />
            }
          />
          <Route
            path="/admin/feedback"
            element={
              user.role === "admin" ? <AdminFeedbackPage /> : <Navigate to="/" replace />
            }
          />
          <Route path="/login" element={<Navigate to="/" replace />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
