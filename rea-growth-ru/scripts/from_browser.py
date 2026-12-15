"""Браузерный режим (без treg): из снятого в браузере собирает serp_geo.json того же вида, что и serp_geo.py.

Запуск:  python -I from_browser.py <run_dir> <config.json> <captures.json>

captures.json пишет агент по ходу работы в браузере (процедура и готовые сниппеты – references/browser-mode.md):
{
  "yandex": {"<запрос>": {"organic": [{"pos": 1, "title": "...", "link": "https://..."}], "ads": [{"title": "...", "host": "..."}], "captcha": false}},
  "google": {"<запрос>": [{"pos": 1, "title": "...", "link": "https://..."}]},
  "assistants": {"alice": {"<вопрос>": "текст ответа ..."}, "neuro": {...}, "chatgpt": {...}, "gigachat": {...}},
  "tg_mentions": {"<домен>": [{"title": "...", "link": "https://t.me/..."}]},
  "notes": ["капча Яндекса на 3-м запросе – прошёл пользователь", ...]
}
Если в одном источнике разные запросы, чем в config, – берётся то, что снято.
"""
import json, os, re, sys, urllib.parse
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ENGINE_NAMES = {"alice": "Алиса", "neuro": "Нейро", "chatgpt": "ChatGPT", "gigachat": "GigaChat", "perplexity": "Perplexity", "ai_mode": "ИИ-ответ Google"}


def host(u):
    h = urllib.parse.urlparse(u or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def main():
    run_dir, cfg_path, cap_path = sys.argv[1:4]
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    cap = json.load(open(cap_path, encoding="utf-8"))
    out = {"mode": "browser", "yandex": {}, "google": {}, "assistants": {}, "tg_mentions": cap.get("tg_mentions", {}),
           "skipped": [], "notes": cap.get("notes", [])}
    for q, d in cap.get("yandex", {}).items():
        if d.get("captcha") and not d.get("organic"):
            out["skipped"].append(f"Яндекс «{q}»: капча, пользователь не прошёл"); continue
        out["yandex"][q] = {"organic": [dict(x, host=x.get("host") or host(x.get("link"))) for x in d.get("organic", [])],
                            "ads": [dict(a, host=a.get("host") or host(a.get("link"))) for a in d.get("ads", [])], "other_blocks": d.get("blocks", [])}
    for q, rows in cap.get("google", {}).items():
        out["google"][q] = [dict(x, host=x.get("host") or host(x.get("link")) or (x.get("site") or "").lower()) for x in rows]
    out["assistants"] = {eng: {q: {"answer": a} if isinstance(a, str) else a for q, a in qa.items()} for eng, qa in cap.get("assistants", {}).items()}

    vis = {}
    for dom, names in cfg["brands"].items():
        rx = re.compile("|".join(re.escape(n) for n in names + [dom]), re.I)
        def ranks(rows_by_q, yandex=False):
            res = []
            for q, rows in rows_by_q.items():
                rows = rows["organic"] if yandex else rows
                p = [x["pos"] for x in rows if (x.get("host") or "").endswith(dom)]
                res.append((q, min(p) if p else None))
            return res
        vis[dom] = {"yandex": ranks(out["yandex"], True), "google": ranks(out["google"]),
                    "yandex_ads": sum(1 for d in out["yandex"].values() for a in d["ads"] if rx.search((a.get("title") or "") + " " + (a.get("host") or ""))),
                    "assistants": {eng: [(q, bool(rx.search(json.dumps(v, ensure_ascii=False)))) for q, v in qa.items()] for eng, qa in out["assistants"].items()},
                    "tg_mentions": len(out["tg_mentions"].get(dom, []))}
    other = defaultdict(int)
    for d in out["yandex"].values():
        for x in d["organic"][:10]: other[x["host"]] += 1
    for rows in out["google"].values():
        for x in rows[:10]: other[x["host"]] += 1
    out["visibility"] = vis
    out["top_hosts"] = sorted(other.items(), key=lambda kv: -kv[1])[:40]
    out["spent_usd"] = 0
    json.dump(out, open(os.path.join(run_dir, "serp_geo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("браузерный режим: Яндекс", len(out["yandex"]), "запросов, Google", len(out["google"]),
          "| ассистенты:", {ENGINE_NAMES.get(k, k): len(v) for k, v in out["assistants"].items()}, "| пропущено:", out["skipped"] or "ничего")
    for dom, v in vis.items():
        print(dom, "Я:", [r for q, r in v["yandex"]], "G:", [r for q, r in v["google"]], "Директ:", v["yandex_ads"],
              "ИИ:", {ENGINE_NAMES.get(e, e): sum(h for q, h in hits) for e, hits in v["assistants"].items()})


if __name__ == "__main__":
    main()
