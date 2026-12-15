"""Бесплатный сбор публичных сигналов о российской компании.

Запуск:  python -I collect_free.py <домен> <папка_вывода> [--brand "Название"] [--tg канал] [--inn ИНН]

Что собирает (всё без ключей и без входа):
  site      главная, robots.txt, sitemap (до 5 вложенных), llms.txt, ключевые страницы по ссылкам с главной
  stack     счётчики и пиксели по коду страниц (Метрика, пиксель VK, myTarget, Roistat, Calltouch, …)
  geo       готовность к ответам ИИ: llms.txt, ИИ-роботы в robots, типы schema.org, FAQ
  legal     ИНН с сайта и оферты → checko.ru: выручка, прибыль, сотрудники, дата регистрации (данные ФНС)
  hh        открытые вакансии на hh.ru (поиск по названию, фильтр по работодателю)
  telegram  последние ~60 постов канала с просмотрами (t.me/s/…)
  rutube    видео по названию бренда

Правила: только публичные страницы, без входа, без обхода капчи. Страница не открылась → «недоступно».
"""
import json, os, re, sys, time, html as H, urllib.request, urllib.parse, urllib.error, xml.etree.ElementTree as ET
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def fetch(url, timeout=25, retries=3):
    # 429: checko.ru отвечает так уже на 3–4 параллельных запроса – ждём Retry-After или 10/30/60 с
    for attempt in range(retries + 1):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ru,en;q=0.8"}), timeout=timeout)
            return r.status, r.geturl(), r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries:
                ra = e.headers.get("Retry-After")
                time.sleep(int(ra) if ra and ra.isdigit() and int(ra) < 120 else (10, 30, 60)[attempt])
                continue
            return e.code, url, ""
        except Exception:
            return 0, url, ""


def text_of(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def captcha(h):
    return bool(re.search(r"showcaptcha|smartcaptcha|cf-chl|captcha-form|Я не робот", h[:20000], re.I))


# ---------- сайт ----------
KEY_PAGES = {
    "pricing": r"price|pricing|tarif|tariff|stoimost|тариф|цен",
    "partners": r"partner|affiliat|referr|reseller|партн|agent",
    "compare": r"/vs[-/]|sravn|alternativ|analog|compare|сравн|аналог",
    "integrations": r"integrat|интеграц|bitrix|amocrm|1c",
    "security": r"secur|bezopas|152|personal|pdn",
    "legal": r"oferta|offer|requisit|rekvizit|policy|privacy|contacts?",
    "cases": r"case|keys|кейс|customers|clients|otzyv",
    "blog": r"/blog|/journal|/media|/articles|/resources",
}


def sitemap_urls(base, robots):
    maps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots) or [base + "/sitemap.xml"]
    seen, urls = set(), []
    queue = list(maps)
    while queue and len(seen) < 6:
        sm = queue.pop(0)
        if sm in seen: continue
        seen.add(sm)
        s, _, x = fetch(sm)
        if s != 200 or "<" not in x: continue
        try:
            root = ET.fromstring(x.encode("utf-8"))
        except ET.ParseError:
            continue
        for loc in root.iter():
            if loc.tag.endswith("loc") and loc.text:
                u = loc.text.strip()
                (queue if u.endswith(".xml") else urls).append(u)
    return urls, sorted(seen)


def families(urls):
    c = Counter()
    for u in urls:
        p = urllib.parse.urlparse(u).path.strip("/").split("/")
        c["/" + p[0] if p and p[0] else "/"] += 1
    return c.most_common(30)


STACK = {
    "Яндекс Метрика": r"mc\.yandex\.(ru|com)/(metrika|watch)|ym\(\d{5,}",
    "Пиксель VK (VK Реклама)": r"vk\.com/rtrg|top-fwz1\.mail\.ru|VK\.Retargeting|_tmr\.push|ads\.vk\.com",
    "Top@Mail.ru / myTarget": r"top\.mail\.ru|mytarget|_tmr",
    "Яндекс Директ (цели, конверсии)": r"yandex\.ru/clck|ym\([^)]*reachGoal|yclid|direct\.yandex",
    "Google Tag Manager": r"googletagmanager\.com",
    "Google Analytics": r"google-analytics\.com|gtag\(",
    "Roistat": r"roistat",
    "Calltouch": r"calltouch",
    "CoMagic / UIS": r"comagic|uiscom",
    "Callibri": r"callibri",
    "Jivo": r"jivosite|jivo\.chat|code\.jivo",
    "Carrot quest": r"carrotquest",
    "Битрикс24 (виджет/CRM-формы)": r"bitrix24|b24-|crm\.site",
    "amoCRM (формы)": r"amocrm|amoforms",
    "Tilda": r"tildacdn|tilda\.ws",
    "Next.js": r"__NEXT_DATA__|/_next/static",
    "Telegram-бот в воронке": r"t\.me/[A-Za-z0-9_]*bot\b",
    "Facebook Pixel": r"connect\.facebook\.net|fbq\(",
    "Партнёрский трекинг (ref/utm)": r"[?&](ref|partner|aff)=",
}


