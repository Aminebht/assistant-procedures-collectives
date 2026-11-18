from fastapi.testclient import TestClient

from app.chat.schemas import AnswerRequest
from app.config import ConfigurationError, get_settings
from app.embeddings import get_embedder
from app.llm import get_provider
from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_answer_requires_the_internal_token():
    body = {"question": "?", "etude_id": "e", "dossier_id": "d"}
    assert client.post("/v1/assistant/reply", json=body).status_code == 401
    wrong = {"x-internal-token": "faux"}
    assert client.post("/v1/assistant/reply", json=body, headers=wrong).status_code == 401


def test_an_empty_dossier_id_is_refused():
    headers = {"x-internal-token": get_settings().internal_token}
    body = {"question": "?", "etude_id": "e", "dossier_id": ""}
    assert client.post("/v1/assistant/reply", json=body, headers=headers).status_code == 422


def test_dossier_id_is_optional():
    assert AnswerRequest(question="?", etude_id="e").dossier_id is None
    assert AnswerRequest(question="?", etude_id="e", dossier_id=None).dossier_id is None


def test_a_missing_key_answers_503_with_its_code():
    def missing_key():
        raise ConfigurationError("GROQ_API_KEY est vide")

    app.dependency_overrides[get_provider] = missing_key
    app.dependency_overrides[get_embedder] = lambda: None
    try:
        headers = {"x-internal-token": get_settings().internal_token}
        body = {"question": "?", "etude_id": "e", "dossier_id": "d"}
        response = client.post("/v1/assistant/reply", json=body, headers=headers)
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json() == {"detail": "GROQ_API_KEY est vide", "code": "configuration"}
