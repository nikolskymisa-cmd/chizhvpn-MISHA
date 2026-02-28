from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import SessionLocal
from app.db.models import User, Key

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)

async def get_or_create_user(tg_id: int) -> None:
    async with SessionLocal() as s:
        async with s.begin():
            q = await s.execute(select(User).where(User.telegram_id == tg_id))
            u = q.scalar_one_or_none()
            if u:
                return
            s.add(User(telegram_id=tg_id))

async def get_user_status(tg_id: int) -> str:
    # в PG модели status пока нет — можно добавить миграцией, но для старта считаем "active"
    # если хочешь ban/unban — добавим колонку status в users (скажу как)
    return "active"

async def set_user_status(tg_id: int, status: str) -> None:
    # заглушка до миграции status
    return

async def list_keys(tg_id: int):
    async with SessionLocal() as s:
        q = await s.execute(
            select(Key.key_id, Key.expires_at, Key.sub_id, Key.client_uuid)
            .join(User, Key.user_id == User.id)
            .where(User.telegram_id == tg_id)
            .order_by(Key.key_id.asc())
        )
        rows = []
        for key_id, exp, sub_id, client_uuid in q.all():
            # под твой старый формат (kid, title, exp_iso, sub_token, uuid)
            title = f"Ключ {key_id}"
            exp_iso = exp.isoformat()
            rows.append((key_id, title, exp_iso, sub_id, client_uuid))
        return rows

async def get_key(tg_id: int, key_id: int):
    async with SessionLocal() as s:
        q = await s.execute(
            select(Key.key_id, Key.expires_at, Key.sub_id, Key.client_uuid, Key.inbound_id)
            .join(User, Key.user_id == User.id)
            .where(User.telegram_id == tg_id, Key.key_id == key_id)
        )
        row = q.first()
        if not row:
            return None
        kid, exp, sub_id, client_uuid, inbound_id = row
        title = f"Ключ {kid}"
        return (kid, title, exp.isoformat(), sub_id, client_uuid, inbound_id)

async def create_key_stub(tg_id: int, inbound_id: int, expires_at_iso: str) -> int:
    exp = datetime.fromisoformat(expires_at_iso)
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    async with SessionLocal() as s:
        async with s.begin():
            # user
            q = await s.execute(select(User).where(User.telegram_id == tg_id))
            u = q.scalar_one_or_none()
            if not u:
                u = User(telegram_id=tg_id)
                s.add(u)
                await s.flush()

            # key_id = max + 1
            q2 = await s.execute(select(func.coalesce(func.max(Key.key_id), 0)).where(Key.user_id == u.id))
            nxt = int(q2.scalar_one()) + 1

            k = Key(
                user_id=u.id,
                key_id=nxt,
                inbound_id=inbound_id,
                client_uuid="",
                sub_id="",
                expires_at=exp,
            )
            s.add(k)
            await s.flush()
            return nxt

async def update_key(tg_id: int, key_id: int, *, expires_at=None, sub_token=None, client_uuid=None, inbound_id=None):
    values = {}
    if expires_at is not None:
        dt = datetime.fromisoformat(expires_at)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        values["expires_at"] = dt
    if sub_token is not None:
        values["sub_id"] = sub_token
    if client_uuid is not None:
        values["client_uuid"] = client_uuid
    if inbound_id is not None:
        values["inbound_id"] = int(inbound_id)

    if not values:
        return

    async with SessionLocal() as s:
        async with s.begin():
            # найти user_id
            q = await s.execute(select(User.id).where(User.telegram_id == tg_id))
            row = q.first()
            if not row:
                return
            user_id = row[0]

            await s.execute(
                update(Key)
                .where(Key.user_id == user_id, Key.key_id == key_id)
                .values(**values)
            )
