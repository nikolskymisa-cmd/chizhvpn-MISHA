from __future__ import annotations

import datetime
import httpx

from app.adapters.xui import XUIClient
from app.adapters.subwrap import build_happ_url, build_sub_url
from app.db.repo import Repo
from app.utils.config import settings
from app.utils.time import now_utc


# Сколько дней добавляем к сроку (просто и предсказуемо)
PLAN_DAYS: dict[int, int] = {
    1: 30,
    3: 90,
    12: 365,
}

# Цена в рублях
PRICE_BY_MONTHS: dict[int, int] = {
    1: 50,
    3: 150,
    12: 600,
}


def human_plan(months: int) -> str:
    """Название тарифа с ценой (для текста и любых кнопок/выводов)."""
    return {
        1: "1 месяц — 50 ₽",
        3: "3 месяца — 150 ₽",
        12: "1 год — 600 ₽",
    }.get(months, f"{months} мес.")


def human_dt(dt: datetime.datetime) -> str:
    return dt.strftime("%d.%m.%Y %H:%M")


class KeyService:
    def __init__(self, session):
        self.repo = Repo(session)
        self.xui = XUIClient()

    def _validate_plan(self, months: int) -> tuple[int, int]:
        if months not in PLAN_DAYS:
            raise RuntimeError("Неизвестный тариф.")
        price = PRICE_BY_MONTHS.get(months)
        if price is None:
            raise RuntimeError("Неизвестный тариф.")
        return PLAN_DAYS[months], price

    async def create_new_key(self, tg_id: int, months: int):
        if settings.XUI_INBOUND_ID <= 0:
            raise RuntimeError("XUI_INBOUND_ID не задан в .env")

        days, price_rub = self._validate_plan(months)
        exp = now_utc() + datetime.timedelta(days=days)

        # user/key_id/email
        u = await self.repo.get_or_create_user(tg_id)
        key_id = await self.repo.next_key_id(u.id)
        email = f"tg_{tg_id}_{key_id}"

        # создаём клиента в 3x-ui и получаем (client_uuid, sub_id)
        async with httpx.AsyncClient(follow_redirects=True) as client:
            await self.xui.login(client)
            client_uuid, sub_token = await self.xui.add_client(
                client,
                settings.XUI_INBOUND_ID,
                email,
                exp,
            )

            # закрепим expiry/subId (на всякий случай)
            await self.xui.update_client(
                client,
                settings.XUI_INBOUND_ID,
                client_uuid,
                email,
                sub_token,
                exp,
            )

        # сохраняем в БД
        await self.repo.create_key(
            telegram_id=tg_id,
            key_id=key_id,
            inbound_id=settings.XUI_INBOUND_ID,
            client_uuid=client_uuid,
            sub_id=sub_token,
            expires_at=exp,
        )

        return {
            "key_id": key_id,
            "title": f"Ключ {key_id}",
            "months": months,
            "price_rub": price_rub,
            "expires": exp,
            "happ": build_happ_url(sub_token),
            "sub": build_sub_url(sub_token),
        }

    async def extend_key(self, tg_id: int, key_id: int, months: int):
        if settings.XUI_INBOUND_ID <= 0:
            raise RuntimeError("XUI_INBOUND_ID не задан в .env")

        days, price_rub = self._validate_plan(months)

        key = await self.repo.get_key(tg_id, key_id)
        if not key:
            raise RuntimeError("Ключ не найден.")

        # продлеваем от max(now, old_expires)
        base = key.expires_at if (key.expires_at and key.expires_at > now_utc()) else now_utc()
        exp = base + datetime.timedelta(days=days)

        email = f"tg_{tg_id}_{key_id}"

        async with httpx.AsyncClient(follow_redirects=True) as client:
            await self.xui.login(client)

            # если вдруг потеряли client_uuid/sub_id в БД — попробуем найти по email
            inb = await self.xui.inbounds_list(client)
            found_cid, found_sid = self.xui.find_client(inb, key.inbound_id, email)

            if found_cid:
                key.client_uuid = found_cid
            if found_sid:
                key.sub_id = found_sid

            # обновляем срок
            await self.xui.update_client(
                client,
                key.inbound_id,
                key.client_uuid,
                email,
                key.sub_id,
                exp,
            )

            await self.repo.update_expiry(key, exp)

        return {
            "key_id": key_id,
            "title": f"Ключ {key_id}",
            "months": months,
            "price_rub": price_rub,
            "expires": exp,
            "happ": build_happ_url(key.sub_id),
            "sub": build_sub_url(key.sub_id),
        }

    async def relink(self, tg_id: int, key_id: int):
        key = await self.repo.get_key(tg_id, key_id)
        if not key:
            raise RuntimeError("Ключ не найден.")

        # срок оставляем текущий (или +30 дней если пусто)
        exp = key.expires_at or (now_utc() + datetime.timedelta(days=30))
        email = f"tg_{tg_id}_{key_id}"

        async with httpx.AsyncClient(follow_redirects=True) as client:
            await self.xui.login(client)

            inb = await self.xui.inbounds_list(client)
            old_cid, _old_sid = self.xui.find_client(inb, key.inbound_id, email)
            if old_cid:
                await self.xui.del_client(client, key.inbound_id, old_cid)

            new_uuid, new_sid = await self.xui.add_client(client, key.inbound_id, email, exp)
            await self.xui.update_client(client, key.inbound_id, new_uuid, email, new_sid, exp)

        await self.repo.update_relink(key, new_uuid, new_sid, exp)

        return {
            "key_id": key_id,
            "title": f"Ключ {key_id}",
            "expires": exp,
            "happ": build_happ_url(new_sid),
            "sub": build_sub_url(new_sid),
        }
