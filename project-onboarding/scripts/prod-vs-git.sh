#!/usr/bin/env bash
# Сверка файлов прода с git по контрольным суммам.
# Запуск из клона (core.autocrlf=false, core.eol=lf):
#   SERVER=root@host KEY=~/.ssh/deploy PROD=/opt/app bash prod-vs-git.sh [ревизия]
# Ревизия по умолчанию – содержимое $PROD/.deployed_rev на сервере.
# Только читает: на сервер копируется один файл со списком сумм во /tmp.
set -euo pipefail

: "${SERVER:?укажи SERVER=user@host}"
: "${PROD:?укажи PROD=/путь/к/выкладке}"
KEY_OPT=()
[ -n "${KEY:-}" ] && KEY_OPT=(-i "$KEY")

if [ "$(git config core.autocrlf || echo unset)" = "true" ]; then
  echo "СТОП: core.autocrlf=true, суммы не совпадут. Выполни: git config core.autocrlf false && git config core.eol lf и пересоздай рабочее дерево." >&2
  exit 2
fi

REV="${1:-$(ssh "${KEY_OPT[@]}" "$SERVER" "cat $PROD/.deployed_rev" | tr -d '[:space:]')}"
echo "Ревизия для сверки: $REV"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Суммы берём из самой ревизии, а не из рабочего дерева: так не мешают локальные правки.
git archive --format=tar "$REV" | tar -x -C "$TMP"
( cd "$TMP" && find . -type f -print0 | sort -z | xargs -0 md5sum ) > "$TMP.md5"
TOTAL=$(wc -l < "$TMP.md5")

scp -q "${KEY_OPT[@]}" "$TMP.md5" "$SERVER:/tmp/prod-vs-git.md5"
# md5sum -c печатает только расхождения и отсутствующие файлы
DIFF=$(ssh "${KEY_OPT[@]}" "$SERVER" "cd $PROD && md5sum -c --quiet /tmp/prod-vs-git.md5 2>/dev/null; rm -f /tmp/prod-vs-git.md5" || true)
rm -f "$TMP.md5"

if [ -z "$DIFF" ]; then
  echo "Прод = git ($REV) по всем $TOTAL файлам."
else
  N=$(printf '%s\n' "$DIFF" | grep -c . || true)
  echo "Расхождений: $N из $TOTAL. Ожидаемые (выкладка их не копирует): .env.example, документы, tools/."
  printf '%s\n' "$DIFF" | head -50
fi
