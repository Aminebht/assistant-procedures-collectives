import json

import httpx
import pytest

from app.config import Settings
from app.embeddings.base import vector_name
from app.embeddings.voyage import VoyageProvider
from app.llm.groq import GroqProvider
from app.ratelimit import QuotaExhausted, RateLimiter, post_with_retry, run_within


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


def mock_client(handler, base_url: str = "https://api.test") -> httpx.Client:
    return httpx.Client(base_url=base_url, transport=httpx.MockTransport(handler))


def test_limiter_spaces_requests_beyond_the_rpm():
    clock = FakeClock()
    limiter = RateLimiter(rpm=2, clock=clock, sleep=clock.sleep)
    for _ in range(3):
        limiter.acquire()
    assert clock.now == 60


def test_limiter_waits_for_the_token_budget():
    clock = FakeClock()
    limiter = RateLimiter(rpm=100, tpm=1000, clock=clock, sleep=clock.sleep)
    limiter.acquire(800)
    limiter.acquire(800)
    assert clock.now == 60


def test_limiter_lets_an_oversized_call_through_alone():
    clock = FakeClock()
    limiter = RateLimiter(rpm=100, tpm=100, clock=clock, sleep=clock.sleep)
    limiter.acquire(5000)
    assert clock.now == 0


def test_retry_follows_retry_after_then_succeeds():
    replies = iter([httpx.Response(429, headers={"retry-after": "3"}), httpx.Response(200)])
    slept: list[float] = []
    client = mock_client(lambda request: next(replies))
    response = post_with_retry(client, "/x", json={}, provider="Test", sleep=slept.append)
    assert response.status_code == 200
    assert slept == [3.0]


def test_daily_quota_fails_at_once():
    body = {"error": {"message": "Rate limit reached on tokens per day (TPD)"}}
    client = mock_client(lambda request: httpx.Response(429, json=body))
    with pytest.raises(QuotaExhausted):
        post_with_retry(client, "/x", json={}, provider="Test", sleep=lambda s: None)


def test_the_quota_message_hides_the_organisation():
    body = {"error": {"message": "Rate limit in organization `org_01abcXYZ` on tokens per day"}}
    client = mock_client(lambda request: httpx.Response(429, json=body))
    with pytest.raises(QuotaExhausted) as exc:
        post_with_retry(client, "/x", json={}, provider="Groq", sleep=lambda s: None)
    assert "org_01abcXYZ" not in str(exc.value)


def test_long_retry_after_fails_at_once():
    client = mock_client(lambda request: httpx.Response(429, headers={"retry-after": "3600"}))
    with pytest.raises(QuotaExhausted):
        post_with_retry(client, "/x", json={}, provider="Test", sleep=lambda s: None)


def test_retries_never_outlast_the_reply_deadline(monkeypatch):
    # Voyage sans retry-after : 5, 10, 20… L'échéance de 12 s coupe avant la deuxième attente.
    clock = FakeClock()
    monkeypatch.setattr("app.ratelimit.time.monotonic", clock)
    client = mock_client(lambda request: httpx.Response(429, json={"detail": "rate limit"}))

    def call():
        return post_with_retry(client, "/x", json={}, provider="Voyage", sleep=clock.sleep)

    with pytest.raises(QuotaExhausted, match="quota du fournisseur atteint"):
        run_within(12, call)
    assert clock.slept == [5.0]


def test_the_limiter_gives_up_instead_of_waiting_past_the_deadline():
    limiter = RateLimiter(rpm=1, provider="Groq")
    limiter.acquire()
    with pytest.raises(QuotaExhausted, match="Groq"):
        run_within(5, limiter.acquire)


def test_client_errors_are_not_retried():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(401, json={"error": "clé invalide"})

    with pytest.raises(httpx.HTTPStatusError):
        post_with_retry(mock_client(handler), "/x", json={}, provider="Test", sleep=lambda s: None)
    assert len(calls) == 1


def test_groq_sends_an_openai_compatible_request():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Réponse."}}]})

    groq = GroqProvider(api_key="test", model="openai/gpt-oss-120b", rpm=30, tpm=8000)
    groq._http = mock_client(handler)
    assert groq.complete("Consigne", "Question") == "Réponse."
    assert seen["model"] == "openai/gpt-oss-120b"
    assert [m["role"] for m in seen["messages"]] == ["system", "user"]
    assert seen["reasoning_effort"] == "low"


def test_voyage_batches_under_the_token_budget_and_keeps_the_order():
    requests = []

    def handler(request):
        body = json.loads(request.content)
        requests.append(body)
        data = [{"index": i, "embedding": [float(len(t))]} for i, t in enumerate(body["input"])]
        return httpx.Response(200, json={"data": list(reversed(data))})

    voyage = VoyageProvider(api_key="test", model="voyage-4-lite", dim=1024, rpm=1000, tpm=500)
    voyage._http = mock_client(handler)
    voyage._limiter = RateLimiter(rpm=1000)
    texts = ["x" * n for n in (600, 600, 900, 30)]
    assert voyage.embed(texts, input_type="document") == [[600.0], [600.0], [900.0], [30.0]]
    assert [len(r["input"]) for r in requests] == [2, 2]
    assert all(r["input_type"] == "document" and r["output_dimension"] == 1024 for r in requests)


def test_missing_keys_are_reported_clearly():
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        GroqProvider(api_key="", model="m", rpm=1, tpm=1)
    with pytest.raises(ValueError, match="VOYAGE_API_KEY"):
        VoyageProvider(api_key="", model="m", dim=8, rpm=1, tpm=1)


def test_default_models_follow_the_provider():
    settings = Settings(_env_file=None, llm_provider="groq", embedding_provider="voyage")
    assert (settings.llm_model, settings.embedding_model) == (
        "openai/gpt-oss-120b",
        "voyage-4-lite",
    )
    settings = Settings(_env_file=None, llm_provider="gemini", embedding_provider="gemini")
    assert settings.llm_model.startswith("gemini")
    assert settings.embedding_model == "gemini-embedding-2"
    assert Settings(_env_file=None, llm_model="autre").llm_model == "autre"


def test_the_dense_vector_is_named_after_its_model():
    voyage = VoyageProvider(api_key="test", model="voyage-4-lite", dim=8, rpm=1, tpm=1)
    assert vector_name(voyage) == "dense-voyage-voyage-4-lite"


def test_server_errors_stop_retrying_at_the_reply_deadline(monkeypatch):
    # Sur 503, pas de quota en cause : l'erreur du fournisseur remonte, sans attendre au-delà.
    clock = FakeClock()
    monkeypatch.setattr("app.ratelimit.time.monotonic", clock)
    client = mock_client(lambda request: httpx.Response(503, text="surcharge"))

    def call():
        return post_with_retry(client, "/x", json={}, provider="Groq", sleep=clock.sleep)

    with pytest.raises(httpx.HTTPStatusError, match="après 2 essais"):
        run_within(12, call)
    assert clock.slept == [5.0]


def test_service_addresses_follow_the_ports(monkeypatch: pytest.MonkeyPatch):
    # `make test` exporte les adresses du Makefile : sans elles, seuls les ports comptent.
    for name in ("DATABASE_URL", "QDRANT_URL", "POSTGRES_PORT", "QDRANT_PORT"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings(_env_file=None, postgres_port=6543, qdrant_port=7333)
    assert settings.database_url == "postgresql://apc:apc@localhost:6543/apc"
    assert settings.qdrant_url == "http://localhost:7333"
    explicit = Settings(_env_file=None, qdrant_url="http://qdrant:6333")
    assert explicit.qdrant_url == "http://qdrant:6333"
