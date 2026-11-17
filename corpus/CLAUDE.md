# corpus — les pièces

- `pdf/` : les 47 pièces, générées. `manifest.json` : une ligne par pièce (clé, identifiant,
  pages, pages scannées). `qdrant/pieces.snapshot` : la base vectorielle livrée.
- `build/` : le générateur (`uv run python generer.py`, ou `make corpus`). Il écrit aussi
  `db/seed.sql`. Après une régénération : `make db-reset` puis `make reindex`.
- Toute pièce porte le filigrane « DOCUMENT FICTIF ».
- Un fait réel n'entre dans le corpus que s'il est confirmé par deux sources publiques, listées
  dans `SOURCES.md`. Aucun nom d'administrateur ou de mandataire judiciaire réel.
