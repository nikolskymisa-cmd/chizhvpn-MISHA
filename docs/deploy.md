# Деплой

## Ветки

- main — продакшен
- staging — тестирование
- feat/* — разработка фич

---

## Локальная работа

git checkout staging  
git pull  
# правки  
git add .  
git commit -m "описание"  
git push  

---

## Деплой staging

sudo -u vpnbot /opt/vpnbot/deploy/deploy.sh staging

---

## Promote в прод

sudo -u vpnbot /opt/vpnbot/deploy/promote.sh

---

## Проверка сервиса

systemctl status vpnbot-staging  
journalctl -u vpnbot-staging -n 200 --no-pager  

---

## Проверка версии

readlink -f /opt/vpnbot/current-staging  
readlink -f /opt/vpnbot/current-prod  
