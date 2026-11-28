#!/bin/zsh
# Podepíše a zkontroluje pravidla, pak je commitne a pushne (GitHub Pages je zveřejní).
# Použití: scripts/publish.sh "Pravidla 2027 verze 2: oficiální částky ČSSZ"
set -euo pipefail
cd "${0:A:h:h}"
MSG="${1:?Napiš popis změny v uvozovkách.}"
swift scripts/sign.swift
python3 scripts/check.py
git add rules-*.json rules-*.json.sig
git commit -m "$MSG"
git push
