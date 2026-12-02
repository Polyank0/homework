#!/bin/sh
# Примеры конфигураций: текст и полученный XML.
cd "$(dirname "$0")/.." || exit 1
for file in examples/*.conf; do
    name=$(basename "$file" .conf)
    echo "===== $file"
    cat "$file"
    python3 -m src.main -o "output/$name.xml" < "$file"
    cat "output/$name.xml"
done
