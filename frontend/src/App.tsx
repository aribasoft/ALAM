import { useEffect, useState } from "react";
import {
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useMatch,
  useNavigate,
} from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, LogOut } from "lucide-react";
import { message, restore, signOut, useSession } from "./api/session";
import { Users, AuditLog, Security } from "./Account";
import { Nodes } from "./Nodes";
import { Jobs, Playbooks } from "./Jobs";
import { Logo } from "./Logo";
import { Status } from "./Status";

import { AuthPage, useRegistration } from "./AuthPage";
export default function App() {
  const session = useSession();
  const user = session?.user;
  const cache = useQueryClient();
  const login = useMatch("/login");
  const register = useMatch("/register");
  const splitLayout = login || register;
  const navigate = useNavigate();
  const [error, setError] = useState("");
  useEffect(() => {
    if (session === undefined) void restore();
    if (!session)
      cache.removeQueries({
        predicate: (q) =>
          !["health", "ready", "registration"].includes(String(q.queryKey[0])),
      });
  }, [session, cache]);
  const can = (permission: string) =>
    user &&
    !user.must_change_password &&
    !user.mfa_required &&
    user.permissions?.includes(permission);
  const registration = useRegistration(!user);
  const firstRun = registration.data?.open && !user;
  const screens = [
    {
      path: "/nodes",
      label: "Servers",
      allowed: can("node:read"),
      body: user && <Nodes permissions={user.permissions} />,
    },
    {
      path: "/playbooks",
      label: "Playbooks",
      allowed: can("playbook:read"),
      body: user && <Playbooks permissions={user.permissions} />,
    },
    {
      path: "/jobs",
      label: "Jobs",
      allowed: can("job:read"),
      body: user && <Jobs permissions={user.permissions} />,
    },
    {
      path: "/account",
      label: "Account",
      allowed: !!user,
      body: user && <Security user={user} />,
    },
    {
      path: "/users",
      label: "Users",
      allowed: can("user:read"),
      body: user && <Users user={user} />,
    },
    {
      path: "/audit",
      label: "Audit log",
      allowed: can("audit:read"),
      body: <AuditLog />,
    },
  ];
  return (
    <>
      {!splitLayout && (
        <header className="border-b border-slate-200 bg-white">
          <div className="max-w-5xl mx-auto flex flex-wrap items-center gap-x-7 gap-y-3 p-5">
            <Link
              to="/"
              className="flex items-center gap-2 font-bold tracking-tight text-xl"
            >
              <Logo compact />
              {import.meta.env.VITE_APP_NAME || "ALAM"}
            </Link>
            <nav className="flex flex-wrap gap-4 text-sm font-medium max-sm:order-last max-sm:w-full">
              <NavLink to="/status">Status</NavLink>
              {screens
                .filter((s) => s.allowed)
                .map((s) => (
                  <NavLink key={s.path} to={s.path}>
                    {s.label}
                  </NavLink>
                ))}
            </nav>
            <div className="ml-auto">
              {session === undefined ? (
                ""
              ) : user ? (
                <button
                  className="secondary"
                  onClick={async () => {
                    setError("");
                    try {
                      await signOut();
                      navigate("/login", {
                        replace: true,
                        state: { notice: "You’ve signed out." },
                      });
                    } catch (e) {
                      setError(message(e));
                    }
                  }}
                >
                  <LogOut size={16} />
                  Sign out
                </button>
              ) : (
                <Link
                  to={firstRun ? "/register" : "/login"}
                  className="flex gap-2 items-center text-sm font-medium"
                >
                  {firstRun ? "Register Admin" : "Sign in"}{" "}
                  <ArrowRight size={16} />
                </Link>
              )}
            </div>
          </div>
        </header>
      )}
      <main
        className={splitLayout ? undefined : "max-w-5xl mx-auto px-5 py-12"}
      >
        {error && <p role="alert">{error}</p>}
        <Routes>
          <Route
            path="/"
            element={
              session === undefined || registration.isLoading ? (
                "Checking setup…"
              ) : firstRun ? (
                <Navigate to="/register" replace />
              ) : (
                <Navigate to={user ? "/account" : "/login"} replace />
              )
            }
          />
          <Route
            path="/status"
            element={
              <div className="max-w-2xl mx-auto">
                <Status />
              </div>
            }
          />
          {(
            ["login", "register", "forgot-password", "reset-password"] as const
          ).map((mode) => (
            <Route
              key={mode}
              path={"/" + mode}
              element={
                session === undefined ? (
                  "Checking session…"
                ) : user && mode !== "reset-password" ? (
                  <Navigate to="/account" replace />
                ) : (
                  <AuthPage
                    key={mode}
                    mode={mode}
                    registration={registration.data}
                  />
                )
              }
            />
          ))}
          {screens.map((s) => (
            <Route
              key={s.path}
              path={s.path}
              element={
                session === undefined ? (
                  "Checking session…"
                ) : !user ? (
                  <Navigate to="/login" replace />
                ) : (user.must_change_password || user.mfa_required) &&
                  s.path !== "/account" ? (
                  <Navigate to="/account" replace />
                ) : s.allowed ? (
                  s.body
                ) : (
                  <p role="alert">Access denied.</p>
                )
              }
            />
          ))}
          <Route
            path="*"
            element={<Link to="/">Return to platform status</Link>}
          />
        </Routes>
      </main>
    </>
  );
}
