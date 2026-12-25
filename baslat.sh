#!/bin/sh
# macOS ve Linux başlatıcısı
cd "$(dirname "$0")" || exit 1
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
  echo "Python 3.8 veya üstü gerekli: https://www.python.org/downloads/"
  exit 1
fi
exec python3 sunucu.py
