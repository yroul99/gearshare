import os
from datetime import date
from typing import Any

import httpx

TAILLE_PAGE = 100   # le maximum accepté par l'API


class ApiError(Exception):
    """Erreur renvoyée par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        """Transforme le detail de l'erreur en liste de messages affichables."""
        if isinstance(self.detail, list):
            return [f"{erreur['loc'][-1]} : {erreur['msg']}" for erreur in self.detail]
        return [str(self.detail)]


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend.

    L'instance est partagée par toutes les requêtes de tous les utilisateurs : le jeton n'y est
    jamais rangé, il est passé en paramètre à chaque appel qui en a besoin.
    """

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _request(
        self, method: str, url: str, *, token: str | None = None, **kwargs: Any
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response

    def _send(self, method: str, url: str, *, token: str | None = None, **kwargs: Any) -> Any:
        response = self._request(method, url, token=token, **kwargs)
        return response.json() if response.content else None

    def _send_tout(
        self, url: str, *, token: str | None = None, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Parcourt toutes les pages d'une liste : n'en lire qu'une cacherait des lignes sans le dire."""
        resultats: list[dict[str, Any]] = []
        while True:
            page = self._send("GET", url, token=token, params={
                **(params or {}), "skip": len(resultats), "limit": TAILLE_PAGE,
            })
            resultats += page
            if len(page) < TAILLE_PAGE:
                return resultats

    def login(self, email: str, password: str) -> dict[str, Any]:
        # formulaire OAuth2 : data= (encodé comme un formulaire), pas json=
        return self._send("POST", "/auth/login", data={"username": email, "password": password})

    def register(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/register",
            json={"email": email, "password": password, "display_name": display_name},
        )

    def get_me(self, token: str | None) -> dict[str, Any]:
        return self._send("GET", "/auth/me", token=token)

    def chercher_items(
        self, filtres: dict[str, str], *, skip: int, limit: int
    ) -> tuple[list[dict[str, Any]], int]:
        """Une page de résultats, et leur nombre total."""
        response = self._request("GET", "/items", params={**filtres, "skip": skip, "limit": limit})
        return response.json(), int(response.headers["X-Total-Count"])

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def create_item(self, token: str | None, data: dict[str, Any]) -> dict[str, Any]:
        return self._send("POST", "/items", token=token, json=data)

    def list_reservations(
        self, token: str | None, *, item_id: int | None = None, role: str | None = None
    ) -> list[dict[str, Any]]:
        params = {"item_id": item_id, "role": role}
        return self._send_tout(
            "/reservations", token=token, params={c: v for c, v in params.items() if v is not None}
        )

    def list_creneaux(self, item_id: int) -> list[dict[str, Any]]:
        return self._send("GET", f"/items/{item_id}/creneaux")

    def list_avis(self, item_id: int) -> list[dict[str, Any]]:
        return self._send_tout(f"/items/{item_id}/avis")

    def list_items_de(self, owner_id: int) -> list[dict[str, Any]]:
        return self._send_tout("/items", params={"owner_id": owner_id})

    def replace_item(self, token: str | None, item_id: int, data: dict[str, Any]) -> dict[str, Any]:
        return self._send("PUT", f"/items/{item_id}", token=token, json=data)

    def rendre_indisponible(self, token: str | None, item_id: int) -> dict[str, Any]:
        return self._send("PATCH", f"/items/{item_id}", token=token, json={"disponible": False})

    def delete_item(self, token: str | None, item_id: int) -> None:
        self._send("DELETE", f"/items/{item_id}", token=token)

    def create_reservation(
        self, token: str | None, item_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/reservations",
            token=token,
            json={"item_id": item_id, "date_debut": date_debut.isoformat(), "date_fin": date_fin.isoformat()},
        )

    def update_reservation(self, token: str | None, reservation_id: int, statut: str) -> dict[str, Any]:
        return self._send(
            "PATCH", f"/reservations/{reservation_id}", token=token, json={"statut": statut}
        )

    def create_avis(
        self, token: str | None, reservation_id: int, note: int, commentaire: str | None
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire},
        )


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
