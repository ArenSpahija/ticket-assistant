"""Classifies support tickets.

First tries a local language model via Ollama. If Ollama is not reachable or
returns invalid output, a simple keyword-based classifier is used instead, so
the app always works (also in tests and CI, where no model is running).
"""

import json
import os
import re

import httpx
from pydantic import ValidationError

from app.models import Category, Classification, Priority

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
USE_LLM = os.getenv("USE_LLM", "true").lower() == "true"

PROMPT = """You are a 1st-level IT support assistant.
Classify the support ticket below. Answer ONLY with JSON in this format:
{{"category": one of {categories},
  "priority": one of {priorities},
  "suggestion": "one or two sentences: the first troubleshooting step, in the language of the ticket"}}

Ticket title: {title}
Ticket description: {description}
"""

# Keywords in German and English for the rule-based fallback.
KEYWORDS: dict[Category, list[str]] = {
    Category.WIFI_ROUTER: ["wlan", "wifi", "wi-fi", "router", "modem", "access point"],
    Category.NETWORK: ["internet", "netzwerk", "network", "vpn", "dns", "ip-adresse", "ip address", "verbindung", "connection", "langsam", "slow"],
    Category.ACCOUNT: ["passwort", "password", "login", "anmeld", "account", "konto", "gesperrt", "locked", "zugang", "access"],
    Category.HARDWARE: ["drucker", "printer", "bildschirm", "monitor", "laptop", "maus", "mouse", "tastatur", "keyboard", "akku", "battery"],
    Category.SOFTWARE: ["outlook", "excel", "word", "teams", "update", "installation", "install", "absturz", "crash", "fehlermeldung", "error"],
}

HIGH_WORDS = ["dringend", "urgent", "sofort", "asap", "alle", "everyone", "komplett", "completely", "ausfall", "outage", "down", "geht nicht", "not working"]
LOW_WORDS = ["frage", "question", "wunsch", "request", "irgendwann", "when possible", "info"]

SUGGESTIONS: dict[Category, str] = {
    Category.WIFI_ROUTER: "Router für 30 Sekunden vom Strom trennen, neu starten und prüfen, ob die Status-LEDs normal leuchten.",
    Category.NETWORK: "Verbindung prüfen (Kabel, WLAN), dann 'ping 8.8.8.8' und 'nslookup google.com' ausführen, um Netzwerk- und DNS-Probleme zu unterscheiden.",
    Category.ACCOUNT: "Benutzernamen prüfen, Passwort über das Self-Service-Portal zurücksetzen und prüfen, ob das Konto gesperrt ist.",
    Category.HARDWARE: "Kabel und Stromversorgung prüfen, Gerät neu starten und testen, ob das Problem an einem anderen Anschluss oder Gerät auftritt.",
    Category.SOFTWARE: "Programm neu starten, ausstehende Updates installieren und die genaue Fehlermeldung (Screenshot) im Ticket ergänzen.",
    Category.OTHER: "Weitere Details erfragen: Was genau passiert, seit wann, und welche Geräte oder Personen sind betroffen?",
}


def _starts_word(word: str, text: str) -> bool:
    """True if a word in the text starts with `word` (e.g. "anmeld" matches "Anmeldung")."""
    return re.search(rf"\b{re.escape(word)}", text) is not None


def _whole_word(word: str, text: str) -> bool:
    """True if `word` appears as a whole word ("alle" does not match "allgemein")."""
    return re.search(rf"\b{re.escape(word)}\b", text) is not None


def classify_with_rules(title: str, description: str) -> Classification:
    text = f"{title} {description}".lower()

    scores = {cat: sum(_starts_word(word, text) for word in words) for cat, words in KEYWORDS.items()}
    best = max(scores, key=scores.get)
    category = best if scores[best] > 0 else Category.OTHER

    if any(_whole_word(word, text) for word in HIGH_WORDS):
        priority = Priority.HIGH
    elif any(_whole_word(word, text) for word in LOW_WORDS):
        priority = Priority.LOW
    else:
        priority = Priority.MEDIUM

    return Classification(
        category=category,
        priority=priority,
        suggestion=SUGGESTIONS[category],
        source="rules",
    )


def classify_with_llm(title: str, description: str) -> Classification:
    prompt = PROMPT.format(
        categories=[c.value for c in Category],
        priorities=[p.value for p in Priority],
        title=title,
        description=description,
    )
    response = httpx.post(
        f"{OLLAMA_URL}/api/generate",
        json={"model": OLLAMA_MODEL, "prompt": prompt, "format": "json", "stream": False},
        timeout=60,
    )
    response.raise_for_status()
    data = json.loads(response.json()["response"])
    return Classification(**data, source="llm")


def classify(title: str, description: str) -> Classification:
    """Use the language model if possible, otherwise fall back to rules."""
    if USE_LLM:
        try:
            return classify_with_llm(title, description)
        except (httpx.HTTPError, json.JSONDecodeError, KeyError, TypeError, ValidationError):
            pass
    return classify_with_rules(title, description)
