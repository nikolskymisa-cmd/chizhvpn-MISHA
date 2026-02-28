from __future__ import annotations

import httpx
from sqlalchemy import text

from app.db.engine import SessionLocal
from app.adapters.xui import XUIClient

async def check_db() -> str:
    async with SessionLocal() as s:
        r = await s.execute(text("select 1"))
        _ = r.scalar_one()
    return "db=ok"

async def check_xui() -> str:
    xui = XUIClient()
    async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as c:
        await xui.login(c)
        # лёгкая проверка: inbounds/list
        _ = await xui.inbounds_list(c)
    return "xui=ok"
