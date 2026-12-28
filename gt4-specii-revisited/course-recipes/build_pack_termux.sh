#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACK_NAME="AllWeatherTracksPack"
PACK_DIR="${SCRIPT_DIR}/${PACK_NAME}"

if [[ ! -d "${PACK_DIR}/courses" ]]; then
  echo "Error: folder ${PACK_DIR}/courses tidak ditemukan." >&2
  exit 1
fi

if ! command -v zip >/dev/null 2>&1; then
  if command -v pkg >/dev/null 2>&1; then
    echo "Menginstall paket 'zip' di Termux..."
    pkg install -y zip
  else
    echo "Error: perintah 'zip' tidak ditemukan. Install terlebih dahulu (mis. apt install zip)." >&2
    exit 1
  fi
fi

if [[ -d "${HOME}/storage/downloads" ]]; then
  OUT_ZIP="${HOME}/storage/downloads/${PACK_NAME}.zip"
else
  OUT_ZIP="${SCRIPT_DIR}/${PACK_NAME}.zip"
fi

rm -f "${OUT_ZIP}"
(cd "${SCRIPT_DIR}" && zip -r "${OUT_ZIP}" "${PACK_NAME}")

echo "BERES! File mod siap dipasang di: ${OUT_ZIP}"
