import type { ReactNode } from "react";
import { NavLink, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { FileSearch, LogOut, MessageSquare, ScrollText, Star } from "lucide-react";

import { Spinner } from "./components/Spinner";
import { useAuth } from "./hooks/useAuth";
import { AdminDocumentsPage } from "./pages/AdminDocuments";
import { AdminFeedbackPage } from "./pages/AdminFeedback";
import { ChatPage } from "./pages/Chat";
import { LoginPage } from "./pages/Login";

function NavItem({ to, icon, label }: { to: string; icon: ReactNode; label: string }) {
  return (
    <NavLink
      to={to}
      end={to === "/"}
      className={({ isActive }) =>
        "flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 transition " +
        (isActive
          ? "bg-brand-50 text-brand-700"
          : "text-slate-600 hover:bg-slate-50 hover:text-slate-900")
      }
    >
      {icon}
      {label}
    </NavLink>
  );
}

function TopBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <header className="flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4">
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
            <FileSearch className="h-4 w-4" />
          </div>
          <span className="text-sm font-semibold text-slate-800">Document Assistant</span>
        </div>
        <nav className="flex items-center gap-1 text-sm">
          <NavItem to="/" icon={<MessageSquare className="h-3.5 w-3.5" />} label="Chat" />
          {user?.role === "admin" && (
            <>
              <NavItem
                to="/admin/documents"
                icon={<ScrollText className="h-3.5 w-3.5" />}
                label="Documents"
              />
              <NavItem
                to="/admin/feedback"
                icon={<Star className="h-3.5 w-3.5" />}
                label="Feedback"
              />
            </>
          )}
        </nav>
      </div>

      <div className="flex items-center gap-3 text-xs text-slate-500">
        <div className="text-right">
          <div className="font-medium text-slate-700">{user?.name}</div>
          <div className="capitalize">
            {user?.role.replace("_", " ")}
            {user?.packages.length ? ` · ${user.packages.join(", ")}` : ""}
          </div>
        </div>
        <button
          className="btn-ghost px-2 py-1"
          onClick={() => {
            logout();
            navigate("/login");
          }}
          title="Sign out"
        >
          <LogOut className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}

export default function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center gap-2 text-sm text-slate-500">
        <Spinner /> Restoring session…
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
    <div className="min-h-screen">
      <TopBar />
      <Routes>
        <Route path="/" element={<ChatPage />} />
        <Route
          path="/admin/documents"
          element={user.role === "admin" ? <AdminDocumentsPage /> : <Navigate to="/" replace />}
        />
        <Route
          path="/admin/feedback"
          element={user.role === "admin" ? <AdminFeedbackPage /> : <Navigate to="/" replace />}
        />
        <Route path="/login" element={<Navigate to="/" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
