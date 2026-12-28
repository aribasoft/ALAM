import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  KeyRound,
  Mail,
  UserRound,
  ShieldCheck,
} from "lucide-react";
import { LoginLayout } from "./LoginLayout";
import { Logo } from "./Logo";
import {
  message,
  registrationStatus,
  signIn,
  submitPublic,
} from "./api/session";

const pages = {
  login: {
    title: "Sign in to ALAM",
    description: "Enter your account details to continue.",
    label: "Sign in",
  },
  register: {
    title: "Register the first Admin",
    description:
      "Set up the administrator who will manage users and roles on this server.",
    label: "Register Admin",
  },
  "forgot-password": {
    title: "Forgot password?",
    description: "Enter your account email to request a password reset link.",
    label: "Send reset link",
  },
  "reset-password": {
    title: "Choose a new password",
    description:
      "Use at least 12 characters. All active sessions will be signed out.",
    label: "Reset password",
  },
};
type Mode = keyof typeof pages;
export function useRegistration(enabled: boolean) {
  return useQuery({
    queryKey: ["registration"],
    queryFn: registrationStatus,
    retry: false,
    enabled,
  });
}
function PasswordInput({
  label,
  name,
  login = false,
  showIcon,
}: {
  label: string;
  name: string;
  login?: boolean;
  showIcon: boolean;
}) {
  const [visible, setVisible] = useState(false);
  return (
    <div>
      <div className="flex items-center justify-between">
        <label htmlFor={name}>{label}</label>
        {login && (
          <Link className="auth-link" to="/forgot-password">
            Forgot password?
          </Link>
        )}
      </div>
      <div className="relative mt-2">
        {showIcon && <LockKeyhole size={18} />}
        <input
          className="pr-12 text-sm"
          id={name}
          name={name}
          type={visible ? "text" : "password"}
          required
          autoComplete={login ? "current-password" : "new-password"}
          minLength={login ? 1 : 12}
          maxLength={1024}
          placeholder={
            login
              ? "Enter your password"
              : name === "confirm"
                ? "Repeat your password"
                : "At least 12 characters"
          }
        />
        <button
          type="button"
          aria-label={(visible ? "Hide " : "Show ") + label.toLowerCase()}
          className="absolute right-0 inset-y-0 px-3 text-slate-500"
          onClick={() => setVisible(!visible)}
        >
          {visible ? <EyeOff size={17} /> : <Eye size={17} />}
        </button>
      </div>
    </div>
  );
}
export function AuthPage({
  mode,
  registration,
}: {
  mode: Mode;
  registration?: Awaited<ReturnType<typeof registrationStatus>>;
}) {
  const location = useLocation();
  const [link] = useState(() => new URLSearchParams(location.hash.slice(1)));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [sent, setSent] = useState(false);
  const cache = useQueryClient();
  const navigate = useNavigate();
  const { title, label, description } = pages[mode];
  const login = mode === "login",
    register = mode === "register",
    reset = mode === "reset-password",
    forgot = mode === "forgot-password";
  useEffect(() => {
    if (reset && location.hash)
      window.history.replaceState(
        window.history.state,
        "",
        window.location.pathname,
      );
  }, [location.hash, reset]);
  const invalid = reset && (!link.get("token") || !link.get("uid"));
  const closed = register && registration?.open === false;
  const notice = location.state?.notice;
  useEffect(() => {
    const previous = document.title;
    document.title = login ? title : title + " · ALAM";
    return () => {
      document.title = previous;
    };
  }, [login, title]);
  const splitLayout = login || register;
  const content = (
    <section
      className={
        splitLayout ? "w-full max-w-[410px]" : "panel mx-auto max-w-md"
      }
    >
      {!splitLayout && <Logo />}
      <h1
        className={
          splitLayout
            ? "text-[1.75rem] sm:text-[2rem] font-bold leading-tight"
            : "text-center"
        }
      >
        {sent
          ? "Check your email"
          : closed
            ? "Registration closed"
            : invalid
              ? "Reset link missing"
              : title}
      </h1>
      <p
        className={
          splitLayout
            ? register
              ? "text-slate-500 mt-2 mb-5"
              : "text-slate-500 mt-2 mb-8"
            : "text-center text-sm text-slate-600 leading-6 mt-2 mb-6"
        }
      >
        {sent
          ? "If an active account matches that email, you’ll receive a link. Use the latest email within 30 minutes."
          : closed
            ? "An administrator has already set up this server. Ask them to create your account."
            : invalid
              ? "Open the complete link from your email or request a new one."
              : description}
      </p>
      {login && notice && (
        <p
          role="status"
          className="bg-teal-50 text-teal-900 rounded-lg mb-4 p-3 text-sm"
        >
          {notice}
        </p>
      )}
      {!sent && !invalid && !closed && (
        <form
          className={login ? "grid gap-5" : "grid gap-4"}
          onSubmit={async (event) => {
            event.preventDefault();
            const fields = Object.fromEntries(
              new FormData(event.currentTarget),
            ) as Record<string, string>;
            if ((register || reset) && fields.password !== fields.confirm) {
              setError("Passwords do not match.");
              return;
            }
            delete fields.confirm;
            setBusy(true);
            setError("");
            try {
              if (login) {
                const code = fields.factor.trim();
                delete fields.factor;
                if (code)
                  fields[code.length === 6 ? "otp" : "recovery_code"] = code;
                await signIn(fields);
                navigate("/account", { replace: true });
              } else {
                if (reset) {
                  fields.uid = link.get("uid")!;
                  fields.token = link.get("token")!;
                }
                await submitPublic(mode, fields);
                if (forgot) {
                  setSent(true);
                  return;
                }
                if (register)
                  cache.setQueryData(["registration"], {
                    open: false,
                    code_issued: false,
                  });
                navigate("/login", {
                  replace: true,
                  state: {
                    notice: register
                      ? "Admin account created. Sign in with your new credentials."
                      : "Password reset. Sign in with your new password.",
                  },
                });
              }
            } catch (e) {
              setError(message(e));
            } finally {
              setBusy(false);
            }
          }}
        >
          {register && (
            <>
              <label>
                Registration code
                <span className="relative">
                  <KeyRound size={18} />
                  <input
                    required
                    name="code"
                    type="password"
                    autoComplete="one-time-code"
                    placeholder="Enter your registration code"
                  />
                </span>
              </label>
              <details className="-mt-2 text-sm text-slate-600">
                <summary className="cursor-pointer auth-link">
                  {registration?.code_issued
                    ? "Need a new code?"
                    : "Get a registration code"}
                </summary>
                <p className="mt-2">In the server’s backend directory, run</p>
                <code className="block break-words my-2 bg-slate-100 rounded-lg p-2 text-xs">
                  uv run python manage.py registration_code
                </code>
                Each code expires in 30 minutes and replaces the previous code.
              </details>
            </>
          )}
          {splitLayout && (
            <label>
              Username
              <span className="relative">
                <UserRound size={18} />
                <input
                  placeholder="Enter your username"
                  required
                  name="username"
                  autoComplete="username"
                  maxLength={150}
                />
              </span>
            </label>
          )}
          {(register || forgot) && (
            <label>
              Email address
              <span className="relative">
                {register && <Mail size={18} />}
                <input
                  placeholder={
                    register ? "Enter your email address" : undefined
                  }
                  name="email"
                  type="email"
                  required
                  autoComplete="email"
                  maxLength={254}
                />
              </span>
            </label>
          )}
          {!forgot && (
            <PasswordInput
              label={reset ? "New password" : "Password"}
              name="password"
              login={login}
              showIcon={splitLayout}
            />
          )}
          {(register || reset) && (
            <PasswordInput
              label="Confirm password"
              name="confirm"
              showIcon={splitLayout}
            />
          )}
          {login && (
            <label>
              <span className="flex justify-between">
                Authenticator or recovery code{" "}
                <span
                  aria-hidden="true"
                  className="text-xs font-normal text-slate-500"
                >
                  If enabled
                </span>
              </span>
              <span className="relative">
                <ShieldCheck size={18} />
                <input
                  name="factor"
                  autoComplete="one-time-code"
                  placeholder="Enter your code"
                  maxLength={32}
                  pattern="[0-9]{6}|[a-f0-9]{32}"
                />
              </span>
            </label>
          )}
          {error && <p role="alert">{error}</p>}
          <button disabled={busy} className="primary mt-1">
            {busy ? "Please wait…" : label}
            <ArrowRight size={16} />
          </button>
        </form>
      )}
      <div className="flex flex-wrap gap-3 justify-between mt-5 text-sm">
        {login && registration?.open && (
          <p className="w-full text-center text-slate-500 mt-2">
            New installation?{" "}
            <Link className="auth-link inline-block" to="/register">
              Register the first Admin
            </Link>
          </p>
        )}
        {!login && (
          <Link
            className={register ? "auth-link mx-auto" : "auth-link"}
            to="/login"
          >
            Back to sign in
          </Link>
        )}
        {reset && (
          <Link className="auth-link" to="/forgot-password">
            Request a new link
          </Link>
        )}
        {sent && (
          <button className="auth-link" onClick={() => setSent(false)}>
            Try another email
          </button>
        )}
      </div>
    </section>
  );
  return splitLayout ? <LoginLayout>{content}</LoginLayout> : content;
}
