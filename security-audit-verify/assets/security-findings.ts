/**
 * Реестр находок аудита безопасности [ПРОДУКТ] (аудит [ДАТА], сверка с кодом [ДАТА]).
 * Показывается в системе мониторинга через закрытый отчёт (ключ в заголовке, не в URL).
 *
 * ПРАВИЛО: исправил находку – в том же коммите поменяй status и version.
 * Иначе реестр начинает врать через неделю.
 *
 * Статусы:
 *   fixed         – закрыта;
 *   partial       – закрыта частично (в note – что осталось);
 *   accepted      – оставлена решением владельца (в note – дата и формулировка решения);
 *   not_confirmed – сверка показала, что в продукте её нет (в note – чем проверено);
 *   open          – открыта.
 */

export type FindingStatus = "fixed" | "partial" | "accepted" | "not_confirmed" | "open";
export type Severity = "critical" | "high" | "medium" | "low";

export type Finding = {
  /** id из исходного отчёта, например AUTH-2 */
  id: string;
  title: string;
  /** серьёзность по исходному отчёту */
  severity: Severity;
  /** серьёзность в контексте продукта после сверки, если отличается */
  contextSeverity?: Severity;
  status: FindingStatus;
  /** версия продукта, в которой закрыта */
  version?: string;
  /** доказательство: файл:строка, опыт на стенде, команда проверки */
  evidence: string;
  note: string;
};

export const FINDING_STATUS_TITLES: Record<FindingStatus, string> = {
  fixed: "Закрыта",
  partial: "Частично",
  accepted: "Оставлена решением владельца",
  not_confirmed: "Не подтвердилась",
  open: "Открыта",
};

export const FINDINGS: Finding[] = [
  // Пример заполнения (обобщённые типовые находки):
  {
    id: "FILE-2",
    title: "Тело запроса без предела на маршрутах без входа",
    severity: "medium",
    contextSeverity: "high",
    status: "fixed",
    version: "[X.Y.Z]",
    evidence: "стенд: POST 100 МБ на /api/auth/login – падение веба по памяти; после правки 413 от прокси",
    note: "Предел у прокси 2 МБ для обычных маршрутов, большие только загрузкам; второй предел в общем разборе тела.",
  },
  {
    id: "FILE-4",
    title: "ffmpeg читает локальные файлы через плейлист",
    severity: "medium",
    status: "not_confirmed",
    evidence: "опыт в изолированном контейнере на той же версии ffmpeg: HLS и concat из поддельных файлов чужой файл не прочитали",
    note: "Вернуться при обновлении ffmpeg.",
  },
  {
    id: "DATA-4",
    title: "Часть данных остаётся после удаления аккаунта",
    severity: "medium",
    status: "accepted",
    evidence: "[файл:строка]",
    note: "Решение владельца [ДАТА]: оставить как есть.",
  },
];

/** Сводка для отчёта: сколько находок в каждом статусе. */
export function findingsSummary(list: Finding[] = FINDINGS): Record<FindingStatus, number> {
  const out: Record<FindingStatus, number> = { fixed: 0, partial: 0, accepted: 0, not_confirmed: 0, open: 0 };
  for (const f of list) out[f.status]++;
  return out;
}
