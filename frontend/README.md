# E-Learning Frontend

React + TypeScript frontend for the e-learning platform, built with Vite.

## Prerequisites

- Node.js 20+ (Node 22 recommended)
- npm 10+

## Getting Started

```bash
cd frontend
npm install
npm run dev
```

This starts the dev server at [http://localhost:5173](http://localhost:5173) with hot module reload.

## Available Scripts

| Command | Description |
|---|---|
| `npm run dev` | Start the local dev server with HMR |
| `npm run build` | Type-check and build the production bundle into `dist/` |
| `npm run preview` | Serve the built `dist/` bundle locally to sanity-check a production build |
| `npm run lint` | Run ESLint over the project |
| `npm run typecheck` | Run the TypeScript compiler with no output, just to check types |

## Environment Variables

Create a `.env.local` file in `frontend/` to override defaults (this file is gitignored):

```
VITE_API_BASE_URL=http://localhost:8000/api
```

`VITE_API_BASE_URL` is read in [src/lib/api.ts](src/lib/api.ts) and defaults to `/api` (useful with a dev-server proxy) if unset.

## Project Structure

```
frontend/
  src/
    components/    # reusable, presentational components (Button, etc.)
    pages/          # route-level views (Home, etc.)
    hooks/          # custom React hooks
    lib/            # api client, helpers, utils
    styles/         # global styles + design tokens
    App.tsx         # route table
    main.tsx        # app entry point
```

See [CLAUDE.md](CLAUDE.md) for coding conventions and [DESIGN.md](DESIGN.md) for the visual design system (colors, typography, spacing, components) that all UI should follow.
