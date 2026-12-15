# Внешний осмотр

Пассивные проверки снаружи, по одному запросу. Делай их с машины вне серверов проекта. Перед запуском предупреди владельца: проверки ключей и паролей вызовут настоящие тревоги в мониторинге.

## Служебные пути и файлы

```bash
D=https://[ДОМЕН]
for p in /admin /app/admin /api/admin /api/admin/usage-report /.env /.env.production /.git/config /.git/HEAD \
         /backup.zip /docker-compose.yml /.ssh/id_rsa /server-status /actuator/health /phpinfo.php \
         /api/health /robots.txt /sitemap.xml; do
  printf "%-32s %s\n" "$p" "$(curl -s -o /dev/null -w '%{http_code} %{size_download}' "$D$p")"
done
```

Ожидается: админка – редирект на вход или 403/404 без данных; админские API – 401/403 без ключа; `.env`, `.git`, архивы – 404; health – без секретов и без внутренних адресов. Проверь также, что ответ 200 на `/admin` – это страница входа, а не данные.

## Заголовки и TLS

```bash
curl -sI $D | grep -iE "strict-transport|content-security|x-frame|x-content-type|referrer-policy|permissions-policy|server|x-powered-by"
echo | openssl s_client -connect [ДОМЕН]:443 -servername [ДОМЕН] 2>/dev/null | openssl x509 -noout -dates -issuer
dig +short A [ДОМЕН]; dig +short AAAA [ДОМЕН]
```

Наличие AAAA важно: если сайт отвечает по IPv6, пределы по IP должны учитывать подсети /64.

## Порты

С внешней машины: `nmap -Pn --top-ports 1000 [ХОСТ]` (если nmap доступен) или по известным портам `nc -zv -w 3 [ХОСТ] 22 80 443 3000 5432 6379 8000-8010 9000`. На сервере – что слушает и где: `ss -tlnp`.

Ожидается: снаружи только 22, 80, 443 у боевого сервера и 22 (плюс туннель с фаерволом по IP) у вспомогательных. Сервисы моделей, базы, очереди – только во внутренней сети или туннеле.

## SSH

```bash
ssh -o BatchMode=yes -o PubkeyAuthentication=no -o PreferredAuthentications=password root@[ХОСТ] true
# ожидается: Permission denied (publickey)
```

На сервере: `sshd -T | grep -E "passwordauthentication|permitrootlogin"`, `grep -c "Failed password" /var/log/auth.log`, `last -n 20`. Неопознанные входы – владельцу для подтверждения. Повторить для каждого сервера проекта, особенно поднятых позже основного.

## Журнал прокси за сутки: кто стучится

```bash
# пути с 404 от автоматики – обычный фон, но смотри, не было ли 200
zcat -f [ЖУРНАЛ]* | jq -r 'select(.status==200) | .request.uri' | grep -E "\.env|\.git|backup|id_rsa|heapdump" | head
```

Сканеры уязвимостей ходят на все сайты подряд. Опасен не сам стук, а ответ 200 на такой путь.
