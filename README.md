# ChizhVPN — Telegram бот VPN-сервиса

Telegram-бот VPN-сервиса ChizhVPN на **Python 3.10 + aiogram v3**, работает на **Ubuntu** под **systemd**.

Бот:
- управляет доступами (клиентами) в **3x-ui (Xray)** через HTTP API
- выдаёт подписку через wrapper **subwrap** (ссылки вида `/u/<TOKEN>`)
- поддерживает **покупку / продление** ключей и выдачу инструкции (Happ)
- использует **PostgreSQL** + миграции **Alembic**
- имеет два окружения: **staging** и **prod**
- поддерживает оплату через **ЮKassa API** + webhook (aiohttp)

## Быстрые ссылки по доке
- Архитектура: `docs/architecture.md`
- Деплой: `docs/deploy.md`
- Переменные окружения: `docs/env.md`
- Платежи YooKassa: `docs/payments-yookassa.md`
- Cloudflare Tunnel: `docs/cloudflare-tunnel.md`
- Troubleshooting: `docs/troubleshooting.md`
- Runbook (аварийные действия): `docs/runbook.md`

## Основные каталоги на сервере
- repo (git): `/opt/vpnbot/repo`
- релизы staging: `/opt/vpnbot/releases/staging/<timestamp-sha>`
- релизы prod: `/opt/vpnbot/releases/prod/<timestamp-sha>`
- активные версии:
  - `/opt/vpnbot/current-staging`
  - `/opt/vpnbot/current-prod`
- env файлы (секреты, не в git):
  - `/opt/vpnbot/shared/staging.env`
  - `/opt/vpnbot/shared/prod.env`

## Сервисы systemd
- staging: `vpnbot-staging.service` (бот @test_chichvpn_bot)
- prod: `vpnbot.service` (бот @chizhvpn_bot)

## Быстрый деплой (staging)
На сервере:
```bash
sudo -u vpnbot /opt/vpnbot/deploy/deploy.sh staging
sudo systemctl status vpnbot-staging --no-pager -l
sudo journalctl -u vpnbot-staging -n 120 --no-pager -o cat
test from Misha

## Тестирование
МАТВЕЙ ЛОЛ