def stack_of(htmls):
    joined = "\n".join(htmls)
    out = {k: bool(re.search(v, joined, re.I)) for k, v in STACK.items()}
    ym = sorted(set(re.findall(r"ym\((\d{6,10})", joined)))
    return {"detected": [k for k, v in out.items() if v], "metrika_ids": ym}


AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "PerplexityBot", "Google-Extended", "YandexAdditional", "YandexGPT", "GigaBot", "CCBot"]


def geo_of(robots, home, llms_status, pages_html):
    joined = home + "\n".join(pages_html)
    types = sorted(set(re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"', joined)))
    return {
        "llms_txt": llms_status == 200,
        "ai_bots_in_robots": {b: ("disallow" if re.search(rf"(?is)user-agent:\s*{b}\s*\n(?:[^\n]*\n)*?\s*disallow:\s*/\s*\n", robots) else ("mentioned" if b.lower() in robots.lower() else "default")) for b in AI_BOTS},
        "schema_types": types,
        "has_faq_markup": "FAQPage" in types,
        "title": (re.search(r"(?is)<title>(.*?)</title>", home) or [None, ""])[1].strip()[:200] if home else "",
        "description": (re.search(r'(?is)<meta[^>]+name="description"[^>]+content="([^"]*)"', home) or [None, ""])[1][:300] if home else "",
    }


def handles_of(h):
    pat = r"https?://(?:www\.)?(t\.me|vk\.com|rutube\.ru|youtube\.com|vc\.ru|habr\.com|dzen\.ru|ok\.ru)/([A-Za-z0-9_@\-./]+)"
    out = {}
    for host, path in re.findall(pat, h):
        path = path.strip("/").split("?")[0]
        if not path or path.startswith(("js/", "share", "rtrg", "embed", "watch", "iframe")): continue
        out.setdefault(host, set()).add(path)
    return {k: sorted(v) for k, v in out.items()}


def site(domain, out):
    base = "https://" + domain
    s, final, home = fetch(base + "/")
    res = {"domain": domain, "home_status": s, "final_url": final, "captcha": captcha(home) if home else None}
    _, _, robots = fetch(base + "/robots.txt")
    ls, _, llms = fetch(base + "/llms.txt")
    urls, maps = sitemap_urls(base, robots)
    res["sitemaps"] = maps
    res["url_count"] = len(urls)
    res["families"] = families(urls)
    links = set(urllib.parse.urljoin(final, x) for x in re.findall(r'href="([^"#]+)"', home))
    links = {u for u in links if urllib.parse.urlparse(u).netloc.endswith(domain.split("/")[0])}
    pool = links | set(urls)
    picked = {}
    for kind, rx in KEY_PAGES.items():
        cand = sorted((u for u in pool if re.search(rx, urllib.parse.urlparse(u).path, re.I)), key=len)
        picked[kind] = cand[:4]
    res["key_urls"] = picked
    pages, pages_html = {}, []
    for kind in ["pricing", "partners", "compare", "legal", "security", "integrations", "cases"]:
        for u in picked[kind][:2 if kind in ("compare", "legal") else 1]:
            st, _, ph = fetch(u)
            if st == 200 and ph:
                pages_html.append(ph)
                pages[u] = {"kind": kind, "text": text_of(ph)[:6000]}
            time.sleep(0.3)
    res["home_text"] = text_of(home)[:6000]
    res["pages"] = pages
    res["prices_rub"] = sorted(set(re.findall(r"(\d[\d\s]{1,9})\s?(?:₽|руб)", res["home_text"] + " ".join(p["text"] for p in pages.values()))))[:40]
    res["stack"] = stack_of([home] + pages_html)
    res["geo"] = geo_of(robots, home, ls, pages_html)
    res["handles"] = handles_of(home + "".join(pages_html))
    inn = re.findall(r"ИНН[^0-9]{0,20}(\d{10}|\d{12})\b", home + " ".join(text_of(x) for x in pages_html))
    res["inn_found"] = sorted(set(inn))
    res["robots_txt"] = robots[:3000]
    res["llms_txt"] = llms[:3000] if ls == 200 else None
    return res


# ---------- checko (данные ФНС) ----------
def checko(inn):
    if len(inn) == 12:  # ИП: бухгалтерскую отчётность не сдаёт, выручки в ГИР БО нет
        s, u, h = fetch("https://checko.ru/search?query=" + inn)
        return {"inn": inn, "type": "ИП", "url": u if s == 200 else None,
                "name": text_of((re.search(r"(?is)<h1[^>]*>(.*?)</h1>", h) or [None, ""])[1])[:200] if s == 200 else None,
                "note": "ИП: бухгалтерская отчётность не публикуется, рост по выручке не виден"}
    s, u, h = fetch("https://checko.ru/search?query=" + inn)
    if s != 200 or "/company/" not in u:
        return {"inn": inn, "status": "не найдено", "url": u}
    t = text_of(h)
    def grab(k, n=160):
        i = t.find(k); return t[i:i + n] if i >= 0 else None
    name = (re.search(r"(?is)<h1[^>]*>(.*?)</h1>", h) or [None, ""])[1]
    fin = {}
    s2, _, h2 = fetch(u.split("?")[0] + "?extra=finances")
    t2 = text_of(h2) if s2 == 200 else ""
    for yr, val in re.findall(r"(20\d\d)\s*(?:год)?[^0-9]{0,40}?Выручка[^0-9]{0,20}([\d\s,]+\s*(?:млн|млрд|тыс)\.?\s*руб)", t2):
        fin.setdefault(yr, val.strip())
    return {
        "inn": inn, "url": u, "name": text_of(name)[:200],
        "revenue_line": grab("Выручка", 140), "profit_line": grab("Чистая прибыль", 120),
        "staff_line": grab("Среднесписочная численность", 120), "registered": grab("Дата регистрации", 60),
        "okved": grab("Вид деятельности", 120), "msp": grab("Категория субъекта МСП", 60),
        "revenue_by_year": fin,
    }


# ---------- hh.ru ----------
def hh(query, employer_rx):
    s, _, h = fetch("https://hh.ru/search/vacancy?text=" + urllib.parse.quote(query) + "&items_on_page=50")
    if s != 200:
        return {"status": s, "items": []}
    items = []
    for blk in h.split('data-qa="serp-item__title"')[1:]:
        title = re.search(r'serp-item__title-text"[^>]*>(.*?)</span>', blk, re.S)
        emp = re.search(r'vacancy-serp__vacancy-employer-text[^>]*>(.*?)</', blk, re.S)
        t = text_of(title.group(1)) if title else ""
        e = text_of(emp.group(1)) if emp else ""
        if e and re.search(employer_rx, e, re.I):
            items.append({"title": t, "employer": e})
    return {"status": s, "query": query, "matched": len(items), "items": items}


# ---------- Telegram ----------
def tg(channel, pages=3):
    posts, before, info = [], None, {}
    for _ in range(pages):
        s, _, h = fetch(f"https://t.me/s/{channel}" + (f"?before={before}" if before else ""))
        if s != 200 or "tgme_widget_message" not in h:
            break
        if not info:
            info = {k: v for v, k in re.findall(r'counter_value">([^<]+)</span>\s*<span class="counter_type">([^<]+)', h)}
            info["title"] = text_of((re.search(r'tgme_channel_info_header_title[^>]*>(.*?)</div>', h, re.S) or [None, ""])[1])
        for blk in h.split('class="tgme_widget_message_wrap')[1:]:
            pid = re.search(r'data-post="[^/"]+/(\d+)"', blk)
            if not pid: continue
            txt = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', blk, re.S)
            views = re.search(r'tgme_widget_message_views">([^<]+)<', blk)
            dt = re.search(r'datetime="([^"]+)"', blk)
            links = re.findall(r'href="(https?://[^"]+)"', txt.group(1)) if txt else []
            posts.append({
                "id": int(pid.group(1)), "date": dt.group(1)[:10] if dt else None,
                "views": views.group(1) if views else None,
                "text": text_of(txt.group(1))[:600] if txt else "",
                "has_photo": "tgme_widget_message_photo" in blk, "has_video": "tgme_widget_message_video" in blk,
                "links": links[:5], "is_ad": bool(re.search(r"erid|Реклама\.", txt.group(1) if txt else "")),
            })
        ids = [p["id"] for p in posts]
        if not ids: break
        nb = min(ids)
        if before == nb: break
        before = nb
        time.sleep(0.5)
    uniq = {p["id"]: p for p in posts}
    return {"channel": channel, "info": info, "posts": sorted(uniq.values(), key=lambda p: p["id"])}


def views_num(v):
    if not v: return 0
    v = v.replace(",", ".").upper()
    m = 1000 if v.endswith("K") else 1_000_000 if v.endswith("M") else 1
    try: return int(float(v.rstrip("KM")) * m)
    except ValueError: return 0


# ---------- RuTube ----------
def rutube(q):
    s, _, b = fetch("https://rutube.ru/api/search/video/?" + urllib.parse.urlencode({"query": q}))
    if s != 200: return {"status": s, "items": []}
    try: d = json.loads(b)
    except ValueError: return {"status": "bad json", "items": []}
    items = [{"title": x.get("title"), "views": x.get("hits"), "author": (x.get("author") or {}).get("name"),
              "date": (x.get("publication_ts") or "")[:10], "url": x.get("video_url")} for x in d.get("results", [])]
    # поиск RuTube нечёткий (по «Таймлист» отдаёт «Менталиста») – оставляем только видео с названием бренда
    rx = re.compile(re.escape(q), re.I)
    items = [x for x in items if rx.search((x["title"] or "") + " " + (x["author"] or ""))]
    return {"status": s, "items": sorted(items, key=lambda x: -(x["views"] or 0))[:15]}


def main():
    a = sys.argv[1:]
    if a and a[0] == "--legal-only":  # дозапрос checko в готовый free.json: --legal-only <папка> <ИНН>
        p = os.path.join(a[1], "free.json"); r = json.load(open(p, encoding="utf-8"))
        r["legal"] = [checko(a[2])]
        json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(a[1], (r["legal"][0].get("name") or r["legal"][0].get("status")), (r["legal"][0].get("revenue_line") or "")[:60])
        return
    domain, out = a[0], a[1]
    opt = {a[i][2:]: a[i + 1] for i in range(2, len(a) - 1) if a[i].startswith("--")}
    brand = opt.get("brand", domain.split(".")[0])
    os.makedirs(out, exist_ok=True)
    r = {"collected_at": time.strftime("%Y-%m-%d"), "brand": brand}
    r["site"] = site(domain, out)
    inns = [opt["inn"]] if opt.get("inn") else r["site"]["inn_found"][:2]
    r["legal"] = [checko(i) for i in inns]
    legal_names = [re.sub(r'(?i)^(ООО|АО|ПАО|ИП)\s*', "", (x.get("name") or "")).strip(' «»"') for x in r["legal"] if x.get("name")]
    emp_rx = "|".join(re.escape(n) for n in [brand] + [n for n in legal_names if len(n) > 3]) or re.escape(brand)
    r["hh"] = hh(brand, emp_rx)
    chans = [opt["tg"]] if opt.get("tg") else [h for h in r["site"]["handles"].get("t.me", []) if not h.lower().endswith("bot")][:2]
    r["telegram"] = [tg(c) for c in chans]
    for t in r["telegram"]:
        for p in t["posts"]: p["views_n"] = views_num(p["views"])
    r["rutube"] = rutube(brand)
    json.dump(r, open(os.path.join(out, "free.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    s = r["site"]
    print(f"{domain}: страниц в sitemap {s['url_count']}, ИНН {s['inn_found']}, счётчики {s['stack']['detected']}, "
          f"llms.txt {s['geo']['llms_txt']}, schema {s['geo']['schema_types'][:6]}, каналы {chans}, "
          f"постов {sum(len(t['posts']) for t in r['telegram'])}, вакансий {r['hh'].get('matched')}, rutube {len(r['rutube']['items'])}")


if __name__ == "__main__":
    main()
