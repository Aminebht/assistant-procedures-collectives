# frontend

React 18, Vite, TypeScript strict, Tailwind, composants Radix au style shadcn
(`src/components/ui/`), react-router, react-hook-form, vitest.

## Lancer

```sh
npm ci
npm run dev        # seul : http://localhost:5173, /api relayé vers le port 4000
                   # (make dev lui passe FRONTEND_PORT et BACKEND_PORT du .env)
```

## Vérifier

```sh
npm test           # vitest (jsdom)
npm run typecheck  # tsc --noEmit
npm run lint       # ESLint (règles des hooks), aucun avertissement toléré
npm run build
```

## Règles

- TypeScript strict, pas de `any`.
- Zod aux frontières : toute réponse de l'API est validée par un schéma de `src/api/schemas.ts`,
  et l'appel passe par `src/api/endpoints.ts`. Le contrat est `../backend/API.md`.
- Un dossier par fonctionnalité dans `src/features/`, les écrans dans `src/pages/`.
- Les tests sont à côté du code (`*.test.ts(x)`).
- Jetons de style dans `src/index.css` (variables HSL shadcn, accent `--primary 18 85% 50%`).
