# Repository Guidelines

## Project Structure & Module Organization
- `index.html` and `index.tsx` bootstrap the Vite + React app.
- `App.tsx` hosts the main layout and state orchestration.
- `components/` contains UI building blocks (e.g., `Map.tsx`, `ResultsPanel.tsx`); `components/icons/` holds icon React components.
- `services/` isolates external integrations (e.g., `services/geminiService.ts` for Gemini API calls).
- `types.ts` defines shared TypeScript types used across the app.
- `metadata.json`, `vite.config.ts`, and `tsconfig.json` contain app metadata and build configuration.

## Build, Test, and Development Commands
- `npm install`: install dependencies.
- `npm run dev`: start the local dev server with hot reload.
- `npm run build`: create the production build output.
- `npm run preview`: serve the production build locally for verification.

## Coding Style & Naming Conventions
- Use TypeScript + React with ES modules; prefer typed props and state.
- Indentation is 2 spaces; keep semicolons and existing formatting consistent (no formatter configured).
- Component files use `PascalCase` (e.g., `Map.tsx`), functions/variables use `camelCase`.
- Keep service logic in `services/` and UI-only logic in `components/`.

## Testing Guidelines
- No test framework is configured yet.
- If you add tests, document the runner and add a `npm run test` script; use `*.test.tsx` or `__tests__/` near related modules.

## Commit & Pull Request Guidelines
- Follow Conventional Commit style seen in history: `feat: ...`, `refactor: ...`, `fix: ...`.
- PRs should include a concise summary, test/verification steps, and screenshots or clips for UI changes.

## Security & Configuration Tips
- Store secrets in `.env.local` and never commit them.
- Required keys: `GEMINI_API_KEY` (Gemini) and `REACT_APP_GOOGLE_MAPS_API_KEY` (Google Maps).
