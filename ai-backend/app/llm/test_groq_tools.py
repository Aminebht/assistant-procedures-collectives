import json

import httpx

from app.llm.groq import GroqProvider


def provider(responses: list[httpx.Response], requests: list[dict]) -> GroqProvider:
    groq = GroqProvider(api_key="gsk_test", model="openai/gpt-oss-20b", rpm=1000, tpm=10**6)

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return responses.pop(0)

    groq._http = httpx.Client(base_url="https://groq.test", transport=httpx.MockTransport(handler))
    return groq


def appel(arguments: str) -> httpx.Response:
    call = {"id": "fc_1", "type": "function",
            "function": {"name": "lister_baux", "arguments": arguments}}  # fmt: skip
    return httpx.Response(
        200, json={"choices": [{"message": {"role": "assistant", "tool_calls": [call]}}]}
    )


def texte(contenu: str) -> httpx.Response:
    return httpx.Response(
        200, json={"choices": [{"message": {"role": "assistant", "content": contenu}}]}
    )


TOOLS = [{"name": "lister_baux", "description": "Baux", "parameters": {"type": "object"}}]


def test_the_chosen_tools_are_returned_with_their_arguments():
    requests: list[dict] = []
    groq = provider([appel('{"dossier":"Camaïeu"}')], requests)
    assert groq.choose_tools("s", "q", TOOLS) == [("lister_baux", {"dossier": "Camaïeu"})]
    assert requests[0]["tool_choice"] == "auto"
    assert requests[0]["tools"][0]["function"]["name"] == "lister_baux"


def test_no_tool_chosen():
    assert provider([texte("aucun")], []).choose_tools("s", "q", TOOLS) == []


def test_unreadable_arguments_are_none():
    assert provider([appel("{pas du json")], []).choose_tools("s", "q", TOOLS) == [
        ("lister_baux", None)
    ]


def test_a_tool_call_refused_by_groq_means_no_tool():
    refus = httpx.Response(400, json={"error": {"code": "tool_use_failed"}})
    assert provider([refus], []).choose_tools("s", "q", TOOLS) == []


def test_the_loop_returns_each_result_to_the_model_until_it_stops():
    requests: list[dict] = []
    reponses = [appel('{"dossier":"Camaïeu"}'), appel('{"dossier":"Go Sport"}'), texte("fini")]
    groq = provider(reponses, requests)
    vus = []

    def executer(nom, arguments):
        vus.append((nom, arguments))
        return f"résultat {len(vus)}"

    assert groq.boucle_outils("s", "q", TOOLS, executer, tours=4) == 3
    assert vus == [
        ("lister_baux", {"dossier": "Camaïeu"}),
        ("lister_baux", {"dossier": "Go Sport"}),
    ]
    dernier = requests[-1]["messages"]
    assert [m["role"] for m in dernier] == [
        "system",
        "user",
        "assistant",
        "tool",
        "assistant",
        "tool",
    ]
    assert dernier[3] == {"role": "tool", "tool_call_id": "fc_1", "content": "résultat 1"}


def test_the_loop_stops_after_the_last_turn_and_on_a_refused_call():
    requests: list[dict] = []
    groq = provider([appel("{}"), appel("{}")], requests)
    assert groq.boucle_outils("s", "q", TOOLS, lambda n, a: "ok", tours=2) == 2
    assert len(requests) == 2
    refus = httpx.Response(400, json={"error": {"message": "tool_use_failed"}})
    assert provider([refus], []).boucle_outils("s", "q", TOOLS, lambda n, a: "ok", tours=3) == 1


def test_the_first_turn_can_require_a_tool():
    requests: list[dict] = []
    groq = provider([appel("{}"), texte("fini")], requests)
    groq.boucle_outils("s", "q", TOOLS, lambda n, a: "ok", tours=3, imposer=True)
    assert [r["tool_choice"] for r in requests] == ["required", "auto"]
