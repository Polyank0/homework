#!/bin/sh
# По одному примеру на каждую ошибку.
cd "$(dirname "$0")/.." || exit 1
for file in examples/errors/*.conf; do
    echo "===== $file"
    python3 -m src.main -o output/error.xml < "$file"
done
