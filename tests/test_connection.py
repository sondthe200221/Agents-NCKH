from unittest.mock import MagicMock

import httpx
import pytest

import launch


def test_combo_reuses_the_loaded_model(monkeypatch):
    connected = []
    monkeypatch.setattr(launch, "llama_available", lambda client: True)
    monkeypatch.setattr(
        launch, "connect_localai", lambda client: connected.append(True)
    )
    monkeypatch.setattr(
        launch.Path, "rglob", lambda *args: pytest.fail("Read model files again")
    )
    launch.combo()
    assert connected == [True]


def test_reconnect_replaces_only_the_matching_localai(monkeypatch):
    calls = []
    monkeypatch.setattr(
        launch,
        "localai_listener",
        lambda: {
            "ProcessId": 123,
            "ExecutablePath": str(launch.R / "local-ai-v5.2.0-windows-amd64.exe"),
            "CommandLine": "run --address 127.0.0.1:18080",
        },
    )
    monkeypatch.setattr(launch, "terminate_localai", lambda pid: calls.append(pid))
    sock = MagicMock()
    sock.__enter__.return_value.connect_ex.return_value = 1
    monkeypatch.setattr(launch.socket, "socket", lambda: sock)
    launch.release_localai_port()
    assert calls == [123]


def test_reconnect_refuses_another_program(monkeypatch):
    monkeypatch.setattr(
        launch,
        "localai_listener",
        lambda: {
            "ProcessId": 123,
            "ExecutablePath": "C:/other.exe",
            "CommandLine": "127.0.0.1:18080",
        },
    )
    monkeypatch.setattr(
        launch, "terminate_localai", lambda pid: pytest.fail("Stopped another program")
    )
    with pytest.raises(RuntimeError, match="18080"):
        launch.release_localai_port()


def test_existing_llama_requires_correct_model():
    def reply(request):
        return httpx.Response(
            200,
            json={"status": "ok"}
            if request.url.path == "/health"
            else {"data": [{"id": "another-model"}]},
        )

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        assert not launch.llama_available(client)


def test_model_listing_alone_does_not_pass_connection_check():
    def reply(request):
        return httpx.Response(500, json={"error": "bridge stopped"})

    with (
        httpx.Client(transport=httpx.MockTransport(reply)) as client,
        pytest.raises(httpx.HTTPStatusError),
    ):
        launch.verify_localai(client)
