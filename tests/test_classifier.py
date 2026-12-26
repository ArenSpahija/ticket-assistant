import httpx
import pytest

from app import classifier
from app.models import Category, Priority


@pytest.mark.parametrize(
    "title, description, expected",
    [
        ("WLAN weg", "Der Router blinkt rot und das WLAN ist verschwunden.", Category.WIFI_ROUTER),
        ("Kein Internet", "Seit heute früh keine Verbindung, DNS funktioniert nicht.", Category.NETWORK),
        ("Login geht nicht", "Mein Passwort wird nicht akzeptiert, Konto gesperrt?", Category.ACCOUNT),
        ("Drucker", "Der Drucker im 2. Stock druckt nichts.", Category.HARDWARE),
        ("Outlook stürzt ab", "Outlook zeigt eine Fehlermeldung beim Start.", Category.SOFTWARE),
        ("Hallo", "Ich habe eine allgemeine Anmerkung zum Büro.", Category.OTHER),
    ],
)
def test_rules_category(title, description, expected):
    assert classifier.classify_with_rules(title, description).category == expected


def test_rules_priority_high():
    result = classifier.classify_with_rules("Dringend", "Internet komplett ausgefallen für alle.")
    assert result.priority == Priority.HIGH


def test_rules_priority_low():
    result = classifier.classify_with_rules("Frage", "Kurze Frage zu Excel-Vorlagen.")
    assert result.priority == Priority.LOW


def test_priority_words_must_be_whole_words():
    # "alle" must not match "allgemeine"
    result = classifier.classify_with_rules("Hallo", "Ich habe eine allgemeine Anmerkung zum Büro.")
    assert result.priority == Priority.MEDIUM


def test_llm_result_is_used(monkeypatch):
    def fake_post(*args, **kwargs):
        request = httpx.Request("POST", "http://test")
        body = {"response": '{"category": "hardware", "priority": "high", "suggestion": "Akku prüfen."}'}
        return httpx.Response(200, json=body, request=request)

    monkeypatch.setattr(classifier, "USE_LLM", True)
    monkeypatch.setattr(classifier.httpx, "post", fake_post)

    result = classifier.classify("Laptop", "Laptop startet nicht mehr.")
    assert result.source == "llm"
    assert result.category == Category.HARDWARE


def test_falls_back_to_rules_on_invalid_llm_output(monkeypatch):
    def fake_post(*args, **kwargs):
        request = httpx.Request("POST", "http://test")
        return httpx.Response(200, json={"response": "not json"}, request=request)

    monkeypatch.setattr(classifier, "USE_LLM", True)
    monkeypatch.setattr(classifier.httpx, "post", fake_post)

    result = classifier.classify("Drucker", "Der Drucker druckt nicht.")
    assert result.source == "rules"
    assert result.category == Category.HARDWARE


def test_falls_back_to_rules_when_ollama_is_down(monkeypatch):
    def fake_post(*args, **kwargs):
        raise httpx.ConnectError("no server")

    monkeypatch.setattr(classifier, "USE_LLM", True)
    monkeypatch.setattr(classifier.httpx, "post", fake_post)

    assert classifier.classify("WLAN", "Router aus.").source == "rules"
