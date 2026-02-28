# YooKassa: платежи + webhook

## Сценарий
1) Бот создаёт платеж через `POST /v3/payments`
2) Пользователю отдаётся `confirmation_url`
3) YooKassa шлёт webhook на публичный endpoint
4) Мы проверяем подпись/секрет и фиксируем платеж
5) Выполняем действие (create/extend)
6) Отдаём пользователю ссылку Happ

## Webhook endpoint
Сервер слушает локально:
- `http://127.0.0.1:8091/yookassa/<TOKEN>`

Где `<TOKEN>` = `YOOKASSA_WEBHOOK_TOKEN`.

Пример проверки:
```bash
curl -i -X POST "https://pay.chizhvpn.uk/yookassa/wrong" -H "Content-Type: application/json" -d '{}'
# ожидаемо 404
