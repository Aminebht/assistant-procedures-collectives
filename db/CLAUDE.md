# db — schéma Postgres

- `migrations/` : migrations SQL au format Supabase (`AAAAMMJJHHMMSS_nom.sql`), appliquées dans
  l'ordre par `apply.sh`. Une modification = une nouvelle migration, jamais la réécriture d'une
  ancienne.
- `seed.sql` est généré par `corpus/build/generer.py` : ne pas le modifier à la main.
- Appliquer : `make db` (base vide seulement) ou `make db-reset`. `apply.sh` ne suit pas les
  migrations déjà passées : une migration neuve n'atteint une base existante que par
  `make db-reset` (ou en la jouant à la main).
- Les tables métier portent l'étude, directement (`etude_id`) ou par leur dossier.
  Quand une table porte à la fois `etude_id` et un dossier ou un utilisateur (`chats`,
  `reunions`), une clé composée `(…, etude_id)` interdit de les mêler entre études
  (`20261102000004`).
