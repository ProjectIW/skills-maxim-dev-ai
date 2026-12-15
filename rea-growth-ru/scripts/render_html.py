"""Сборка HTML-отчёта из собранных данных и findings.json.

Запуск:  python -I render_html.py <run_dir> <findings.json> <out.html>

Таблицы «Сравнение» и «Выдача» строятся из <run_dir>/<ключ>/free.json и <run_dir>/serp_geo.json.
Всё остальное (выводы, приёмы, промпты) – из findings.json (схема: references/findings-schema.md).
"""
import json, os, re, sys, statistics, html

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def load(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def money_line(legal):
    for l in legal or []:
        if l.get("type") == "ИП":
            return "ИП, отчётности нет", ""
        line = l.get("revenue_line") or ""
        m = re.search(r"(?:выросла|снизилась|составила)[^0-9]*([\d,]+\s*(?:млн|млрд|тыс)\.?\s*руб\.?)\s*([+\-−]?\d+%)?", line)
        if m:
            return m.group(1).replace(" руб.", " ₽").replace(" руб", " ₽"), (m.group(2) or "")
    return "не видно", ""


def staff(legal):
    for l in legal or []:
        m = re.search(r"(\d+)\s+человек", l.get("staff_line") or "")
        if m: return m.group(1)
    return "–"


def regdate(legal):
    for l in legal or []:
        m = re.search(r"(\d{1,2}\s+\S+\s+\d{4})", l.get("registered") or "")
        if m: return m.group(1)
    return "–"


def tg_stats(tgs):
    best = None
    for t in tgs or []:
        if t.get("posts"):
            v = [p.get("views_n", 0) for p in t["posts"]]
            cur = (t["info"].get("subscribers") or "?", int(statistics.median(v)), t["channel"])
            if not best or v and statistics.median(v) > best[1]: best = cur
    return best


def visibility(sg, domain, names):
    """Видимость домена считается здесь из сырых данных, а не из config: конкурент, найденный уже после
    прогона serp_geo (так было с Сонаром), тоже получает свои цифры."""
    rx = re.compile("|".join(re.escape(n) for n in list(names) + [domain]), re.I)
    def pos(rows):
        p = [x.get("pos") for x in rows if (x.get("host") or "").endswith(domain)]
        return min(p) if p else None
    # ассистенты: режим treg пишет chatgpt/perplexity в корень, браузерный режим – в assistants
    engines = {k: sg[k] for k in ("chatgpt", "perplexity") if sg.get(k)}
    engines.update(sg.get("assistants") or {})
    return {
        "yandex": [(q, pos(d["organic"])) for q, d in sg.get("yandex", {}).items()],
        "google": [(q, pos(rows)) for q, rows in sg.get("google", {}).items()],
        "ai": {eng: [(q, bool(rx.search(json.dumps(d, ensure_ascii=False)))) for q, d in qa.items()] for eng, qa in engines.items()},
    }


ENGINE_NAMES = {"alice": "Алиса", "neuro": "Нейро", "chatgpt": "ChatGPT", "gigachat": "GigaChat", "perplexity": "Perplexity"}


def ai_cell(ai):
    return "; ".join(f"{ENGINE_NAMES.get(e, e)} {sum(h for q, h in v)} из {len(v)}" for e, v in ai.items() if v) or "не проверено"


def ai_engines(sg):
    names = [ENGINE_NAMES.get(k, k) for k in ("chatgpt", "perplexity") if sg.get(k)] + [ENGINE_NAMES.get(k, k) for k in (sg.get("assistants") or {})]
    return ", ".join(names) or "ассистенты не проверялись"


def subs_ru(s):
    s = str(s)
    if s.upper().endswith("K"): return s[:-1].replace(".", ",") + " тыс."
    if s.upper().endswith("M"): return s[:-1].replace(".", ",") + " млн"
    return s


def rank_cell(vals):
    if not vals:
        return "не снято"
    hits = [v for v in vals if v and v <= 10]
    return f"{len(hits)} из {len(vals)}" + (f" (лучшая {min(hits)})" if hits else "")


CSS = """
:root{--bg:#f7f6f2;--paper:#ffffff;--ink:#1d1c1a;--muted:#6b6862;--line:#e3e0d8;--accent:#2f5d50;--accent-soft:#e6efe9;--warn:#8a4b14;--warn-soft:#f6ebdf;--mark:#fff3c4}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#151514;--paper:#1d1d1b;--ink:#ecebe6;--muted:#a19e96;--line:#34332f;--accent:#8cc4b0;--accent-soft:#22302b;--warn:#e3a66b;--warn-soft:#33281e;--mark:#3d3620}}
:root[data-theme="dark"]{--bg:#151514;--paper:#1d1d1b;--ink:#ecebe6;--muted:#a19e96;--line:#34332f;--accent:#8cc4b0;--accent-soft:#22302b;--warn:#e3a66b;--warn-soft:#33281e;--mark:#3d3620}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Golos Text",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1120px;margin:0 auto;padding:40px 24px 80px}
header.top{display:flex;justify-content:space-between;gap:24px;align-items:flex-start;border-bottom:1px solid var(--line);padding-bottom:28px;margin-bottom:36px}
h1{font-family:"Source Serif 4",Georgia,serif;font-weight:600;font-size:40px;line-height:1.1;letter-spacing:-.01em;margin:0 0 12px}
h2{font-family:"Source Serif 4",Georgia,serif;font-weight:600;font-size:28px;margin:56px 0 8px;letter-spacing:-.005em}
h3{font-size:18px;margin:0 0 6px}
.lead{color:var(--muted);max-width:720px;margin:0}
.meta{color:var(--muted);font-size:14px;text-align:right;min-width:200px}
.theme{margin-top:10px;background:none;border:1px solid var(--line);color:var(--ink);border-radius:8px;padding:6px 10px;font:inherit;font-size:13px;cursor:pointer}
nav.toc{display:flex;flex-wrap:wrap;gap:8px 18px;font-size:14px;margin:-12px 0 8px}
nav.toc a{color:var(--muted);text-decoration:none;border-bottom:1px solid var(--line)}
nav.toc a:hover{color:var(--ink)}
.sub{color:var(--muted);margin:0 0 20px;max-width:760px}
.keys{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin:0;padding:0;list-style:none}
.keys li{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.keys b{display:block;margin-bottom:4px}
.tablewrap{overflow-x:auto;background:var(--paper);border:1px solid var(--line);border-radius:12px}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-weight:600;color:var(--muted);font-size:12.5px;white-space:nowrap;background:var(--paper);position:sticky;top:0}
tr:last-child td{border-bottom:none}
td.num{font-variant-numeric:tabular-nums;white-space:nowrap}
td.co{font-weight:600;white-space:nowrap}
.yes{color:var(--accent);font-weight:600}.no{color:var(--muted)}
.serp{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}
.serp .card ol{margin:6px 0 0;padding-left:22px;font-size:14px}
.serp .card li{padding:2px 0}
.serp mark{background:var(--mark);color:inherit;padding:0 3px;border-radius:3px}
.serp .ads{font-size:13px;color:var(--muted);margin-top:8px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:18px 20px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}
.co-head{display:flex;justify-content:space-between;gap:12px;align-items:baseline;margin-bottom:8px}
.co-head a{color:var(--muted);font-size:14px}
.engine{font-size:14px;color:var(--muted);margin:0 0 10px}
.facts{margin:0;padding:0;list-style:none}
.facts li{padding:7px 0;border-top:1px solid var(--line);font-size:14.5px}
.tag{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.04em;border-radius:4px;padding:1px 6px;margin-right:6px;vertical-align:1px}
.tag.seen{background:var(--accent-soft);color:var(--accent)}.tag.inf{background:var(--warn-soft);color:var(--warn)}
.facts a{color:var(--muted);font-size:13px}
.play{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:20px 22px;margin-bottom:14px}
.play-h{display:flex;gap:14px;align-items:baseline}
.play-n{font-family:"Source Serif 4",Georgia,serif;font-size:26px;color:var(--accent);min-width:30px}
.play-meta{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:13.5px;color:var(--muted);margin:8px 0 10px 44px}
.play-meta b{color:var(--ink);font-weight:600}
.play .ev{margin:0 0 12px 44px;padding:0;list-style:none;font-size:14.5px}
.play .ev li{padding:3px 0}
.prompt{margin-left:44px;position:relative}
.prompt pre{white-space:pre-wrap;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:14px 16px 14px;font:13.5px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;margin:0}
.copy{position:absolute;top:8px;right:8px;background:var(--paper);border:1px solid var(--line);color:var(--ink);border-radius:8px;padding:5px 10px;font:inherit;font-size:12.5px;cursor:pointer}
.copy:hover{border-color:var(--accent)}
ul.plain{margin:0;padding-left:20px}ul.plain li{padding:4px 0}
.days{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.days .card h3{font-size:15px;color:var(--accent)}
footer{margin-top:64px;color:var(--muted);font-size:13px;border-top:1px solid var(--line);padding-top:18px}
@media (max-width:640px){.wrap{padding:24px 16px 60px}h1{font-size:30px}h2{font-size:23px;margin-top:44px}header.top{flex-direction:column}.meta{text-align:left}
.play-meta,.play .ev,.prompt{margin-left:0}.serp,.grid2,.keys{grid-template-columns:1fr}}
"""

JS = """
document.querySelectorAll('.copy').forEach(b=>b.addEventListener('click',async()=>{
 const t=b.parentElement.querySelector('pre').innerText;
 try{await navigator.clipboard.writeText(t);}catch(e){const r=document.createRange();r.selectNode(b.parentElement.querySelector('pre'));getSelection().removeAllRanges();getSelection().addRange(r);document.execCommand('copy');}
 const o=b.textContent;b.textContent='Скопировано';setTimeout(()=>b.textContent=o,1600);}));
const tb=document.querySelector('.theme');
function setT(t){document.documentElement.setAttribute('data-theme',t);try{localStorage.setItem('rea-theme',t)}catch(e){}tb.textContent=t==='dark'?'Светлая тема':'Тёмная тема';}
let st=null;try{st=localStorage.getItem('rea-theme')}catch(e){}
const dark=matchMedia('(prefers-color-scheme: dark)').matches;
setT(st||(dark?'dark':'light'));
tb.addEventListener('click',()=>setT(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark'));
"""


def facts_html(facts):
    out = []
    for f in facts:
        tag = '<span class="tag seen">ВИДНО</span>' if f.get("tag", "").upper().startswith("В") and "ИД" in f.get("tag", "").upper() else '<span class="tag inf">ВЫВОД</span>'
        src = f' <a href="{E(f["src"])}" target="_blank" rel="noopener">источник</a>' if f.get("src") else ""
        out.append(f"<li>{tag}{E(f['text'])}{src}</li>")
    return '<ul class="facts">' + "".join(out) + "</ul>"


def main():
    run, fpath, out = sys.argv[1], sys.argv[2], sys.argv[3]
    F = load(fpath)
    sg = load(os.path.join(run, "serp_geo.json")) or {}
    vis = sg.get("visibility", {})
    parts = []
    A = parts.append

    A(f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
      f'<title>{E(F["title"])}</title>'
      '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
      '<link href="https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;600;700&family=Source+Serif+4:opsz,wght@8..60,600&display=swap" rel="stylesheet">'
      f'<style>{CSS}</style></head><body><div class="wrap">')
    A(f'<header class="top"><div><h1>{E(F["title"])}</h1><p class="lead">{E(F["lead"])}</p></div>'
      f'<div class="meta">Данные на {E(F["date"])}<br>{E(F.get("cost_line", ""))}<br><button class="theme" type="button">Тёмная тема</button></div></header>')
    A('<nav class="toc">' + "".join(f'<a href="#{i}">{t}</a>' for i, t in [
        ("main", "Главное"), ("table", "Сравнение"), ("serp", "Яндекс и Google"), ("ai", "Ответы ИИ"), ("ru", "Конкуренты в России"),
        ("west", "Западные аналоги"), ("plays", "10 приёмов"), ("skip", "Что не повторять"), ("plan", "План на 14 дней"), ("method", "Методика")]) + "</nav>")

    A('<h2 id="main">Главное</h2><ul class="keys">' + "".join(f"<li><b>{E(k['head'])}</b>{E(k['text'])}</li>" for k in F["key_points"]) + "</ul>")

    # сравнительная таблица
    A('<h2 id="table">Сравнение российских конкурентов</h2><p class="sub">Собрано скриптами: выручка и штат по данным ФНС (checko.ru, 2025 год), сайт, счётчики и пиксели по коду страниц, '
      f'позиции в топ-10 по {len(sg.get("yandex", {}))} запросам категории в Яндексе (Москва) и Google (Россия), объявления Директа, ответы ассистентов на вопросы покупателя ({E(ai_engines(sg))}), Telegram. '
      f'Выдача и ответы сняты {"в браузере" if sg.get("mode") == "browser" else "через treg"}.</p>')
    A('<div class="tablewrap"><table><thead><tr><th>Компания</th><th>Выручка 2025</th><th>Рост</th><th>Штат</th><th>Регистрация</th><th>Страниц в sitemap</th>'
      '<th>Яндекс топ-10</th><th>Google топ-10</th><th>Директ</th><th>Ответы ИИ</th><th>llms.txt</th><th>ИИ-роботы</th><th>Метрика, VK, Директ</th><th>Telegram</th></tr></thead><tbody>')
    for c in F["competitors_ru"]:
        d = load(os.path.join(run, c["key"], "free.json"))
        if not d: continue
        s = d["site"]; v = visibility(sg, c["domain"], c.get("aliases", [c["name"]]))
        rev, gr = money_line(d.get("legal"))
        st = s["stack"]["detected"]
        stack3 = ", ".join(x for x, k in [("Метрика", "Яндекс Метрика"), ("пиксель VK", "Пиксель VK (VK Реклама)"), ("цели Директа", "Яндекс Директ (цели, конверсии)")] if k in st) or "–"
        blocked = [k for k, val in s["geo"]["ai_bots_in_robots"].items() if val == "disallow"]
        tgs = tg_stats(d.get("telegram"))
        ya = [r for q, r in v.get("yandex", [])]; go = [r for q, r in v.get("google", [])]
        A(f'<tr><td class="co">{E(c["name"])}</td><td class="num">{E(rev)}</td><td class="num">{E(gr or "–")}</td><td class="num">{E(staff(d.get("legal")))}</td>'
          f'<td class="num">{E(regdate(d.get("legal")))}</td><td class="num">{s["url_count"]}</td><td class="num">{rank_cell(ya)}</td><td class="num">{rank_cell(go)}</td>'
          f'<td class="num">{"есть" if c.get("direct_seen") else "не видно"}</td>'
          f'<td>{E(ai_cell(v["ai"]))}</td>'
          f'<td>{"<span class=yes>есть</span>" if s["geo"]["llms_txt"] else "<span class=no>нет</span>"}</td>'
          f'<td>{"закрыты: " + E(", ".join(blocked[:3])) + ("…" if len(blocked) > 3 else "") if blocked else "открыты"}</td>'
          f'<td>{E(stack3)}</td><td class="num">{E(f"{subs_ru(tgs[0])} подп., медиана {tgs[1]}") if tgs else "–"}</td></tr>')
    A("</tbody></table></div>")
    if F.get("table_note"): A(f'<p class="sub" style="margin-top:10px">{E(F["table_note"])}</p>')

    # выдача
    names = {c["domain"]: c["name"] for c in F["competitors_ru"]}
    # Яндекс не снят (капча, пропуск) – показываем Google, чтобы раздел не был пустым
    serp_src = sg.get("yandex") or {q: {"organic": rows, "ads": None} for q, rows in sg.get("google", {}).items()}
    eng = "Яндекса (Москва)" if sg.get("yandex") else "Google (Россия): Яндекс в этом прогоне не снят"
    A(f'<h2 id="serp">Кто занимает выдачу</h2><p class="sub">Топ-10 {eng}, по каждому запросу. Подсвечены конкуренты из разбора.</p><div class="serp">')
    for q, r in serp_src.items():
        lis = []
        for x in r["organic"][:10]:
            h = x["host"]; hit = next((n for dmn, n in names.items() if h.endswith(dmn)), None)
            label = "реклама Яндекса (yabs)" if h.startswith("yabs.") else h
            lis.append(f'<li>{"<mark>" + E(label) + "</mark>" if hit else E(label)} <span class="no">{E((x["title"] or "")[:70])}</span></li>')
        ads = f'<div class="ads">Объявлений Директа: {len(r["ads"])}</div>' if r.get("ads") is not None else ""
        A(f'<div class="card"><h3>«{E(q)}»</h3><ol>{"".join(lis)}</ol>{ads}</div>')
    A("</div>")
    if F.get("serp_notes"): A('<div class="card" style="margin-top:14px"><ul class="plain">' + "".join(f"<li>{E(x)}</li>" for x in F["serp_notes"]) + "</ul></div>")

    A('<h2 id="ai">Ответы нейросетей</h2>')
    A('<div class="card">' + facts_html(F["ai_facts"]) + "</div>")

    A('<h2 id="ru">Конкуренты в России</h2><div class="grid2">')
    for c in F["competitors_ru"]:
        A(f'<div class="card"><div class="co-head"><h3>{E(c["name"])}</h3><a href="https://{E(c["domain"])}" target="_blank" rel="noopener">{E(c["domain"])}</a></div>'
          f'<p class="engine">{E(c["engine"])}</p>{facts_html(c["facts"])}</div>')
    A("</div>")

    A('<h2 id="west">Западные аналоги</h2><p class="sub">Из разбора оригинальным скиллом rea-growth (treg) 12.11.2026: Google и реклама в США.</p>')
    A('<div class="tablewrap"><table><thead><tr>' + "".join(f"<th>{E(h)}</th>" for h in F["western_table"]["head"]) + "</tr></thead><tbody>")
    for row in F["western_table"]["rows"]:
        A("<tr>" + "".join(f'<td class="{"co" if i == 0 else ""}">{E(x)}</td>' for i, x in enumerate(row)) + "</tr>")
    A('</tbody></table></div><div class="grid2" style="margin-top:14px">')
    for c in F["western"]:
        A(f'<div class="card"><div class="co-head"><h3>{E(c["name"])}</h3><a href="https://{E(c["domain"])}" target="_blank" rel="noopener">{E(c["domain"])}</a></div>'
          f'<p class="engine">{E(c["engine"])}</p>{facts_html(c["facts"])}</div>')
    A("</div>")

    A(f'<h2 id="plays">10 приёмов для {E(F["for_company"])}</h2><p class="sub">Порядок: сила доказательства, связь с ростом конкурента, подходит ли стадии. Промпт можно скопировать и отдать своему агенту.</p>')
    for i, p in enumerate(F["plays"], 1):
        ev = "".join(f'<li>{facts_html([e])[len("<ul class=\"facts\"><li>"):-len("</li></ul>")]}</li>' for e in p["evidence"])
        A(f'<div class="play"><div class="play-h"><div class="play-n">{i}</div><h3>{E(p["title"])}</h3></div>'
          f'<div class="play-meta"><span>Канал: <b>{E(p["channel"])}</b></span><span>Усилия: <b>{E(p["effort"])}</b></span>'
          f'<span>Первый результат: <b>{E(p["first_result"])}</b></span><span>Метрика: <b>{E(p["metric"])}</b></span></div>'
          f'<ul class="ev">{ev}</ul><div class="prompt"><button class="copy" type="button">Скопировать промпт</button><pre>{E(p["prompt"])}</pre></div></div>')

    A('<h2 id="skip">Что не повторять</h2><div class="card"><ul class="plain">' + "".join(f"<li><b>{E(s['head'])}.</b> {E(s['text'])}</li>" for s in F["skip"]) + "</ul></div>")
    A('<h2 id="plan">План на 14 дней</h2><div class="days">' + "".join(f'<div class="card"><h3>{E(d["days"])}</h3><p style="margin:0">{E(d["text"])}</p></div>' for d in F["plan14"]) + "</div>")
    A('<h2 id="method">Методика и ограничения</h2><div class="card"><ul class="plain">' + "".join(f"<li>{E(m)}</li>" for m in F["method"]) + "</ul></div>")
    A(f'<footer>{E(F.get("footer", ""))}</footer></div><script>{JS}</script></body></html>')
    open(out, "w", encoding="utf-8").write("".join(parts))
    print("готово:", out, round(os.path.getsize(out) / 1024), "КБ")


if __name__ == "__main__":
    main()
