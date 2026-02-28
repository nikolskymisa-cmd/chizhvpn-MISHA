from __future__ import annotations

import os
import re
import time
import datetime as dt
from typing import List, Tuple

import aiohttp
import asyncpg
import httpx
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery

from app.adapters.xui import XUIClient
from app.db.engine import SessionLocal
from app.services.keys import KeyService, human_plan, human_dt
from app.tg.keyboards import (
    kb_main,
    kb_back_main,
    kb_tariffs,
    kb_key_detail,
    kb_pick_key_for_buy,
)
from app.tg.texts import welcome_text, help_text, pick_text

# мои ключи (новая безопасная ветка)
from app.tg.keyboards import kb_my_keys_list, kb_my_key_info

router = Router()


# ---------------- helpers ----------------

def _exp_short(d: dt.datetime) -> str:
    return d.strftime("%d.%m.%Y")


def _parse_admins(raw: str) -> set[int]:
    items = re.split(r"[,\s;]+", (raw or "").strip())
    return {int(x) for x in items if x.isdigit()}


def _normalize_pg_dsn(dsn: str) -> str:
    # asyncpg принимает postgresql:// или postgres://
    if dsn.startswith("postgresql+asyncpg://"):
        return "postgresql://" + dsn[len("postgresql+asyncpg://"):]
    if dsn.startswith("postgres+asyncpg://"):
        return "postgres://" + dsn[len("postgres+asyncpg://"):]
    return dsn


async def _check_http(url: str) -> tuple[bool, int, str]:
    t0 = time.perf_counter()
    try:
        timeout = aiohttp.ClientTimeout(total=6)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.get(url, allow_redirects=True) as r:
                await r.read()
                ms = int((time.perf_counter() - t0) * 1000)
                ok = 200 <= r.status < 500  # 5xx считаем падением
                return ok, ms, f"status={r.status}"
    except Exception as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return False, ms, str(e)[:120]


async def _check_db(dsn: str) -> tuple[bool, int, str]:
    t0 = time.perf_counter()
    try:
        conn = await asyncpg.connect(
            dsn=_normalize_pg_dsn(dsn),
            timeout=5,
            ssl=False,  # локальный postgres, SSL не нужен; и не тащит /root/.postgresql
        )
        try:
            await conn.execute("SELECT 1;")
        finally:
            await conn.close()
        ms = int((time.perf_counter() - t0) * 1000)
        return True, ms, "ok"
    except Exception as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return False, ms, str(e)[:120]


# ---------------- commands ----------------

@router.message(CommandStart())
@router.message(Command("start"))
async def start_cmd(m: Message):
    await m.answer(welcome_text(m.from_user.first_name), reply_markup=kb_main())


@router.message(Command("menu"))
@router.message(F.text == "/menu")
async def menu_cmd(m: Message):
    await m.answer("Главное меню:", reply_markup=kb_main())


@router.message(Command("health"))
async def health_cmd(m: Message):
    admins = _parse_admins(os.getenv("ADMINS", ""))
    uid = m.from_user.id if m.from_user else 0
    if uid not in admins:
        await m.answer("Команда недоступна.")
        # не палим команду: просто молчим
        return

    db_ok, db_ms, db_detail = await _check_db(os.getenv("DATABASE_URL", ""))
    subwrap_url = os.getenv("SUBWRAP_HEALTH_URL", "http://127.0.0.1:8090/")
    xui_url = (os.getenv("XUI_BASE", "").rstrip("/") + "/") if os.getenv("XUI_BASE") else ""

    sub_ok, sub_ms, sub_detail = await _check_http(subwrap_url) if subwrap_url else (False, 0, "no url")
    xui_ok, xui_ms, xui_detail = await _check_http(xui_url) if xui_url else (False, 0, "no url")

    head = "✅ Health OK" if (db_ok and sub_ok and xui_ok) else "🚨 Health PROBLEM"
    text = (
        f"{head}\n"
        f"{'✅' if db_ok else '🔴'} db: {db_ms}ms ({db_detail})\n"
        f"{'✅' if sub_ok else '🔴'} subwrap: {sub_ms}ms ({sub_detail})\n"
        f"{'✅' if xui_ok else '🔴'} xui: {xui_ms}ms ({xui_detail})"
    )
    await m.answer(text)


# ---------------- navigation / main menu ----------------

@router.callback_query(F.data == "nav:main")
async def cb_nav_main(c: CallbackQuery):
    await c.message.edit_text("Главное меню:", reply_markup=kb_main())
    await c.answer()


@router.callback_query(F.data == "main:help")
async def cb_help(c: CallbackQuery):
    await c.message.edit_text(help_text(), reply_markup=kb_back_main())
    await c.answer()


# ---------------- BUY FLOW ----------------

@router.callback_query(F.data == "main:buy")
async def cb_buy_pick(c: CallbackQuery):
    await c.answer("Открываю…", show_alert=False)

    tg_id = c.from_user.id
    async with SessionLocal() as s:
        svc = KeyService(s)
        keys = await svc.repo.list_keys(tg_id)

    rows = [(k.key_id, _exp_short(k.expires_at)) for k in keys]
    await c.message.edit_text(
        pick_text(c.from_user.first_name),
        reply_markup=kb_pick_key_for_buy(rows),
    )
    await c.answer()


@router.callback_query(F.data == "pick:new")
async def cb_pick_new(c: CallbackQuery):
    await c.message.edit_text("Создать новый ключ.\n\nВыбери тариф:", reply_markup=kb_tariffs("create", 0))
    await c.answer()


