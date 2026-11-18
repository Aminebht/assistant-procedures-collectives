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
