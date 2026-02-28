from aiohttp import web
import os

SUBWRAP_BASE = os.environ.get("SUBWRAP_BASE", "https://sub.chizhvpn.uk/u").rstrip("/")
SUBWRAP_ROOT = os.environ["SUBWRAP_ROOT"].strip()

HTML = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Подключение Happ</title>
  <style>
    body {{ font-family: -apple-system, system-ui, Segoe UI, Roboto, Arial; padding: 20px; max-width: 720px; margin: 0 auto; }}
    .btn {{ display:inline-block; padding:14px 16px; border-radius:12px; text-decoration:none; background:#111; color:#fff; margin: 10px 0; }}
    .muted {{ color:#666; font-size:14px; }}
    code {{ background:#f3f3f3; padding:2px 6px; border-radius:6px; }}
  </style>
</head>
<body>
  <h2>Подключение в Happ</h2>
  <p>Нажмите кнопку ниже. Если Happ установлен — он откроется и добавит подписку.</p>

  <a class="btn" href="{HAPP_URL}">🔌 Подключиться</a>

  <p class="muted">
    Если не открылось: откройте Happ → добавление/импорт → вставьте ссылку:<br/>
    <code>{SUB_URL}</code>
  </p>

  <script>
    // Попытка авто-открытия (может не сработать в некоторых браузерах — это нормально)
    setTimeout(function() {{ window.location.href = "{HAPP_URL}"; }}, 150);
  </script>
</body>
</html>"""

async def handler(request: web.Request):
    subid = request.match_info["subid"]
    sub_url = f"{SUBWRAP_BASE}/{SUBWRAP_ROOT}/{subid}"
    happ_url = f"happ://add/{sub_url}"
    return web.Response(text=HTML.format(HAPP_URL=happ_url, SUB_URL=sub_url), content_type="text/html")

app = web.Application()
app.router.add_get("/h/{subid}", handler)

if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=18080)
