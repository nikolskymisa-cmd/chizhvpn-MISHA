# Архитектура системы

## Компоненты

### 1. Telegram Bot (aiogram v3)
- Обрабатывает команды и кнопки
- Создаёт платежи
- Управляет ключами VPN
- Выдаёт Happ и subscription ссылки

### 2. PostgreSQL
Основные таблицы:

#### users
- id
- telegram_id
- created_at

#### keys
- user_id
- inbound_id
- client_uuid
- sub_id
- expires_at

#### payments
- user_id
- mode (create/extend)
- key_id
- months
- amount_rub
- external_id
- status
- processed
- created_at
- paid_at

---

### 3. 3x-ui (Xray)
Бот через HTTP API:
- логинится
- создаёт клиента
- обновляет срок
- удаляет клиента

---

### 4. subwrap
Формирует subscription:
- base64 конфигурацию
- добавляет метаданные
- строит routing-link Happ

---

### 5. YooKassa
- Создание платежа: POST /v3/payments
- Получение статуса: GET /v3/payments/{id}
- Webhook: подтверждение оплаты

---

## Поток оплаты (sequence)

Пользователь → Бот → YooKassa → Webhook → Бот → 3x-ui → Пользователь

1. Пользователь нажимает "Купить"
2. Бот создаёт платеж
3. YooKassa возвращает confirmation_url
4. Пользователь оплачивает
5. YooKassa отправляет webhook
6. Бот проверяет статус
7. Бот создаёт/продлевает ключ
8. Бот отправляет Happ ссылку
