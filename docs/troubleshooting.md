# Troubleshooting

## Бот не отвечает

systemctl status vpnbot-staging  
journalctl -u vpnbot-staging -n 200  

---

## Alembic ошибка

cd /opt/vpnbot/current-staging  
./.venv/bin/alembic current  
./.venv/bin/alembic history  

---

## Webhook не приходит

Проверить:
curl -i -X POST https://pay.chizhvpn.uk/yookassa/wrong -H "Content-Type: application/json" -d '{}'

Ожидаемо: 404

---

## Проверка порта

ss -lntp | grep 8091
