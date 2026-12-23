# SUED · Super Editor

SUED 0.1 ist ein Terminaleditor für UTF-8-Dateien. Die Python-API, die CLI
und der Editor führen dieselben Textaktionen aus. Voraussetzung ist Python
3.12 oder neuer.

## Installation und Start

Im Projektverzeichnis eine virtuelle Umgebung erstellen und aktivieren.

```sh
python -m venv .venv
source .venv/bin/activate
```

In Windows PowerShell zum Aktivieren `.venv\Scripts\Activate.ps1` verwenden.

```sh
python -m pip install -e .
sued edit notizen.txt
```

Ohne Argumente öffnet `sued` einen temporären Entwurf ohne Speicherziel.
Mit `edit` wird eine fehlende Datei beim ersten Speichern angelegt.

| Taste | Funktion |
| --- | --- |
| F2 | Aktionen auswählen, mit Pfeiltasten navigieren und mit Enter auf den gesamten Text anwenden |
| F5 | Plugin von der Festplatte neu laden |
| F6 | Plugin-Aktionen entfernen |
| Strg+S | Datei speichern |
| Strg+Q | Beenden, bei Änderungen erneut drücken zum Verwerfen |

## CLI

```sh
sued actions
sued action example.hello Sven
sued action text.upper "Guten Morgen"
printf 'SUED' | sued action text.lower
```

Ohne Textargument liest die CLI bis zum Ende der Standardeingabe.
Die Ausgabe enthält nur den transformierten Text. Jeder Aufruf läuft in
einem eigenen Prozess und greift auf keine offene Editorsitzung zu.

## Eigene Aktionen

Starte `sued --plugin sued/example.py edit notizen.txt`. Schreibe im Editor
deinen Namen und wähle mit F2 die Aktion `example.hello`. Ändere in einem
zweiten Editor den Gruß in [sued/example.py](sued/example.py), speichere
das Plugin und drücke in SUED F5. Beim nächsten Aufruf gilt der neue Gruß.

Ein eigenes Plugin kann die Beispieldatei über `--plugin DATEI` ersetzen.
Es definiert eine Funktion `activate(actions)` und registriert synchrone
Funktionen, die eine Zeichenkette entgegennehmen und eine zurückgeben.
Bei Syntaxfehlern oder ID-Konflikten bleiben die bisherigen Aktionen aktiv.

**Nur vertrauenswürdige Plugins laden.** Python-Code läuft mit den Rechten
des Editors. Entladen entfernt die Aktionen. Andere Nebenwirkungen wie
Dateizugriffe oder gestartete Threads werden nicht rückgängig gemacht.

## Als Bibliothek

```python
from sued import ActionRegistry

actions = ActionRegistry()
actions.register("demo.strip", str.strip)
assert actions.execute("demo.strip", " SUED ") == "SUED"
```

Tests einschließlich der simulierten Terminalbedienung ausführen mit
`python -m unittest discover -s tests -v`.
