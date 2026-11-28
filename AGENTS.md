# Zippo

Next.js + TypeScript + Tailwind CSS project.

## Development Server

A Next.js development server runs on `$PORT` (default 3000, or 8443 when configured).

- Preview URL: The user can access the running app through the preview panel
- Hot reload: Changes to source files are reflected immediately

## Project Structure

This is the canonical project structure. Start with task-relevant files below. Only follow imports or inspect other files when required, when a documented path is missing, or when the repository contradicts this guide.

- `zippo-frontend/` - Frontend application (Next.js App Router + TypeScript + Tailwind CSS)
  - `zippo-frontend/src/app/` - Next.js App Router layouts and route entrypoints
  - `zippo-frontend/src/components/` - Single-responsibility UI, layout, and feature components
  - `zippo-frontend/src/providers/` - Client state providers (`NoticeProvider`, `CartProvider`, `AppProviders`)
  - `zippo-frontend/src/lib/` - Pure domain utilities (formatting, pricing, storage, demo auth config)
  - `zippo-frontend/src/mock/` - Domain-scoped mock datasets
  - `zippo-frontend/src/types/` - Domain TypeScript types
  - `zippo-frontend/src/index.css` - Global CSS entrypoint and Tailwind CSS v4 import
  - `zippo-frontend/package.json` - Project dependencies and Next.js scripts
  - `zippo-frontend/next.config.ts` - Next.js configuration
  - `zippo-frontend/postcss.config.mjs` - PostCSS configuration with `@tailwindcss/postcss`
- `zippo-backend/` - Backend service directory
- `zippo-docs/` - Project documentation directory
- `.mise.toml` - Toolchain versions for Node.js and pnpm

## Dependencies

- Runtime: Next.js 16, React 19, and React DOM 19
- Styling: Tailwind CSS v4 with `@tailwindcss/postcss`
- TypeScript 5.7
- Formatting: oxfmt

## Styling

This project uses **Tailwind CSS v4** through `@tailwindcss/postcss` configured in `zippo-frontend/postcss.config.mjs`. `zippo-frontend/src/index.css` imports Tailwind with `@import 'tailwindcss';`. Use Tailwind utility classes directly in JSX and put global CSS or Tailwind v4 theme customization in `zippo-frontend/src/index.css`.

`zippo-frontend/src/app/layout.tsx` imports `@/index.css`, so global font wiring belongs in `zippo-frontend/src/index.css`. Keep CSS `@import` statements first, then add any `@font-face` rules and font-family defaults there.

Tailwind emits utility classes in `@layer utilities`, and CSS outside any cascade layer overrides every layer regardless of specificity. Put global element styles, such as resets and defaults for `body`, headings, `button`, or `input`, inside `@layer base { ... }` so utility classes on those elements still apply. Tailwind's Preflight already applies `box-sizing: border-box`, removes default margins, and sets `font: inherit` on form controls, so do not repeat those rules.
