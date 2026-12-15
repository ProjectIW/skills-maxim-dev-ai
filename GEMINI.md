# Руководство по библиотеке скиллов для Google Antigravity

Этот файл описывает, как эффективно использовать скиллы из репозитория `skills-maxim-dev-ai` в **Google Antigravity** (модели Gemini). Все скиллы полностью совместимы и с **Claude Code**, и с **Google Antigravity** – в каждом `SKILL.md` сохранён базовый конвейер и добавлен раздел **«Работа в Google Antigravity»**.

Автор библиотеки: Максим Дедяев ([@maxim_ai_dev](https://t.me/maxim_ai_dev)).

## Соответствие инструментов Claude Code и Google Antigravity

| В тексте скилла (Claude Code) | Эквивалент в Google Antigravity |
|---|---|
| `Read` (`offset`/`limit`) | `read_file` (`StartLine`/`EndLine`), также напрямую читает PNG, PDF, видео и аудио |
| `Agent` (`Explore` / `general-purpose`) | `invoke_subagent` (`research` для read-only, `self` для полного набора) или `run_workflow` с `parallel()` |
| `Claude in Chrome` / браузер панели | встроенный `browser` subagent (капчу никогда не обходить – останавливаться и передавать пользователю) |
| Веб-поиск | `search_web` |
| HTML-макет «Вариант A / B / Сейчас» | интерактивный виджет `generative_ui` в чате или автономный HTML-артефакт со ссылкой `file:///...` |
| Иллюстрации к макетам | встроенный `image-generator` (при соблюдении палитры и запрета на текст и логотипы) |
| Локальный `git` (если не установлен на Windows) | подключённый **GitHub MCP** (`get_file_contents`, `search_code`, `list_commits`, `list_tags`, `push_files`) |
| `CLAUDE.md` и `MEMORY.md` | синхронизация правил в `GEMINI.md`, `AGENTS.md` и `.agents/rules/` |

## Базовые принципы безопасности при работе со скиллами

1. **Боевая база – только чтение** (`sqlite3 -readonly`, `PGOPTIONS='-c default_transaction_read_only=on'`). Любая запись – только готовой командой владельцу после явного согласования.
2. **Никаких секретов в чате и коде.** Ключи и пароли не печатать; если секрет попал в переписку, рекомендовать перевыпуск.
3. **Опасные проверки – только на изолированном стенде.** При делегировании задач субагентам (`invoke_subagent` / `run_workflow`) дословно передавай запрет на изменяющие запросы (`POST`/`PUT`/`DELETE`) к проду.
4. **Капчи не обходить.** При проверках выдачи, SEO или конкурентов (`seo-geo-launch`, `rea-growth-ru`) на капче останавливаться и просить пользователя пройти её вручную.
5. **Публичные тексты и видимые правки главной – до кода и выкладки** показывать владельцу продукта.
6. **Коммиты – без строк соавторства ИИ** (`Co-Authored-By`), если в проекте принято чистое авторство разработчика.

## Скиллы и нативные сценарии в Antigravity

- **`antislop-design-pass`** – макеты «A / B / Сейчас» через `generative_ui`, проверка 1440 / 1280 / 390 через `browser` subagent (4K и попиксельная сверка – Puppeteer на сервере или в CI).
- **`llm-model-bench`** – проверка сроков вывода моделей и лицензий через `search_web`, параллельные прогоны через `run_workflow`, прослушивание эталонного аудио напрямую через `read_file`.
- **`seo-geo-launch`** – замер выдачи через `search_web` и `browser`, правки метаданных и `robots.txt` через GitHub MCP, сверка юридических текстов Метрики и cookie со скиллом `ru-pd-compliance`.
- **`handbook-and-memory-upkeep`** – синхронизация `CLAUDE.md` с `GEMINI.md` / `AGENTS.md`, обновление документации через GitHub MCP, подсказка `/compact` при заполнении контекста.
- **`project-onboarding`** – чтение `GEMINI.md` / `AGENTS.md` / `CLAUDE.md`, сверка истории git через GitHub MCP при отсутствии локального `git`, read-only проверки сервера по SSH.
- **`security-audit-verify`** – явные запреты каждому субагенту, дополнительная проверка Supply Chain / MCP и prompt injection для агентских систем.
- **`ru-pd-compliance`** – сбор реестра ПДн и сверка обещаний с кодом через GitHub MCP / `research` subagent, проверка актуальных норм 152-ФЗ и РКН через `search_web`.
- **`rea-growth-ru`** – первичный поиск конкурентов через `search_web`, съём выдачи и ответов ИИ через `browser` subagent, локальный рендер HTML-отчёта и проверка на 1440 / 390 px.
