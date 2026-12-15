"""Поиск и ответы ИИ по категории: кто виден в Яндексе, Google (Россия) и в ответах ассистентов.

Запуск:  python -I serp_geo.py <run_dir> <config.json>

config.json:
{
  "queries":      ["ии секретарь для совещаний", ...],      # 3-8 коммерческих запросов категории
  "ai_questions": ["Какой сервис лучше всего ведёт протоколы совещаний на русском?", ...],  # 2-4 вопроса покупателя
  "brands":       {"timelist.ru": ["Таймлист", "Timelist"], ...},  # домен → как бренд пишут в тексте
  "yandex": true, "google": true, "ai_mode": true, "chatgpt": true, "perplexity": false, "tg_mentions": true
}

Цены (treg, 11.2026): Яндекс (SerpApi) $0.015 за запрос; Google и ИИ-ответ Google ~$0.00015; ChatGPT (cloro, страна KZ: RU отклоняется) $0.0028;
Perplexity $0.01. Нет токена treg → шаг пропускается с пометкой «недоступно».
"""
import json, os, re, sys, urllib.parse
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from treg_call import Treg, BudgetExceeded

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def host(u):
    h = urllib.parse.urlparse(u or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def main():
    run_dir, cfg_path = sys.argv[1], sys.argv[2]
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    t = Treg(run_dir)
    out = {"yandex": {}, "google": {}, "ai_mode": {}, "chatgpt": {}, "perplexity": {}, "tg_mentions": {}, "skipped": []}

    def safe(name, fn):
        try:
            return fn()
        except BudgetExceeded as e:
            out["skipped"].append(f"{name}: {e}")
            return None

    for q in cfg["queries"]:
        if cfg.get("yandex", True):
            r = safe("yandex " + q, lambda: t.call("serpapi.x.yandex-search", query={"engine": "yandex", "text": q, "lang": "ru", "yandex_domain": "yandex.ru", "lr": "213"}, est=0.015))
            if r:
                d = r["data"]
                out["yandex"][q] = {"organic": [{"pos": x.get("position"), "title": x.get("title"), "link": x.get("link"), "host": host(x.get("link"))} for x in d.get("organic_results", [])],
                                     "ads": [{"title": x.get("title"), "link": x.get("link"), "host": host(x.get("link") or x.get("displayed_link"))} for x in (d.get("ads_results") or d.get("ads") or [])],
                                     "other_blocks": [k for k in d.keys() if k not in ("search_metadata", "search_parameters", "search_information", "organic_results", "pagination", "serpapi_pagination")]}
        if cfg.get("google", True):
            r = safe("google " + q, lambda: t.call("treg.google.serp.organic", body={"q": q, "country": "ru", "language": "ru", "limit": 10}, max_cost="0.003", est=0.002))
            if r:
                d = r["data"]
                rows = d.get("output", d).get("results") if isinstance(d.get("output", d), dict) else None
                rows = rows or d.get("results") or d.get("organic_results") or []
                out["google"][q] = [{"pos": x.get("position") or x.get("rank") or i + 1, "title": x.get("title"), "link": x.get("link") or x.get("url"), "host": host(x.get("link") or x.get("url"))} for i, x in enumerate(rows[:10])]

    for q in cfg.get("ai_questions", []):
        if cfg.get("ai_mode", True):
            r = safe("ai_mode " + q, lambda: t.call("crawl4ai.google.serp.ai_mode", query={"q": q, "deep": "0", "gl": "ru", "hl": "ru"}, est=0.002))
            if r: out["ai_mode"][q] = r["data"]
        if cfg.get("chatgpt", True):
            r = safe("chatgpt " + q, lambda: t.call("cloro.ai-search.chatgpt.scrape", body={"prompt": q, "country": "KZ", "include": {"markdown": True}}, est=0.003))
            if r: out["chatgpt"][q] = r["data"]
        if cfg.get("perplexity", False):
            r = safe("perplexity " + q, lambda: t.call("perplexity.web.answer.fast", body={"preset": "fast", "input": q + " Ответь по-русски, назови конкретные сервисы и источники.", "max_steps": 1, "max_output_tokens": 500}, est=0.012))
            if r: out["perplexity"][q] = r["data"]

    if cfg.get("tg_mentions", True):
        for dom in cfg["brands"]:
            # limit 10 и потолок цены: на 12.11.2026 запрос с limit 20 ушёл к дорогому поставщику ($0.031 вместо $0.0002)
            r = safe("tg " + dom, lambda: t.call("treg.google.serp.organic", body={"q": f'site:t.me "{dom}"', "country": "ru", "language": "ru", "limit": 10}, max_cost="0.003", est=0.002))
            if r:
                d = r["data"]; rows = (d.get("output") or {}).get("results") or d.get("results") or []
                out["tg_mentions"][dom] = [{"title": x.get("title"), "link": x.get("link") or x.get("url"), "snippet": (x.get("snippet") or x.get("description") or "")[:300]} for x in rows]

    # видимость
    vis = {}
    for dom, names in cfg["brands"].items():
        rx = re.compile("|".join(re.escape(n) for n in names + [dom]), re.I)
        def ranks(engine):
            res = []
            for q, rows in out[engine].items():
                rows = rows["organic"] if engine == "yandex" else rows
                p = [x["pos"] for x in rows if x["host"].endswith(dom)]
                res.append((q, min(p) if p else None))
            return res
        def ai_text(engine):
            hits = []
            for q, d in out[engine].items():
                s = json.dumps(d, ensure_ascii=False)
                m = rx.search(s)
                hits.append((q, bool(m)))
            return hits
        vis[dom] = {"yandex": ranks("yandex"), "google": ranks("google"),
                    "yandex_ads": sum(1 for q, d in out["yandex"].items() for a in d["ads"] if a["host"].endswith(dom)),
                    "ai_mode": ai_text("ai_mode"), "chatgpt": ai_text("chatgpt"), "perplexity": ai_text("perplexity"),
                    "tg_mentions": len(out["tg_mentions"].get(dom, []))}
    # кто ещё занимает выдачу (агрегаторы, подборки)
    other = defaultdict(int)
    for q, d in out["yandex"].items():
        for x in d["organic"][:10]: other[x["host"]] += 1
    for q, rows in out["google"].items():
        for x in rows[:10]: other[x["host"]] += 1
    out["visibility"] = vis
    out["top_hosts"] = sorted(other.items(), key=lambda kv: -kv[1])[:40]
    out["spent_usd"] = round(t.spent(), 4)
    json.dump(out, open(os.path.join(run_dir, "serp_geo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("потрачено $%.4f; пропущено: %s" % (t.spent(), out["skipped"] or "ничего"))
    for dom, v in vis.items():
        print(dom, "Я:", [r for q, r in v["yandex"]], "G:", [r for q, r in v["google"]], "Директ:", v["yandex_ads"],
              "ИИ-Google:", sum(h for q, h in v["ai_mode"]), "ChatGPT:", sum(h for q, h in v["chatgpt"]), "TG:", v["tg_mentions"])
    print("чаще всего в выдаче:", out["top_hosts"][:20])


if __name__ == "__main__":
    main()
