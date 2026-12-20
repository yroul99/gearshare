"""Le frontend seul : l'API est remplacée par une fausse. Les règles métier sont testées dans le backend."""

import json
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api_client import api_client
from app.main import app

ALICE = {"id": 1, "display_name": "Alice"}
BOB = {"id": 2, "display_name": "Bob"}
VELO = {
    "id": 7, "titre": "Vélo de ville", "description": "Antivol fourni", "tarif_jour": "8.50",
    "disponible": True, "owner": ALICE, "note_moyenne": 4.5, "nombre_avis": 2,
}


class FausseApi:
    """Répond ce que le test a prévu, et retient les requêtes reçues."""

    def __init__(self) -> None:
        self.reponses: dict[tuple[str, str], httpx.Response] = {}
        self.recues: list[httpx.Request] = []

    def prevoir(
        self, methode: str, chemin: str, corps: Any, code: int = 200, entetes: dict[str, str] | None = None
    ) -> None:
        self.reponses[methode, chemin] = httpx.Response(
            code, content=json.dumps(corps), headers={"Content-Type": "application/json", **(entetes or {})}
        )

    def __call__(self, requete: httpx.Request) -> httpx.Response:
        self.recues.append(requete)
        absente = httpx.Response(404, json={"detail": "non prévu par le test"})
        return self.reponses.get((requete.method, requete.url.path), absente)


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> FausseApi:
    fausse = FausseApi()
    http = httpx.Client(base_url="http://api", transport=httpx.MockTransport(fausse))
    monkeypatch.setattr(api_client, "_http", http)
    fausse.prevoir("GET", "/items", [VELO], entetes={"X-Total-Count": "1"})
    fausse.prevoir("GET", "/items/7", VELO)
    fausse.prevoir("GET", "/items/7/creneaux", [])
    fausse.prevoir("GET", "/items/7/avis", [])
    fausse.prevoir("GET", "/reservations", [])
    return fausse


@pytest.fixture
def visiteur(api: FausseApi) -> Iterator[TestClient]:
    with TestClient(app, follow_redirects=False) as client:
        yield client


@pytest.fixture
def bob(api: FausseApi, visiteur: TestClient) -> TestClient:
    api.prevoir("GET", "/auth/me", BOB)
    visiteur.cookies.set("access_token", "jeton-de-bob")
    return visiteur


@pytest.fixture
def alice(api: FausseApi, visiteur: TestClient) -> TestClient:
    api.prevoir("GET", "/auth/me", ALICE)
    visiteur.cookies.set("access_token", "jeton-d-alice")
    return visiteur
