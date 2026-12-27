---
name: alam-react-frontend
description: >
  React + TypeScript + Tailwind frontend guidance for the ALAM dashboard. Use
  when building or editing frontend pages/components (login, dashboard, nodes,
  node groups, playbook library, job launch dialog, job history/detail/log
  viewer, users, audit), API client code, auth state handling, form validation,
  or frontend tests.
---

# ALAM React Frontend

## Purpose
Build the ALAM operator dashboard: a clear, role-aware SPA over the `/api/v1/` backend. The frontend is a convenience layer; the server enforces every permission. Never treat UI hiding as security.

## When to use this skill
- Creating a page, component, hook, or API helper in `frontend/`.
- Wiring auth (login, silent refresh, logout) and protected/role-aware routing.
- Rendering job status, logs, and node metrics safely.
- Writing Vitest/Testing Library tests or fixing lint/type errors.

## Responsibilities
- Follow the planned stack: React + TypeScript + Vite + Tailwind + TanStack Query + React Router (pin exact versions when M1 lands).
- Keep server state in TanStack Query; local UI state in components; no duplicated server data in global stores.
- Render all user-controlled data (logs, node names, playbook params) as plain text — never `dangerouslySetInnerHTML` on server data.
- Centralize API calls in one client (`src/api/` planned), with consistent error handling for the error envelope.
- Implement auth per ADR-001 (access token in memory, refresh cookie; do not persist tokens in `localStorage` unless ADR revised).
- Show honest status: loading, empty, error, forbidden states for every data view.

## Required knowledge
- TypeScript strict mode, React function components/hooks, TanStack Query, React Router data/route protection, Tailwind, accessible form patterns, Vitest + Testing Library, fetch/axios behavior with credentials.
- Docs: `API_DOCUMENTATION.md`, `AUTHENTICATION_AND_RBAC.md`, `DEVELOPMENT_SETUP.md`, `CONFIGURATION.md` (`VITE_API_BASE_URL`, `VITE_APP_NAME`).

## Development workflow
1. Check the API contract in `API_DOCUMENTATION.md`; if an endpoint is Planned and backend not yet implemented, mock/fixture only in dev and label clearly.
2. Define TypeScript types for request/response models in a shared types module.
3. Add query/mutation hooks in `src/api/` or feature folder; handle envelope errors.
4. Build component/page with loading/empty/error/forbidden states; accessible labels.
5. Add/extend tests; run `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`.
6. Update docs status where relevant.

## Coding standards
- Strict TS; no `any` unless unavoidable with a comment; prefer `unknown` + narrowing.
- Components small and focused; no business logic in JSX; extract hooks for reuse.
- Consistent naming: PascalCase components, camelCase hooks/utils, `use*` hooks.
- Tailwind utility classes; shared primitives in `src/components/` once established; no inline hex colors (use theme tokens).
- Forms: controlled inputs + client-side validation mirroring server rules; show field-level errors; credentials forms use `type=password` and never prefill existing secrets.
- Poll job status with TanStack Query `refetchInterval` while `queued`/`running`/`cancelling`; stop polling on terminal states.
- Log viewer: text-only `<pre>` rendering; no HTML injection; virtualize or paginate large logs.
- File layout (planned): `src/api/`, `src/components/`, `src/pages/`, `src/hooks/`, `src/types/`, `src/lib/`.

## Security requirements
- Never store access tokens or refresh tokens in `localStorage`/`sessionStorage` unless ADR-001 is formally revised.
- Never render untrusted strings as HTML; escape by default (React text nodes).
- Never log tokens, cookies, or credential payloads to console.
- Role-based UI gating (Admin/Operator/Viewer) only improves UX; still handle 403 responses gracefully.
- Send requests with credentials as configured; respect `CORS_ALLOWED_ORIGINS`; do not disable TLS verification.
- Do not embed secrets or internal hostnames in the bundle; only `VITE_*` public values.
- If adding a rich-text/log viewer, ensure the sanitizer is on the client and the server already redacts secrets.

## Testing requirements
- Component tests for forms: validation, disabled states, submit payload shape.
- Route tests: unauthenticated redirect to login; role-gated page shows 403 state.
- API client tests: envelope error mapping, 401 refresh path (mocked).
- Job log rendering test: `<img onerror>`/script payload appears as text, not executed (SEC-T13).
- Build must pass (`npm run build`) and typecheck clean in CI.

## Common mistakes
- Assuming backend endpoints exist — they are Planned until implemented; use fixtures for UI dev.
- Scoping role checks only in UI or hiding buttons without handling server 403.
- Using `dangerouslySetInnerHTML` or `eval` on log content.
- Polling forever after job terminal state; forgetting to stop timers on unmount.
- Storing JWTs in localStorage; sending credentials in query strings.
- Hard-coding API base URLs; bypassing the centralized API client.
- Off-by-one pagination or ignoring page size limits.
- Using incompatible Tailwind/React major versions without checking `TECHNOLOGY_STACK.md`.

## Project-specific instructions
- Pages (planned): Login, Dashboard, Nodes (list/detail/form), Node Groups, Playbook Library, Jobs (list/detail with log viewer and cancel), Users, Audit, Settings (later).
- Environment: `VITE_API_BASE_URL` (default `/api/v1` behind Nginx), `VITE_APP_NAME=ALAM`.
- Job status labels: queued/running/cancelling/succeeded/failed/cancelled (+ pending_approval M6).
- Roles: Admin/Operator/Viewer; Admin manages users/playbooks, Operator runs jobs, Viewer read-only.
- Never claim frontend features work if backend is not implemented; label `Planned` / `Not Yet Verified`.
