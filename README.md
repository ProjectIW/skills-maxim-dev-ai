# Скиллы для ИИ-агентов (Claude Code, Google Antigravity и др.)

Набор практических скиллов для ИИ-агентов от Максима Дедяева – разработчика и технического директора команды АЙСПЕКТР.

Поддерживаются **Claude Code**, **Google Antigravity** (Gemini), а также другие агенты, работающие со стандартом `SKILL.md` (Cursor, Codex и др.).

Telegram-канал: [@maxim_ai_dev](https://t.me/maxim_ai_dev) – новые скиллы и разборы работы с ИИ в разработке.

## Что такое скилл

Скилл – папка с файлом `SKILL.md` и вспомогательными материалами. В начале `SKILL.md` указаны имя и описание: по описанию агент сам понимает, когда скилл пригодится, и подгружает его инструкции в работу. Так повторяющиеся процедуры (дизайн-ревью, аудит безопасности, вход в живой проект, выбор модели, запуск SEO, проверка 152-ФЗ, разбор конкурентов, ведение документации) выполняются каждый раз одинаково и с учётом реальных ловушек, а не с чистого листа.

Для пользователей **Google Antigravity** в корне репозитория лежит [GEMINI.md](GEMINI.md) со сводкой соответствия инструментов и рекомендациями по запуску.

## Скиллы (8)

| Скилл | Версия | Для чего | Когда срабатывает |
|---|---|---|---|
| [antislop-design-pass](antislop-design-pass/) | `1.1.1` | Дизайн-проход экрана, письма, документа или лендинга без «нейрослопа»: макет дизайнера главнее правил вкуса, разбор референсов, макет до кода с переключателем «A / B / Сейчас», жёсткие запреты, проверка снимками на всех ширинах, сравнение стилей прод-сборки и dev, замер нагрузки анимаций, Safari | «переделай экран», «редизайн», «по референсу», «выглядит как сделанное ИИ», «аудит UI/UX», «адаптив под все экраны» |
| [llm-model-bench](llm-model-bench/) | `1.0.1` | Выбор LLM (включая текстовые и агентские), моделей распознавания речи и разметки говорящих на своих данных: эталоны с истиной, метрики (WER по значимым словам, числа, имена, JSON-схема, стабильность, TTFT, tool-use), слепая A/B-оценка людьми, замер скорости, памяти и цены | «подбери модель», «сравни качество», «заменить модель X», «слепая оценка», «почему стало медленнее» |
| [seo-geo-launch](seo-geo-launch/) | `1.2.2` | Вывод сайта в поиск и в ответы ИИ-ассистентов с упором на российский рынок: canonical, метаданные в `<head>` (Next.js `htmlLimitedBots`), robots с Clean-param, sitemap, schema.org, llms.txt, IndexNow, Яндекс Вебмастер, Search Console, Bing, превью ссылок и прогрев в Telegram, вариант для статического сайта, блог, Метрика, панель ИИ-ответов | «нас нет в поиске», «SEO», «GEO», «llms.txt», «превью ссылки», «подключить Вебмастер», запуск публичного сайта |
| [handbook-and-memory-upkeep](handbook-and-memory-upkeep/) | `1.0.4` | Поддержка рабочей инструкции проекта (handbook), памяти и правил агента (`CLAUDE.md`, `GEMINI.md`, `AGENTS.md`) и карточки проекта после выкладок, аудитов и инцидентов; памятка второму разработчику и хук коммитов | «обнови инструкцию», «запиши в память», «готовимся к новому чату», «память переполнена» |
| [project-onboarding](project-onboarding/) | `1.1.1` | Вход в существующий проект в новом чате: восстановление контекста по handbook и памяти, сверка прода с git по контрольным суммам (`prod-vs-git.sh`), проверка живых флагов и образа API, здоровья, диска, связанных сервисов и правок второго разработчика | «продолжаем работу над проектом», «освежи контекст», «сверь прод с git», «что изменилось с прошлого чата» |
| [security-audit-verify](security-audit-verify/) | `1.1.2` | Аудит безопасности веб-продукта с ИИ (OWASP ASVS 5.0 L2, WSTG, API Top 10, LLM Top 10, MCP / Supply Chain) и сверка чужого пентест-отчёта: изолированный стенд, чек-лист 19 классических дыр, ввод CSP Report-Only и шаблоны реестра находок на Python/TS/CSV | «аудит безопасности», «проверь, есть ли дыры», «какие уязвимости реальны», разбор PDF/CSV с находками |
| [ru-pd-compliance](ru-pd-compliance/) | `1.1.1` | Инженерная сверка персональных данных по 152-ФЗ: реестр данных из кода, локализация и трансграничная передача (включая ботов и Telegram), отдельное согласие с 01.09.2025, плашка cookie и Метрика, удаление аккаунта, биометрия, сверка обещаний в текстах с кодом и сбор фактов для уведомления РКН (не юридическая консультация) | «собрать факты для уведомления РКН», «проверь политику и согласие», «подключить Метрику», «данные не покидают Россию – это правда?» |
| [rea-growth-ru](rea-growth-ru/) | `0.2.1` | Бесплатный разбор роста конкурентов на российском рынке: сайт, счётчики и пиксели, выручка и штат по данным ФНС (`checko.ru`), вакансии hh.ru, Telegram, RuTube, выдача Яндекса и Google, Директ и ответы ИИ (в браузере или через treg) с генерацией HTML-отчёта и 10 приёмов с промптами | «разбери конкурента», «как растёт X», «что делают аналоги в России», «откуда у них клиенты», «SEO и GEO конкурентов» |

## Установка

### Claude Code

Скопируйте папки, в которых есть `SKILL.md`, в `~/.claude/skills` (для всех проектов) или в `.claude/skills` внутри проекта (только для него). Новая сессия Claude Code подхватит скиллы сама.

Bash (macOS, Linux, Git Bash):

```bash
git clone https://github.com/ProjectIW/skills-maxim-dev-ai.git
mkdir -p ~/.claude/skills
for d in skills-maxim-dev-ai/*/; do
  [ -f "$d/SKILL.md" ] && cp -r "$d" ~/.claude/skills/
done
```

PowerShell (Windows):

```powershell
git clone https://github.com/ProjectIW/skills-maxim-dev-ai.git
$dst = Join-Path $HOME ".claude\skills"
New-Item -ItemType Directory -Force $dst | Out-Null
Get-ChildItem "skills-maxim-dev-ai" -Directory |
  Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } |
  ForEach-Object { Copy-Item $_.FullName $dst -Recurse -Force }
```

### Google Antigravity

Скопируйте папки скиллов в глобальную директорию `~/.gemini/antigravity/skills` или в `.agents/skills` внутри конкретного проекта (либо подключите локальным плагином в `~/.gemini/config/plugins/`).

Bash (macOS, Linux, Git Bash):

```bash
git clone https://github.com/ProjectIW/skills-maxim-dev-ai.git
mkdir -p ~/.gemini/antigravity/skills
for d in skills-maxim-dev-ai/*/; do
  [ -f "$d/SKILL.md" ] && cp -r "$d" ~/.gemini/antigravity/skills/
done
```

PowerShell (Windows):

```powershell
git clone https://github.com/ProjectIW/skills-maxim-dev-ai.git
$dst = Join-Path $HOME ".gemini\antigravity\skills"
New-Item -ItemType Directory -Force $dst | Out-Null
Get-ChildItem "skills-maxim-dev-ai" -Directory |
  Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } |
  ForEach-Object { Copy-Item $_.FullName $dst -Recurse -Force }
```

Подробности адаптации под инструменты Antigravity см. в [GEMINI.md](GEMINI.md).

### Другие агенты (Cursor, Codex и совместимые со стандартом `SKILL.md`)

Скопируйте нужные папки со `SKILL.md` в директорию скиллов вашего агента (например, `.agents/skills` или `.cursor/skills` в корне проекта).

## Требования для скриптов

Сами инструкции работают без установки чего-либо. Вспомогательным скриптам нужны:

- `antislop-design-pass/scripts/*.mjs` – Node.js 18+, пакет `puppeteer-core` и установленный Chromium (путь – в переменной `CHROMIUM`);
- `llm-model-bench/scripts/wer_significant.py` – Python 3.9+, только стандартная библиотека;
- `llm-model-bench/scripts/add-noise.sh` – bash и ffmpeg 5+;
- `project-onboarding/scripts/prod-vs-git.sh` – bash, git, ssh и `sha256sum`;
- `rea-growth-ru/scripts/*.py` – Python 3.9+, только стандартная библиотека (браузерный режим бесплатный; для режима treg нужен токен в `~/.treg-token` или `TREG_TOKEN`).

## Как устроен скилл

```
имя-скилла/
  SKILL.md        имя, описание (по нему скилл срабатывает) и основная процедура
  references/     подробности: чек-листы, протоколы, метрики – читаются по ссылке из SKILL.md
  scripts/        готовые скрипты для проверок, сбора данных и замеров
  assets/         шаблоны: HTML для слепой оценки, robots.txt, llms.txt, реестры и скелет инструкции
```

`SKILL.md` держится коротким: в контекст попадает только он, а подробности подгружаются, когда до них доходит дело.

## Лицензия

MIT, см. [LICENSE](LICENSE).
