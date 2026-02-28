import asyncio
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

import aiohttp
import asyncpg

STATE_PATH_DEFAULT = "/opt/vpnbot/shared/health_state.json"


@dataclass
class CheckResult:
    name: str
    ok: bool
    latency_ms: int
    detail: str = ""


def env(name: str, default: str | None = None) -> str:
    v = os.getenv(name)
    if v is None or v == "":
        if default is None:
            raise RuntimeError(f"Missing env var: {name}")
        return default
    return v


def parse_admins(raw: str) -> List[str]:
    # поддержим "123,456" / "123 456" / "123;456"
    items = re.split(r"[,\s;]+", raw.strip())
    return [x for x in items if x.isdigit()]

def normalize_pg_dsn(dsn: str) -> str:
    # asyncpg принимает postgresql:// или postgres://
    if dsn.startswith("postgresql+asyncpg://"):
        return "postgresql://" + dsn[len("postgresql+asyncpg://"):]
    if dsn.startswith("postgres+asyncpg://"):
        return "postgres://" + dsn[len("postgres+asyncpg://"):]
    return dsn


async def check_db(database_url: str) -> CheckResult:
    t0 = time.perf_counter()
    try:
        conn = await asyncpg.connect(dsn=database_url, timeout=5, ssl=False)
        try:
            await conn.execute("SELECT 1;")
        finally:
            await conn.close()
        ms = int((time.perf_counter() - t0) * 1000)
        return CheckResult("db", True, ms)
    except Exception as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return CheckResult("db", False, ms, detail=str(e)[:200])


async def check_http(name: str, url: str) -> CheckResult:
    t0 = time.perf_counter()
    try:
        timeout = aiohttp.ClientTimeout(total=6)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.get(url, allow_redirects=True) as r:
                _ = await r.read()
                ms = int((time.perf_counter() - t0) * 1000)
                ok = 200 <= r.status < 500  # 5xx считаем падением
                return CheckResult(name, ok, ms, detail=f"status={r.status}")
    except Exception as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return CheckResult(name, False, ms, detail=str(e)[:200])


def load_state(path: Path) -> Dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"last": {}}


def save_state(path: Path, state: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def format_report(results: List[CheckResult]) -> Tuple[str, Dict[str, Any]]:
    summary: Dict[str, Any] = {}
    lines = []
    overall_ok = True
    for r in results:
        summary[r.name] = {"ok": r.ok, "latency_ms": r.latency_ms, "detail": r.detail}
        emoji = "✅" if r.ok else "🔴"
        lines.append(f"{emoji} {r.name}: {r.latency_ms}ms ({r.detail})")
        overall_ok = overall_ok and r.ok

    head = "✅ Health OK" if overall_ok else "🚨 Health PROBLEM"
    return head + "\n" + "\n".join(lines), summary


async def tg_notify(bot_token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as s:
        async with s.post(url, json=payload) as r:
            if r.status >= 400:
                body = await r.text()
                raise RuntimeError(f"Telegram sendMessage failed: {r.status} {body[:200]}")


async def main() -> None:
    database_url = normalize_pg_dsn(env("DATABASE_URL"))
    bot_token = env("BOT_TOKEN")

    admins_raw = env("ADMINS")
    admins = parse_admins(admins_raw)
    if not admins:
        raise RuntimeError("ADMINS is empty/invalid (expected telegram numeric ids)")

    # subwrap живой, даже если отдаёт 404 — это OK (мы считаем 2xx..4xx живым)
    subwrap_url = env("SUBWRAP_HEALTH_URL", "http://127.0.0.1:8090/")

    # xui base
    xui_base = env("XUI_BASE").rstrip("/")
    xui_url = xui_base + "/"

    state_path = Path(env("HEALTH_STATE_PATH", STATE_PATH_DEFAULT))
    state = load_state(state_path)
    last = state.get("last", {})

    results = [
        await check_db(database_url),
        await check_http("subwrap", subwrap_url),
        await check_http("xui", xui_url),
    ]

    text, summary = format_report(results)

    # сравниваем ТОЛЬКО ok-статусы, чтобы не спамить из-за прыгающего latency
    stable = {k: {"ok": v["ok"]} for k, v in summary.items()}
    last_stable = state.get("last_stable", {})

    changed = stable != last_stable

    state["last"] = summary              # оставим полный отчёт (для истории/логов)
    state["last_stable"] = stable        # а это то, по чему решаем слать/не слать
    state["updated_at"] = int(time.time())
    save_state(state_path, state)

    print(text)

    if changed:
        await tg_notify(bot_token, admin_id, text)


if __name__ == "__main__":
    asyncio.run(main())