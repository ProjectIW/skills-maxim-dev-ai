# ruff: noqa: E501  (реестр – данные с длинными строками-пояснениями)
"""Реестр находок аудита безопасности [ПРОДУКТ] (аудит [ДАТА], версия [ВЕРСИЯ]).

Показывается в системе мониторинга через закрытый отчёт
/api/v1/admin/security-report (ключ в заголовке, не в адресе).

ПРАВИЛО: исправил находку – в том же коммите поменяй status и version.
Иначе реестр начинает врать через неделю. Находки других аудитов того же
продукта (аудит готовности, внешний отчёт) тоже записываются сюда.

Статусы: fixed – закрыта; partial – частично (в note – что осталось);
accepted – оставлена решением владельца (в note – дата и решение);
not_confirmed – проверка показала, что в продукте её нет; open – открыта.

Адресов серверов, имён людей и секретов в реестре нет: он уходит в мониторинг.
"""

from __future__ import annotations

from collections import Counter

AUDIT = {"date": "[ГГГГ-ММ-ДД]", "version": "[ВЕРСИЯ]", "report": "[ФАЙЛ ОТЧЁТА] (внутренний)"}

STATUS_TITLES = {
    "fixed": "Закрыта",
    "partial": "Частично",
    "accepted": "Оставлена решением владельца",
    "not_confirmed": "Не подтвердилась",
    "open": "Открыта",
}

FINDINGS: list[dict[str, str]] = [
    dict(id="S-01", severity="medium", status="fixed", version="[ВЕРСИЯ ЗАКРЫТИЯ]",
         title="Межсайтовая отправка заявок",
         evidence="до: стенд, T3b – POST без Content-Type 201; после: 403",
         note="Заявка только в JSON и только со своего сайта (Origin, Sec-Fetch-Site)."),
    dict(id="S-02", severity="medium", status="open",
         title="Открытые наружу сервисы соседних проектов на том же сервере",
         evidence="снаружи соединение с портами устанавливается",
         note="Вне рамок аудита; решение владельца и владельцев проектов."),
    dict(id="S-08", severity="low", status="partial", version="[ВЕРСИЯ]",
         title="Нет Content-Security-Policy",
         evidence="curl -I https://[ДОМЕН]/",
         note="Report-Only и приём отчётов; осталось: через неделю сделать строгой."),
    dict(id="NC-1", severity="medium", status="not_confirmed",
         title="Подмена адреса посетителя через X-Forwarded-For снаружи",
         evidence="прод: внешний прокси перезаписывает заголовок",
         note="Остаётся зависимость от настройки внешнего прокси."),
]


def security_report() -> dict:
    counts = Counter(f["status"] for f in FINDINGS)
    return {
        "audit": AUDIT,
        "summary": {"open_findings": counts.get("open", 0) + counts.get("partial", 0)},
        "findings": {"items": FINDINGS, "counts": dict(counts), "statuses": STATUS_TITLES},
    }


# Тест, который стоит положить рядом (pytest):
#
# def test_findings_registry() -> None:
#     ids = [f["id"] for f in FINDINGS]
#     assert len(ids) == len(set(ids))
#     for f in FINDINGS:
#         assert f["status"] in STATUS_TITLES
#         assert f["severity"] in {"critical", "high", "medium", "low"}
#         if f["status"] in ("fixed", "partial"):
#             assert f.get("version"), f["id"]
#     counts = security_report()["findings"]["counts"]
#     assert security_report()["summary"]["open_findings"] == counts.get("open", 0) + counts.get("partial", 0)
