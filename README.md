# Pravidla pro aplikaci Odvody OSVČ

Veřejné soubory `rules-YYYY.json`, které si aplikace stahuje přes GitHub Pages:

```
https://adamjurecek.github.io/odvody-pravidla/rules-YYYY.json
```

Aplikace má pravidla přibalená a funguje i bez internetu. Odsud si jen stáhne novější verzi, když se pravidla změní během roku nebo když vyjdou pravidla na další rok. Stahuje loňský, letošní a příští rok; chybějící soubor nevadí.

Aplikace staženou verzi použije, jen když:

- je to platný JSON a projde stejnou kontrolou jako přibalená pravidla (každá hodnota odkazuje na zdroj v `sources`),
- `year` odpovídá roku v názvu souboru,
- `version` je vyšší než verze, kterou už aplikace má.

Jinak zůstane u toho, co má.

## Jak vydat novou verzi

1. Uprav `rules-YYYY.json` a **zvyš `version`**. Nový rok začíná `version` 1.
2. U roku, který je přibalený v aplikaci, ulož stejný soubor i do repozitáře aplikace (`Packages/OdvodyCore/Sources/OdvodyCore/Resources/`) a pusť tam `scripts/test.sh`. Testy ověří, že aplikace soubor přijme.
3. Tady pusť `python3 scripts/check.py`, commitni a pushni do `main`. GitHub Pages soubor zveřejní do pár minut (s mezipamětí až 10 minut).
4. Chybnou verzi neopravuj snížením `version`. Vydej opravu s ještě vyšší `version`.

Kontrola `scripts/check.py` běží i v GitHub Actions při každém pushi. Ověří JSON, rok podle názvu, odkazy na zdroje, HTTPS u URL zdrojů a to, že se při změně obsahu zvýšila `version`.

## Upozornění

Částky a termíny vycházejí z uvedených zdrojů k datu ověření (`verifiedAt`, `checkedAt`). Hodnota `null` znamená, že zatím nebyla ověřena. Pravidla jsou pomůcka a nenahrazují daňového poradce.
