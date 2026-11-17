# backend — API Express

- Lancer : `make dev` depuis la racine. Seul, `npm run dev` lit `../.env` mais pas les adresses
  que le Makefile tire des ports (`DATABASE_URL`, `AI_BACKEND_URL`) : il vise alors 55432 et 8100.
- Tests : `npm test` (jest, base simulée), `npm run typecheck` et `npm run lint` (ESLint).
- Contrat d'API : `API.md`. Le mettre à jour avec toute route nouvelle.

Règles :
- TypeScript strict ; zod valide chaque corps, paramètre et requête entrants.
- Chaque route lit l'étude dans la session (`sessionOf(req)`) et filtre dessus ; un objet d'une
  autre étude répond 404.
- Les routes reçoivent `Db` et `AiClient` en paramètre : pas d'import direct de la base.
- Le logger (`src/logger.ts`) masque `authorization`, les cookies et le nom d'hôte : ne rien
  journaliser qui contourne ces chemins (jeton, mot de passe).
- Tests à côté du code (`*.test.ts`).
