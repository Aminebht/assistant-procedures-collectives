"""OCR des images des pièces (pages scannées) : le contrat d'un fournisseur.

Un fournisseur a un `name`, un `model` et `lire(png) -> str`, qui rend le texte de l'image en
suivant `CONSIGNE` : texte fidèle, tableaux en lignes « cellule | cellule », en-tête d'abord.
Ajouter un fournisseur (un OCR local, un autre modèle) : une classe de ce contrat, puis une
entrée dans `app/ocr/factory.py` et dans `OCR_PROVIDER`.

Le texte lu est ensuite traité comme celui d'une page (`app/retrieval/chunking.py`) : un tableau
garde son en-tête, chaque passage dit qu'il vient d'une image.
"""

from typing import Protocol

# Changer la consigne change la clé du cache : les images sont relues avec la nouvelle.
VERSION_CONSIGNE = "1"
CONSIGNE = (
    "Retranscris fidèlement le texte de cette image, extraite d'une pièce de procédure collective "
    "(page scannée). N'ajoute rien, ne corrige rien, ne résume rien : chaque montant, date et "
    "numéro exactement comme écrit. Un tableau : une ligne de texte par ligne du tableau, les "
    "cellules séparées par « | », la ligne d'en-tête d'abord, sans ligne de séparation. Ignore "
    "les filigranes et tampons écrits en travers de la page. Réponds seulement par la "
    "transcription, sans commentaire ni mise en forme Markdown."
)


class OcrProvider(Protocol):
    name: str
    model: str

    def lire(self, png: bytes) -> str: ...
