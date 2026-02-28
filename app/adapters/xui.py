from __future__ import annotations

import json
import uuid
import secrets
import string
import datetime
import httpx

from app.utils.config import settings
from app.utils.time import to_epoch_ms

def gen_subid(length: int = 16) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))

class XUIClient:
    def __init__(self):
        self.base = settings.XUI_BASE.rstrip("/")
        self.user = settings.XUI_USERNAME
        self.password = settings.XUI_PASSWORD

    async def login(self, client: httpx.AsyncClient) -> None:
        r = await client.post(
            f"{self.base}/mypanel/login",
            data={"username": self.user, "password": self.password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        r.raise_for_status()

    async def inbounds_list(self, client: httpx.AsyncClient) -> dict:
        r = await client.get(f"{self.base}/mypanel/panel/api/inbounds/list", timeout=15)
        r.raise_for_status()
        return r.json()

    def find_client(self, inbounds_json: dict, inbound_id: int, email: str) -> tuple[str | None, str | None]:
        obj = inbounds_json.get("obj") or []
        for inbound in obj:
            if int(inbound.get("id", -1)) != int(inbound_id):
                continue
            settings_raw = inbound.get("settings")
            try:
                st = json.loads(settings_raw) if isinstance(settings_raw, str) else (settings_raw or {})
            except Exception:
                st = {}
            clients = st.get("clients") or []
            for c in clients:
                if c.get("email") == email:
                    return (c.get("id"), c.get("subId") or c.get("sub_id"))
        return (None, None)

    def list_client_ids(self, inbounds_json: dict, inbound_id: int) -> set[str]:
        """
        Возвращает множество client.id (uuid) для конкретного inbound в 3x-ui.
        """
        import json as _json
        ids: set[str] = set()
        obj = inbounds_json.get("obj") or []
        for inbound in obj:
            if int(inbound.get("id", -1)) != int(inbound_id):
                continue
            settings_raw = inbound.get("settings")
            try:
                st = _json.loads(settings_raw) if isinstance(settings_raw, str) else (settings_raw or {})
            except Exception:
                st = {}
            clients = st.get("clients") or []
            for c in clients:
                cid = c.get("id")
                if cid:
                    ids.add(str(cid))
        return ids

    def client_exists(self, inbounds_json: dict, inbound_id: int, client_id: str) -> bool:
        """
        Быстрая проверка — есть ли client_id в inbound.
        """
        return str(client_id) in self.list_client_ids(inbounds_json, inbound_id)

    async def del_client(self, client: httpx.AsyncClient, inbound_id: int, client_id: str) -> None:
        r = await client.post(
            f"{self.base}/mypanel/panel/api/inbounds/{inbound_id}/delClient/{client_id}",
            timeout=20
        )
        r.raise_for_status()
        try:
            data = r.json()
            if isinstance(data, dict) and data.get("success") is False:
                raise RuntimeError(f"3x-ui delClient failed: {data}")
        except Exception:
            pass

    async def add_client(self, client: httpx.AsyncClient, inbound_id: int, email: str, expiry_dt: datetime.datetime) -> tuple[str, str]:
        client_uuid = str(uuid.uuid4())
        wanted_subid = gen_subid(16)
        expiry_ms = to_epoch_ms(expiry_dt)

        new_client = {
            "id": client_uuid,
            "email": email,
            "enable": True,
            "expiryTime": expiry_ms,
            "totalGB": 0,
            "limitIp": 0,
            "subId": wanted_subid
        }

        payload = {"id": inbound_id, "settings": json.dumps({"clients": [new_client]})}

        r = await client.post(f"{self.base}/mypanel/panel/api/inbounds/addClient", json=payload, timeout=20)
        r.raise_for_status()
        try:
            data = r.json()
            if isinstance(data, dict) and data.get("success") is False:
                raise RuntimeError(f"3x-ui addClient failed: {data}")
        except Exception:
            pass

        # если панель перезаписала subId — читаем реальный
        real_subid = wanted_subid
        try:
            inb = await self.inbounds_list(client)
            _cid, sid = self.find_client(inb, inbound_id, email)
            if sid:
                real_subid = sid
        except Exception:
            pass

        return client_uuid, real_subid

    async def update_client(self, client: httpx.AsyncClient, inbound_id: int, client_id: str, email: str, sub_id: str | None, expiry_dt: datetime.datetime) -> None:
        expiry_ms = to_epoch_ms(expiry_dt)
        client_obj = {
            "id": client_id,
            "email": email,
            "enable": True,
            "expiryTime": expiry_ms,
            "totalGB": 0,
            "limitIp": 0,
        }
        if sub_id:
            client_obj["subId"] = sub_id

        payload = {"id": inbound_id, "settings": json.dumps({"clients": [client_obj]})}

        r = await client.post(
            f"{self.base}/mypanel/panel/api/inbounds/updateClient/{client_id}",
            json=payload,
            timeout=20
        )
        r.raise_for_status()
        try:
            data = r.json()
            if isinstance(data, dict) and data.get("success") is False:
                raise RuntimeError(f"3x-ui updateClient failed: {data}")
        except Exception:
            pass
