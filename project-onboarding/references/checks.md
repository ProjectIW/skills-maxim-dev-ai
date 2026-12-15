# Команды сверки

Плейсхолдеры: `[СЕРВЕР]` – `user@host` боевого сервера, `[КЛЮЧ]` – ssh-ключ, `[ПРОД]` – папка выкладки, `[WEB]` – имя контейнера приложения, `[PROXY]` – контейнер обратного прокси, `[БАЗА]` – путь к SQLite или имя контейнера Postgres. Все команды только читают.

## Ревизия и версия

```bash
ssh -i [КЛЮЧ] [СЕРВЕР] 'cat [ПРОД]/.deployed_rev; curl -s localhost:[ПОРТ]/api/health'
git -C [КЛОН] fetch --tags && git -C [КЛОН] log -1 --format="%h %d %s" origin/main
git -C [КЛОН] merge-base --is-ancestor $(ssh [СЕРВЕР] cat [ПРОД]/.deployed_rev) origin/main && echo "прод – предок main"
```

Если выложенная ревизия не предок `origin/main`, на проде есть коммит, которого нет в main (выкладка из ветки или локальной копии). Это стоп-сигнал для любой выкладки до разбора.

## Живые флаги и образ API

```bash
curl -s [ВЕРСИЯ_URL]                                   # версия и флаги, как их видит сам сервис
# только имена и значения флагов, без секретов
docker exec [API] env | grep -E '_(ENABLED|MODE|DISABLED)=' | sort
docker inspect -f '{{.Config.Image}} {{index .Config.Labels "org.opencontainers.image.revision"}}' [API]
grep -E 'API_IMAGE' [ПРОД]/.env                         # какой образ записан для выкладки и отката
# что уедет при первой выкладке: коммиты API между работающим образом и main
git -C [КЛОН] log --oneline [РЕВИЗИЯ_ОБРАЗА]..origin/main -- [ПАПКА_API]
```

Если ревизии в метке образа нет, ищи её по версии: тег `v[ВЕРСИЯ_ИЗ_HEALTH]` или коммит, где версия в коде сменилась на эту. Список коммитов покажи владельцу до первой выкладки.

## Как выложен релиз

```bash
ls -ln [ПРОД]/releases | head; ls [ПРОД]/releases | wc -l      # uid 501 = файлы с macOS; релизов больше KEEP_RELEASES
find [ПРОД]/current/ -name '._*' | head                       # служебные файлы macOS: копировали руками
stat -c '%U:%G %y' [ПРОД]/current/
# файлы и папки в релизе, которых нет в git на выложенной ревизии (стенды, черновики)
comm -13 <(git -C [КЛОН] ls-tree -r --name-only [РЕВИЗИЯ] | sort) \
         <(ssh [СЕРВЕР] "cd [ПРОД]/current && find . -type f | sed 's|^\./||'" | sort) | head -30
```

## Связанные сервисы

```bash
docker ps --format '{{.Names}}\t{{.Image}}\t{{.RunningFor}}' | grep -iE '[ИМЯ_СЕРВИСА]'
systemctl list-units --type=service --state=running | grep -iE '[ИМЯ_СЕРВИСА]'
crontab -l; ls /etc/cron.d
# папка из handbook: под git ли и совпадает ли с origin
git -C [ПАПКА] status -sb 2>&1 | head -3; git -C [ПАПКА] log -1 --format='%h %ad' 2>&1
```

Нет процесса на этом сервере – ищи на других серверах студии и спроси владельца. Папку без процесса в сверке называй «копия, не живой сервис».

## Контейнеры и хвосты

```bash
docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Image}}\t{{.RunningFor}}"
docker inspect -f '{{.Name}} restarts={{.RestartCount}}' $(docker ps -q)
# контейнеры, которых нет в compose проекта (стенды, кандидаты, судьи моделей)
comm -13 <(docker compose -f [ПРОД]/[COMPOSE] ps -a --format '{{.Name}}' | sort) <(docker ps -a --format '{{.Names}}' | sort)
docker images --format "{{.Repository}}:{{.Tag}} {{.Size}} {{.CreatedSince}}" | grep -E "candidate|rollback|stand|qa"
```

Чужие проекты на общем сервере тоже попадут в список: сначала спроси, чьё это.

## Логи и падения

```bash
docker logs --since 24h [WEB] 2>&1 | grep -ciE "error|exception|unhandled"
docker logs --since 24h [WEB] 2>&1 | grep -oE "^\S*\[[a-z-]+\]" | sort | uniq -c | sort -rn | head   # метки журнала
journalctl -k --since "24 hours ago" | grep -i "out of memory\|oom-kill"
```

Логи контейнера живут до его пересоздания. Если нужны для разбора, сохрани заранее: `docker logs [WEB] > /root/[WEB]-$(date +%F-%H%M).log 2>&1`.

## Ресурсы

```bash
df -h / ; free -m ; uptime
docker buildx du | tail -3          # реальный кэш сборок
du -sh /var/lib/containerd 2>/dev/null
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv   # GPU-сервер
nvidia-smi --query-compute-apps=pid,used_memory --format=csv
```

Порог внимания: диск больше 75 %, своп занят целиком, перезапуски контейнера за сутки, память видеокарты выше 80 % в покое.

## Данные (SQLite, только чтение)

Сначала узнай формат дат: `select typeof(createdAt), createdAt from [ТАБЛИЦА] limit 1;` Prisma на SQLite хранит даты числом миллисекунд. Тогда время по Москве – `datetime(createdAt/1000,'unixepoch','+3 hours')`, текстовая дата – `datetime(createdAt,'+3 hours')`.

```sql
-- платежи в ожидании дольше 15 минут
select count(*), min(datetime(createdAt/1000,'unixepoch','+3 hours'))
from Payment where status='PENDING' and createdAt < (strftime('%s','now')-900)*1000;
-- записи в промежуточных статусах дольше 30 минут
select status, count(*) from Meeting
where status in ('UPLOADING','UPLOADED','PROCESSING') and updatedAt < (strftime('%s','now')-1800)*1000
group by status;
-- ошибки обработки за сутки по этапу и коду
select stage, coalesce(errorCode,'-'), count(*) from ProcessingJob
where status='FAILED' and createdAt > (strftime('%s','now')-86400)*1000 group by 1,2;
```

Если на хосте нет `sqlite3`, запускай в одноразовом контейнере с томом только на чтение:

```bash
docker run --rm -v [ПРОД]/data:/d:ro alpine sh -c "apk add -q sqlite && sqlite3 -readonly /d/[ФАЙЛ].db '<запрос>'"
```

Postgres: `docker exec -i [КОНТЕЙНЕР_БД] psql -U "$U" -d [БАЗА] -At -v ON_ERROR_STOP=1 -c "set default_transaction_read_only=on; <запрос>"`. Сложный SQL передавай файлом через stdin: вложенные кавычки в PowerShell и в `ssh '...'` ломаются.

## Следы второго разработчика

```bash
ls -lt [ПАПКА_КОПИЙ] | head          # свежие копии before-* = ручные правки базы
ps -eo pid,etime,args | grep -E "[d]ocker (buildx )?build|[c]ompose.*build"
git log --since="[ДАТА]" --author="[ИМЯ]" --oneline
# коммиты со строкой соавторства ИИ и есть ли в репо механика правила авторства
git log --since="[ДАТА]" -i --grep="Co-Authored-By: Claude" --format="%h %an %ad" --date=short | wc -l
ls CLAUDE.md .githooks/commit-msg; git config core.hooksPath
```
