from types import SimpleNamespace

from app.retrieval.chunking import Passage
from app.retrieval.ingest import Record, build_points, reusable_vectors

VOYAGE = "dense-voyage-voyage-4-lite"
GEMINI = "dense-gemini-gemini-embedding-2"


def record(point_id: str, text: str) -> Record:
    doc = {
        "etude_id": "e",
        "dossier_id": "d",
        "document_id": "doc",
        "nom_fichier": "f.pdf",
        "type_piece": "bail",
    }
    return Record(point_id, doc, 0, Passage(1, text))


class FakeQdrant:
    """Collection existante : {id: (texte, {nom du vecteur: vecteur})}, parcourue par lots de 1."""

    def __init__(self, points: dict[str, tuple[str, dict]], names: list[str]) -> None:
        self.points = points
        self.names = names

    def collection_exists(self, name):
        return True

    def get_collection(self, name):
        vectors = dict.fromkeys(self.names)
        return SimpleNamespace(config=SimpleNamespace(params=SimpleNamespace(vectors=vectors)))

    def scroll(self, name, limit, offset, with_payload, with_vectors):
        ids = sorted(self.points)
        start = offset or 0
        page = [
            SimpleNamespace(id=i, payload={"text": self.points[i][0]}, vector=self.points[i][1])
            for i in ids[start : start + 1]
        ]
        return page, (start + 1 if start + 1 < len(ids) else None)


def test_unchanged_passages_keep_every_dense_vector():
    client = FakeQdrant(
        {
            "a": ("un", {VOYAGE: [1.0], GEMINI: [2.0]}),
            "b": ("deux", {VOYAGE: [3.0], GEMINI: [4.0]}),
        },
        [VOYAGE, GEMINI],
    )
    reused = reusable_vectors(client, "pieces", [record("a", "un"), record("b", "deux")])
    assert reused == {VOYAGE: [[1.0], [3.0]], GEMINI: [[2.0], [4.0]]}


def test_a_changed_or_new_passage_drops_the_old_vectors():
    client = FakeQdrant({"a": ("un", {VOYAGE: [1.0]})}, [VOYAGE])
    assert reusable_vectors(client, "pieces", [record("a", "un modifié")]) == {}
    assert reusable_vectors(client, "pieces", [record("a", "un"), record("c", "neuf")]) == {}


def test_points_carry_every_named_vector_and_the_lexical_one():
    [point] = build_points([record("a", "loyer du bail")], {VOYAGE: [[1.0]], GEMINI: [[2.0]]})
    assert set(point.vector) == {VOYAGE, GEMINI, "lexical"}
    assert point.payload["text"] == "loyer du bail"
