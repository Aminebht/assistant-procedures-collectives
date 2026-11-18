"""Cache disque de l'OCR : une image n'est lue qu'une fois.

Réindexer ou relancer `make audit` ne rappelle pas le fournisseur. Base SQLite (`OCR_CACHE`,
`.cache/ocr.sqlite` par défaut, ignorée par git) ; la clé porte le fournisseur, le modèle, la
version de la consigne et l'image exacte.
"""

import hashlib
import sqlite3
from pathlib import Path

from app.ocr.base import VERSION_CONSIGNE, OcrProvider


class CachedOcr:
    def __init__(self, inner: OcrProvider, path: Path) -> None:
        self.inner = inner
        self.name = inner.name
        self.model = inner.model
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(path) as db:
            db.execute("create table if not exists lectures (cle text primary key, texte text)")

    def lire(self, png: bytes) -> str:
        entete = "\0".join([self.name, self.model, VERSION_CONSIGNE]).encode()
        cle = hashlib.sha256(entete + b"\0" + png).hexdigest()
        with sqlite3.connect(self._path) as db:
            ligne = db.execute("select texte from lectures where cle = ?", (cle,)).fetchone()
        if ligne:
            return ligne[0]
        texte = self.inner.lire(png)
        with sqlite3.connect(self._path) as db:
            db.execute("insert or replace into lectures values (?, ?)", (cle, texte))
        return texte
