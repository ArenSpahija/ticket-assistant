def create(client, title, description):
    return client.post("/tickets", json={"title": title, "description": description})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_ticket_is_classified_and_stored(client):
    response = create(client, "WLAN weg", "Der Router blinkt rot, dringend!")
    assert response.status_code == 201
    ticket = response.json()
    assert ticket["id"] == 1
    assert ticket["category"] == "wifi_router"
    assert ticket["priority"] == "high"
    assert ticket["suggestion"]

    assert client.get("/tickets/1").json()["title"] == "WLAN weg"


def test_invalid_ticket_is_rejected(client):
    assert create(client, "x", "").status_code == 422


def test_unknown_ticket_returns_404(client):
    assert client.get("/tickets/999").status_code == 404


def test_filter_by_category(client):
    create(client, "Drucker", "Der Drucker druckt nicht.")
    create(client, "Passwort", "Passwort vergessen.")

    tickets = client.get("/tickets", params={"category": "hardware"}).json()
    assert [t["title"] for t in tickets] == ["Drucker"]


def test_stats(client):
    create(client, "Drucker", "Der Drucker druckt nicht.")
    create(client, "Monitor", "Bildschirm bleibt schwarz.")
    create(client, "Passwort", "Passwort vergessen.")

    stats = client.get("/stats").json()
    assert stats["total"] == 3
    assert stats["by_category"] == {"hardware": 2, "account": 1}
