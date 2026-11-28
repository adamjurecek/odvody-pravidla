#!/usr/bin/env python3
"""Kontrola souborů rules-YYYY.json před zveřejněním.

Ověří, že soubor je platný JSON, rok odpovídá názvu, každá hodnota s `source`
odkazuje na existující zdroj, vedle leží podpis `.sig` a že se při změně obsahu
zvýšila `version` (aplikace jinak změnu ignoruje). Samotný podpis ověří
`swift scripts/sign.swift verify` (jen na Macu) a aplikace.

Použití: python3 scripts/check.py [git-ref pro porovnání verzí, výchozí HEAD]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^rules-(\d{4})\.json$")
# Stejné jako RuleSource.trustedHostSuffixes a meze v aplikaci (RulesValidation.swift).
TRUSTED_HOSTS = ["gov.cz", "cssz.cz", "mfcr.cz", "financnisprava.cz", "mpsv.cz", "psp.cz", "zakonyprolidi.cz",
                 "vzp.cz", "vozp.cz", "cpzp.cz", "ozp.cz", "zpskoda.cz", "zpmvcr.cz", "rbp-zp.cz", "szpcr.cz", "kancelarzp.cz"]


def source_refs(node, path="$"):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "source" and isinstance(value, str):
                yield path, value
            elif key != "sources":
                yield from source_refs(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from source_refs(value, f"{path}[{index}]")


def previous(ref, name):
    try:
        text = subprocess.run(["git", "show", f"{ref}:{name}"], cwd=ROOT, check=True,
                              capture_output=True, text=True).stdout
    except subprocess.CalledProcessError:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def check(path, ref):
    errors = []
    year = int(NAME.match(path.name).group(1))
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        return [f"neplatný JSON: {error}"]

    if doc.get("year") != year:
        errors.append(f"year je {doc.get('year')!r}, název souboru říká {year}")
    version = doc.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        errors.append(f"version musí být celé číslo od 1, je {version!r}")

    ids = [s.get("id") for s in doc.get("sources", []) if isinstance(s, dict)]
    if len(ids) != len(set(ids)):
        errors.append("duplicitní id ve sources")
    for where, ref_id in source_refs(doc):
        if ref_id not in ids:
            errors.append(f"{where}: zdroj {ref_id!r} není v sources")
    for source in doc.get("sources", []):
        url = source.get("url") or ""
        if url:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower()
            if parsed.scheme != "https" or not any(host == h or host.endswith("." + h) for h in TRUSTED_HOSTS):
                errors.append(f"zdroj {source.get('id')!r}: URL musí být https na doméně úřadu nebo pojišťovny")

    sig = path.with_name(path.name + ".sig")
    if not sig.exists():
        errors.append("chybí podpis .sig (spusť swift scripts/sign.swift)")
    else:
        import base64, binascii
        try:
            if len(base64.b64decode(sig.read_text().strip(), validate=True)) != 64:
                errors.append("podpis .sig nemá 64 bajtů")
        except (binascii.Error, ValueError):
            errors.append("podpis .sig není Base64")

    old = previous(ref, path.name)
    if old is not None and old != doc and isinstance(version, int):
        old_version = old.get("version")
        if isinstance(old_version, int) and version <= old_version:
            errors.append(f"obsah se změnil, ale version {version} není vyšší než {old_version}")
    return errors


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
    files = sorted(p for p in ROOT.iterdir() if NAME.match(p.name))
    stray = sorted(p.name for p in ROOT.glob("rules*.json") if not NAME.match(p.name))
    failed = False
    for name in stray:
        print(f"{name}: název musí být rules-YYYY.json")
        failed = True
    for path in files:
        errors = check(path, ref)
        print(f"{path.name}: {'OK' if not errors else 'CHYBA'}")
        for error in errors:
            print(f"  - {error}")
        failed |= bool(errors)
    if not files:
        print("Žádný soubor rules-YYYY.json.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
