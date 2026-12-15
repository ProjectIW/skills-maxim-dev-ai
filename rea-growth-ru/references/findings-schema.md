# findings.json

Короткий пример структуры – `findings-example.json`.

```
title, lead, date, cost_line, for_company   строки (for_company – в родительном падеже: «Продукта»)
key_points[]        {head, text}                       5 главных выводов
table_note          строка под сравнительной таблицей
serp_notes[]        строки под картой выдачи
ai_facts[]          {tag: "ВИДНО"|"ВЫВОД", text, src?}
competitors_ru[]    {key, name, domain, aliases[], direct_seen: bool, engine, facts[]}
                    key = папка <run>/<key>/free.json; aliases – как бренд пишут в тексте (для поиска в ответах ИИ)
                    direct_seen = название видно в текстах объявлений Директа (serp_geo.json → yandex → ads)
western_table       {head[], rows[][]}
western[]           {name, domain, engine, facts[]}
plays[]             {title, channel, effort, first_result, metric, evidence[] (как facts), prompt}   ровно 10
skip[]              {head, text}
plan14[]            {days, text}
method[]            строки: источники, даты, что не проверено, расходы
footer              строка
```

Правила текста: каждая цифра – из `free.json` или `serp_geo.json`; ВЫВОД всегда говорит, из чего; без «лучший» и «№1» в промптах; без персональных данных.