@router.callback_query(F.data.startswith("pick:key:"))
async def cb_pick_key(c: CallbackQuery):
    key_id = int(c.data.split(":")[2])
    await c.message.edit_text(
        f"{c.from_user.first_name or 'Пользователь'}, вы хотите продлить «Ключ {key_id}»?\n\nВыбери тариф:",
        reply_markup=kb_tariffs("extend", key_id),
    )
    await c.answer()


@router.callback_query(F.data.startswith("tariff:"))
async def cb_tariff(c: CallbackQuery):
    await c.answer("Делаю…", show_alert=False)
    _p = c.data.split(":")
    mode = _p[1]
    key_id = int(_p[2])
    months = int(_p[3])

    try:
        async with SessionLocal() as s:
            async with s.begin():
                svc = KeyService(s)
                if mode == "create":
                    res = await svc.create_new_key(c.from_user.id, months)
                elif mode == "extend":
                    res = await svc.extend_key(c.from_user.id, key_id, months)
                else:
                    raise RuntimeError("Неизвестная операция")

        await c.message.edit_text(
            f"Готово. {('Создал' if mode == 'create' else 'Продлил')} «{res['title']}» ({human_plan(months)}).\n\n"
            f"Happ:\n{res['happ']}\n\n"
            f"Если Happ не открывается — вставь подписку вручную:\n{res['sub']}\n\n"
            f"До: {human_dt(res['expires'])}",
            reply_markup=kb_key_detail(res["key_id"]),
        )

    except Exception as e:
        await c.message.edit_text(f"Ошибка: {e}", reply_markup=kb_back_main())


@router.callback_query(F.data.startswith("key:relink:"))
async def cb_key_relink(c: CallbackQuery):
    await c.answer("Перепривязываю…", show_alert=False)
    key_id = int(c.data.split(":")[2])

    try:
        async with SessionLocal() as s:
            async with s.begin():
                svc = KeyService(s)
                res = await svc.relink(c.from_user.id, key_id)

        await c.message.edit_text(
            f"Готово. Перепривязал «{res['title']}».\n\n"
            f"Happ:\n{res['happ']}\n\n"
            f"Подписка:\n{res['sub']}\n\n"
            f"До: {human_dt(res['expires'])}",
            reply_markup=kb_key_detail(res["key_id"]),
        )
    except Exception as e:
        await c.message.edit_text(f"Ошибка: {e}", reply_markup=kb_back_main())


# ---------------- MY KEYS (stable callbacks) ----------------

@router.callback_query(F.data == "my:keys")
async def cb_my_keys(c: CallbackQuery):
    tg_id = c.from_user.id

    async with SessionLocal() as s:
        svc = KeyService(s)
        keys = await svc.repo.list_keys(tg_id)

        if not keys:
            await c.message.edit_text(
                "У вас пока нет ключей.\n\nНажмите «Купить VPN | Продлить» → «Создать новый ключ».",
                reply_markup=kb_back_main(),
            )
            await c.answer()
            return

        # sync: если ключ удалён в 3x-ui — убираем из БД (не критично, если 3x-ui недоступен)
        try:
            xui = XUIClient()
            async with httpx.AsyncClient() as hc:
                await xui.login(hc)
                inb = await xui.inbounds_list(hc)

            ids_by_inb: dict[int, set[str]] = {}
            for k in keys:
                iid = int(k.inbound_id)
                if iid not in ids_by_inb:
                    ids_by_inb[iid] = xui.list_client_ids(inb, iid)

            removed = 0
            for k in list(keys):
                if str(k.client_uuid) not in ids_by_inb.get(int(k.inbound_id), set()):
                    await s.delete(k)
                    removed += 1

            if removed:
                await s.commit()
                keys = await svc.repo.list_keys(tg_id)
        except Exception:
            pass

    rows = [(k.key_id, _exp_short(k.expires_at)) for k in keys]
    await c.message.edit_text(
        "Ваши ключи.\nНажмите на ключ — откроется инструкция.",
        reply_markup=kb_my_keys_list(rows),
    )
    await c.answer()


@router.callback_query(F.data == "my:back")
async def cb_my_back(c: CallbackQuery):
    await cb_my_keys(c)


@router.callback_query(F.data.startswith("my:key:"))
async def cb_my_key_info(c: CallbackQuery):
    tg_id = c.from_user.id
    key_id = int(c.data.split(":")[2])

    async with SessionLocal() as s:
        svc = KeyService(s)
        key = await svc.repo.get_key(tg_id, key_id)

    if not key:
        await c.message.edit_text("Ключ не найден.", reply_markup=kb_back_main())
        await c.answer()
        return

    from app.adapters.subwrap import build_sub_url

    sub = build_sub_url(key.sub_id)
    connect = f"https://sub.chizhvpn.uk/h/{key.sub_id}"

    text = (
        f"🔑 Ключ {key.key_id}\n"
        f"Действует до: {key.expires_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        "Мини-инструкция:\n"
        "1) Установите Happ (кнопки ниже).\n"
        "2) Нажмите «Подключиться».\n"
        "Telegram откроет браузер и передаст ссылку в Happ.\n\n"
        "Если не открылось:\n"
        "— откройте Happ → добавление/импорт\n"
        f"— вставьте подписку (https):\n{sub}"
    )

    await c.message.edit_text(text, reply_markup=kb_my_key_info(connect))
    await c.answer()