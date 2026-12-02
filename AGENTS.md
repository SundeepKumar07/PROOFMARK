FRONTEND RULES
- React + Vite + Tailwind CSS, plain JavaScript (JSX), NOT TypeScript.
- Never use dangerouslySetInnerHTML or innerHTML. Render user data as text only.
- No secrets in the frontend. No localStorage/sessionStorage for sensitive data.
- All backend calls go through frontend/src/api/client.js only.
- Client-side validation is for convenience only; the backend is the authority.
- Vite dev server must run on port 5173 with strictPort true (backend CORS depends on it).
- No new dependencies without telling me why.

