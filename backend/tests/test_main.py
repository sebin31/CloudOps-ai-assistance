import json

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "CloudOps AI Assistant is running!"
    }


def test_chat_rejects_empty_conversation():
    response = client.post("/chat", json={"messages": []})

    assert response.status_code == 400
    assert response.json()["detail"] == "Please enter a message."


def test_chat_rejects_more_than_30_messages():
    messages = [
        {"role": "user", "content": "Hello"}
        for _ in range(31)
    ]

    response = client.post("/chat", json={"messages": messages})

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Conversation too long. Start a new chat."
    )


def test_chat_requires_latest_message_from_user():
    messages = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi"}
    ]

    response = client.post("/chat", json={"messages": messages})

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Latest message must be from the user."
    )


def test_chat_rejects_blank_message():
    response = client.post(
        "/chat",
        json={"messages": [{"role": "user", "content": "   "}]}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Message cannot be empty."


def test_chat_rejects_oversized_message():
    response = client.post(
        "/chat",
        json={"messages": [{"role": "user", "content": "a" * 10001}]}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Message is too long."


def test_chat_returns_ollama_reply(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def read(self):
            return json.dumps({
                "message": {
                    "content": "Docker packages applications into containers."
                }
            }).encode("utf-8")

    def fake_urlopen(request, timeout):
        assert request.full_url == main.OLLAMA_URL
        assert timeout == 180
        return FakeResponse()

    monkeypatch.setattr(main, "urlopen", fake_urlopen)

    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "What is Docker?"}
            ]
        }
    )

    assert response.status_code == 200
    assert response.json() == {
        "reply": "Docker packages applications into containers."
    }