"""Вызов инструментов treg напрямую по HTTP, без установки CLI, с журналом расходов и потолком бюджета.

Токен: переменная TREG_TOKEN или файл из TREG_TOKEN_FILE (по умолчанию ~/.treg-token). Токен не печатается.
Журнал: <run_dir>/costs.csv. Потолок: REA_BUDGET_USD (по умолчанию 1.00) на весь прогон.

Как модуль:  from treg_call import Treg;  t = Treg(run_dir);  data = t.call("serpapi.x.yandex-search", query={...})
Из консоли:  python -I treg_call.py <run_dir> <tool_id> [json_body] [--get k=v ...]
"""
import json, os, sys, time, urllib.request, urllib.error, urllib.parse


class BudgetExceeded(Exception):
    pass


class Treg:
    def __init__(self, run_dir, budget=None):
        tok = os.environ.get("TREG_TOKEN")
        if not tok:
            f = os.path.expanduser(os.environ.get("TREG_TOKEN_FILE", "~/.treg-token"))
            tok = open(f, encoding="utf-8").read().strip() if os.path.exists(f) else None
        if not tok:
            raise SystemExit("Нет токена treg: задайте TREG_TOKEN или положите ключ в ~/.treg-token")
        self.tok = tok
        self.run_dir = run_dir
        os.makedirs(run_dir, exist_ok=True)
        self.log = os.path.join(run_dir, "costs.csv")
        self.budget = float(budget or os.environ.get("REA_BUDGET_USD", "1.00"))

    def spent(self):
        if not os.path.exists(self.log):
            return 0.0
        rows = open(self.log, encoding="utf-8").read().splitlines()[1:]
        return sum(int(r.split(",")[2]) for r in rows if r) / 1e6

    def balance(self):
        r = urllib.request.urlopen(urllib.request.Request("https://treg.to/billing", headers={"X-Treg-Token": self.tok}), timeout=30)
        return json.loads(r.read())["balance_usd"]

    def call(self, tool, body=None, query=None, prefer=None, max_cost="0.25", est=0.02):
        if self.spent() + est > self.budget:
            raise BudgetExceeded(f"потолок ${self.budget:.2f}: потрачено ${self.spent():.4f}")
        url = "https://treg.to/call/" + tool
        if query:
            url += "?" + urllib.parse.urlencode(query)
        h = {"X-Treg-Token": self.tok, "X-Treg-Route-Max-Cost": max_cost, "Content-Type": "application/json"}
        if prefer:
            h["X-Treg-Route-Prefer"] = prefer
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, headers=h, method="POST" if data else "GET")
        try:
            r = urllib.request.urlopen(req, timeout=180)
            status, hd, raw = r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            status, hd, raw = e.code, e.headers, e.read()
        cost = int(hd.get("X-Treg-Cost-Micro") or 0)
        new = not os.path.exists(self.log)
        with open(self.log, "a", encoding="utf-8") as f:
            if new:
                f.write("ts,tool,cost_micro,status,call_id\n")
            f.write(f"{int(time.time())},{tool},{cost},{status},{hd.get('X-Treg-Call-Id', '')}\n")
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {"raw": raw[:2000].decode("utf-8", "replace")}
        return {"status": status, "cost_usd": cost / 1e6, "data": payload, "upstream_failed": bool(hd.get("X-Treg-Upstream-Failed"))}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    run_dir, tool = a[0], a[1]
    body, q = None, {}
    i = 2
    while i < len(a):
        if a[i] == "--get":
            k, v = a[i + 1].split("=", 1); q[k] = v; i += 2
        else:
            body = json.loads(a[i]); i += 1
    r = Treg(run_dir).call(tool, body=body, query=q or None)
    print(json.dumps({"status": r["status"], "cost_usd": r["cost_usd"]}), json.dumps(r["data"], ensure_ascii=False)[:1500])
