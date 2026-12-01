import httpx
import pytest

from backend.app import config, llm


@pytest.mark.parametrize("provider", ["ollama", "compatible"])
def test_adapters(provider, monkeypatch):
    monkeypatch.setattr(config, "PROVIDER", provider)
    monkeypatch.setattr(config, "BASE", "http://localhost")

    def response(request):
        raw = "```python\ndef test_x(): assert True\n```"
        if provider == "ollama":
            assert request.url.path == "/api/chat"
            return httpx.Response(200, json={"message": {"content": raw}, "eval_count": 11})
        assert request.url.path == "/chat/completions"
        return httpx.Response(200, json={"choices": [{"message": {"content": raw}}]})

    generation = llm.generate("contrato", httpx.MockTransport(response))
    assert generation["code"].startswith("def test_x")
    assert generation["tokens_in"] is None
    assert generation["tokens_out"] == (11 if provider == "ollama" else None)


def test_mutation_evidence_excluded():
    prompt = llm.feedback_prompt(
        "source", "suite", {"mutations": "forbidden", "missing_lines": [3]}
    )
    assert "forbidden" not in prompt and "[3]" in prompt
