# Браузерный режим: выдача и ответы ИИ без treg

Режим по умолчанию. Бесплатно, без иностранной карты. Покрывает то, чего нет в treg: Алису, Нейро, GigaChat. Медленнее: 5 запросов и 3 вопроса – 10–15 минут.

## Что проверено (12.11.2026, браузер приложения, панель скрыта, зарубежный адрес)

| Источник | Итог |
|---|---|
| Google, 5 запросов | работает: сниппет ниже снял все 5, капчи не было, `from_browser.py` и отчёт собрались |
| Яндекс | капча с первого запроса; пользователь пропустил. Сниппет Яндекса на живой странице **не проверен** – при первом запуске сверь `items` с `get_page_text` |
| Алиса, ChatGPT | открываются без входа, поле ввода находится, но в скрытой панели вопрос не отправляется (страница не отрисована) |
| `site:t.me` в Google | без входа возвращает обычную выдачу – упоминания не сняты |

Вывод: для Яндекса и ассистентов нужен Claude in Chrome или открытая панель браузера приложения.

## Какой браузер

1. **Claude in Chrome** (настоящий Chrome пользователя) – первым. Живой профиль: у Яндекса реже капча, у ассистентов есть вход.
2. **Браузер приложения** (`mcp__Claude_Browser__*`) – если Chrome не подключён. Проверь `tabs_context`: панель **скрыта** → страница работает в фоне. Тогда поиск Google читается, а клики в чатах ассистентов не проходят, и капчу не решить. Попроси пользователя открыть панель браузера до шага с Яндексом и ассистентами.

## Правила

- **Капча – стоп.** Не решать и не обходить. Скажи пользователю одной строкой: «Яндекс просит подтвердить, что вы не робот – пройдите проверку в браузере и напишите "готово"». Не прошёл – запрос в `notes` как «капча», дальше без него.
- **Cookie-плашки** – «Разрешить обязательные» / «Отклонить», не «Разрешить все».
- **Вопросы ассистентам** – в новом чате, без входа, если сервис это позволяет. В ChatGPT – временный чат. Ответ в аккаунте пользователя учитывает его историю: отметь в `notes`, где был вход.
- **Не вводить** личные данные, почту, телефон. Не входить в аккаунты за пользователя.
- **Адрес и регион.** Выдача зависит от адреса: с VPN Google и Яндекс показывают не то, что видят в Москве. Отметь это в `notes`. В Яндексе `lr=213` (Москва) задаёт регион выдачи.
- Между запросами к Яндексу – пауза 5–10 секунд: подряд идущие запросы чаще дают капчу.

## Адреса

| Что | Адрес |
|---|---|
| Яндекс | `https://yandex.ru/search/?text=<запрос>&lr=213` |
| Google (Россия) | `https://www.google.com/search?q=<запрос>&hl=ru&gl=ru&num=10` |
| Упоминания в Telegram | Яндекс: `site:t.me "<домен>"`. Google без входа оператор `site:` игнорирует и отдаёт обычную выдачу (12.11.2026) |
| Алиса | `https://alice.yandex.ru/` – поле «Спросите о чём угодно», кнопка «Отправить» |
| Нейро | `https://ya.ru/neuro/search?text=<вопрос>` (капча – как у Яндекса) |
| ChatGPT | `https://chatgpt.com/` (временный чат) |
| GigaChat | `https://giga.chat/` (нужен вход по Сбер ID – только если пользователь уже вошёл) |

Запрос в адресе – через `encodeURIComponent`.

## Снять выдачу Google (проверено 12.11.2026)

Ссылки результатов Google теперь ведут на `/goto?url=<шифр>`, настоящий адрес берётся из `cite`. Выполни в странице выдачи:

```js
JSON.stringify({
  captcha: /\/sorry\/|unusual traffic/i.test(location.href + document.body.innerText.slice(0, 1500)),
  organic: [...document.querySelectorAll('#search a h3')].map((h, i) => {
    const box = h.closest('[data-hveid]') || h.closest('a').parentElement.parentElement;
    const c = [...box.querySelectorAll('cite')].map(x => x.innerText.split(' ')[0]).find(t => /^(https?:\/\/)?[\w.-]+\.[a-z]{2,}/i.test(t)) || '';
    // форумы (Reddit и т. п.) показывают вместо адреса имя площадки и раздел через точку-разделитель – берём имя
    const site = (h.closest('a').innerText.split('\n').filter(Boolean)[1] || '').split(/[\s\u00a0]+[\u00b7\u22c5\u2022][\s\u00a0]+/)[0];
    return {pos: i + 1, title: h.innerText.slice(0, 120), link: /^https?:/.test(c) ? c : (c ? 'https://' + c : ''), site};
  }).slice(0, 10),
  ads: [...document.querySelectorAll('#tads [data-text-ad], #tadsb [data-text-ad]')].map(x => ({
    title: ((x.querySelector('[role=heading]') || {}).innerText || '').slice(0, 120),
    host: ((x.querySelector('[data-dtld]') || {}).dataset || {}).dtld || ''}))
})
```

## Снять выдачу Яндекса (не проверено на живой странице)

```js
JSON.stringify({
  captcha: /showcaptcha|smartcaptcha/i.test(location.href) || /Вы не робот/i.test(document.title),
  items: [...document.querySelectorAll('li.serp-item')].map(li => {
    const a = li.querySelector('a.OrganicTitle-Link, a[href] h2')?.closest('a') || li.querySelector('a[href]');
    if (!a) return null;
    const title = (li.querySelector('.OrganicTitle-LinkText, h2') || a).innerText.slice(0, 120);
    const pathText = (li.querySelector('.Path, .OrganicHost, .organic__path') || {}).innerText || '';
    const ad = /yabs\.yandex/.test(a.href) || /(^|\n)\s*Реклама\s*(\n|$)/.test(li.innerText.slice(0, 400));
    return {title, link: a.href, shown_host: pathText.split(/[›\s]/)[0], ad};
  }).filter(Boolean)
})
```

Органика – элементы с `ad: false` по порядку (`pos` с 1); реклама – `ad: true`, адрес рекламодателя – `shown_host` (ссылка ведёт на yabs.yandex.ru). Разметка Яндекса меняется: если `items` пуст, а капчи нет – прочитай страницу `get_page_text` и разбери вручную.

## Спросить ассистента

1. Новый чат. 2. Найди поле ввода (`find` «Спросите о чём угодно» / «Message»), кликни по ссылке на элемент, введи вопрос. 3. Нажми «Отправить» через `find` (Enter не всегда отправляет). 4. Подожди 20–40 секунд, читай `get_page_text`, пока ответ не перестанет расти. 5. Сохрани ответ целиком и ссылки-источники, если они есть.

## Куда писать

`<run>/captures.json` (формат – в шапке `scripts/from_browser.py`), затем:

```
python -I scripts/from_browser.py <run> <run>/config.json <run>/captures.json
```

Получится `serp_geo.json` того же вида, что у режима treg; отчёт собирается как обычно.
