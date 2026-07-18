# Frontend — CLAUDE.md

Instructions for working on the frontend of the e-learning project.

## Tech Stack

- **React** (with Vite as the build tool)
- **TypeScript** — all new code is `.ts` / `.tsx`, no plain `.js`
- **React Router** for routing
- **CSS Modules** (or plain CSS files scoped per component) for styling — no CSS-in-JS libraries
- **fetch** for API calls — no axios unless a real need comes up

Keep the stack minimal. Don't add a state management library (Redux, Zustand, etc.) unless the app's state actually outgrows React's built-in `useState` / `useContext`.

## Source Structure & Convention

```
frontend/
  src/
    components/    # reusable, presentational components
    pages/          # route-level views
    hooks/          # custom hooks
    lib/            # api clients, helpers, utils
    styles/         # global styles, tokens derived from DESIGN.md
```

- One component per file, named the same as the component (`Button.tsx`, `Button.module.css`).
- Function components only, no class components.
- Props typed with an interface named `<Component>Props`.
- Keep components small and focused — split when a file mixes multiple concerns (data fetching + layout + presentation).
- Co-locate a component's styles and tests next to it, not in a parallel tree.
- Prefer composition over prop-drilling deep configuration; lift state only as high as it needs to go.
- No default exports for components — use named exports for easier refactors and consistent imports.
- Naming: `PascalCase` for components, `camelCase` for functions/variables, `SCREAMING_SNAKE_CASE` for constants.

## Workflow

- Implement the requested code and run type checking (e.g. `tsc --noEmit`) to confirm it compiles. Don't run the dev server, build, or manual testing to verify behavior — the user verifies functionality themselves.
- Don't spend effort on performance optimization unless explicitly asked — the user handles performance tuning separately.

## Design

Whenever you build or modify UI, check [DESIGN.md](DESIGN.md) first for colors, typography, spacing, border radius, and component specs (buttons, cards, inputs, badges, etc.). Use its design tokens rather than inventing new hex values, font sizes, or spacing — consistency with that system is the goal for anything user-facing.
