from __future__ import annotations

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User, Key

class Repo:
    def __init__(self, s: AsyncSession):
        self.s = s

    async def get_or_create_user(self, telegram_id: int) -> User:
        q = await self.s.execute(select(User).where(User.telegram_id == telegram_id))
        u = q.scalar_one_or_none()
        if u:
            return u
        u = User(telegram_id=telegram_id)
        self.s.add(u)
        await self.s.flush()
        return u

    async def next_key_id(self, user_id: int) -> int:
        q = await self.s.execute(select(func.coalesce(func.max(Key.key_id), 0)).where(Key.user_id == user_id))
        mx = int(q.scalar_one())
        return mx + 1

    async def list_keys(self, telegram_id: int) -> list[Key]:
        q = await self.s.execute(
            select(Key)
            .join(User, Key.user_id == User.id)
            .where(User.telegram_id == telegram_id)
            .order_by(Key.key_id.asc())
        )
        return list(q.scalars().all())

    async def get_key(self, telegram_id: int, key_id: int) -> Key | None:
        q = await self.s.execute(
            select(Key)
            .join(User, Key.user_id == User.id)
            .where(User.telegram_id == telegram_id, Key.key_id == key_id)
        )
        return q.scalar_one_or_none()

    async def create_key(self, telegram_id: int, inbound_id: int, key_id: int, client_uuid: str, sub_id: str, expires_at):
        u = await self.get_or_create_user(telegram_id)
        k = Key(
            user_id=u.id,
            key_id=key_id,
            inbound_id=inbound_id,
            client_uuid=client_uuid,
            sub_id=sub_id,
            expires_at=expires_at,
        )
        self.s.add(k)
        await self.s.flush()
        return k

    async def update_expiry(self, key: Key, expires_at):
        key.expires_at = expires_at
        await self.s.flush()

    async def update_relink(self, key: Key, new_client_uuid: str, new_sub_id: str, new_expires_at):
        key.client_uuid = new_client_uuid
        key.sub_id = new_sub_id
        key.expires_at = new_expires_at
        await self.s.flush()
