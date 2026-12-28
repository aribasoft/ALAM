import { createContext, useContext } from "react";
import { Link, Route, Routes } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowRight,
  Database,
  Server,
  RefreshCw,
  Layers,
  LockKeyhole,
} from "lucide-react";
import { check, ApiError } from "./api/client";

const AuthContext = createContext<{ user: null }>({ user: null });
function useCheck(kind: "health" | "ready") {
  return useQuery({
    queryKey: [kind],
    queryFn: ({ signal }) => check(kind, signal),
    retry: false,
    refetchOnWindowFocus: false,
  });
}
function Status() {
  const live = useCheck("health");
  const ready = useCheck("ready");
  const checking = live.isFetching || ready.isFetching;
  const healthy = live.isSuccess && ready.isSuccess;
  return (
    <>
      <div className="flex flex-wrap justify-between items-center gap-4 mb-8">
        <h1 className="text-3xl font-semibold tracking-tight">
          Platform status
        </h1>
        <button
          className="flex gap-2 items-center bg-white border border-slate-300 rounded-lg px-4 py-2 text-sm font-medium hover:bg-slate-50 disabled:opacity-60"
          disabled={checking}
          onClick={() => {
            void live.refetch();
            void ready.refetch();
          }}
        >
          <RefreshCw size={16} className={checking ? "animate-spin" : ""} />
          Check again
        </button>
      </div>
      <section
        aria-live="polite"
        className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm"
      >
        <div className="bg-slate-900 text-white p-7 flex gap-4 items-center">
          <span
            className={`size-3 rounded-full ring-6 ring-white/10 ${checking ? "bg-slate-400" : healthy ? "bg-emerald-400" : "bg-amber-400"}`}
          />
          <h2 className="text-xl font-medium">
            {checking
              ? "Checking services…"
              : healthy
                ? "All checks passed"
                : "Check failed"}
          </h2>
        </div>
        {[
          { label: "API server", Icon: Server, q: live },
          { label: "PostgreSQL & Redis", Icon: Database, q: ready },
        ].map(({ label, Icon, q }) => (
          <div
            key={label}
            className="flex flex-wrap items-center gap-4 p-6 border-b border-slate-100"
          >
            <Icon className="text-slate-500" size={22} />
            <div className="flex-1">
              <h3 className="font-semibold">{label}</h3>
              <p className="text-xs text-slate-500 mt-1 break-all">
                {q.isFetching
                  ? "Checking…"
                  : q.isError
                    ? q.error instanceof ApiError && q.error.requestId
                      ? "Request " + q.error.requestId
                      : "Unable to verify service"
                    : "Checked at " + q.data}
              </p>
            </div>
            <strong
              className={`rounded-full px-3 py-1 text-xs ${q.isFetching ? "bg-slate-100" : q.isError ? "bg-amber-50 text-amber-800" : "bg-emerald-50 text-emerald-800"}`}
            >
              {q.isFetching ? "Pending" : q.isError ? "Unavailable" : "Healthy"}
            </strong>
          </div>
        ))}
      </section>
    </>
  );
}
function Login() {
  const { user } = useContext(AuthContext);
  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-8">
      <LockKeyhole />
      <h1 className="text-2xl font-semibold my-4">Sign in</h1>
      {!user && <p>Sign-in is unavailable in this development build.</p>}
      <Link className="flex items-center gap-2 mt-6 text-blue-700" to="/">
        <ArrowLeft size={16} />
        Platform status
      </Link>
    </section>
  );
}
export default function App() {
  return (
    <AuthContext.Provider value={{ user: null }}>
      <header className="border-b border-slate-200 bg-white">
        <div className="max-w-5xl mx-auto flex items-center justify-between p-5">
          <Link
            to="/"
            className="flex items-center gap-2 font-bold tracking-tight text-xl"
          >
            <Layers className="text-teal-700" />
            {import.meta.env.VITE_APP_NAME || "ALAM"}
          </Link>
          <Link
            to="/login"
            className="flex gap-2 items-center text-sm font-medium"
          >
            Sign in <ArrowRight size={16} />
          </Link>
        </div>
      </header>
      <main className="max-w-2xl mx-auto px-5 py-16">
        <Routes>
          <Route path="/" element={<Status />} />
          <Route path="/login" element={<Login />} />
          <Route
            path="*"
            element={<Link to="/">Return to platform status</Link>}
          />
        </Routes>
      </main>
    </AuthContext.Provider>
  );
}
