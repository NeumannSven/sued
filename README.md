# SUED · Super Editor

SUED 0.4 ist ein Terminaleditor für UTF-8-Dateien. Die Python-API, die CLI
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

Ohne Argumente öffnet `sued` einen Entwurf. Beim ersten Speichern fragt SUED nach dem Pfad.
Mit `edit` wird eine fehlende Datei beim ersten Speichern angelegt.

| Taste | Funktion |
| --- | --- |
| Alt+D | Menü Datei |
| Strg+N | Neuer Entwurf |
| Strg+O | Dateiexplorer ein- oder ausblenden |
| Strg+T | Zum nächsten Tab wechseln |
| F2 | Aktionen auswählen, mit Pfeiltasten navigieren und mit Enter auf den gesamten Text anwenden |
| F3 | Kontextmenü der markierten Aktion öffnen |
| F4 | Plugin auswählen und starten, stoppen, neu laden oder entladen |
| F5 | Zuletzt verwaltetes Plugin von der Festplatte neu laden |
| F6 | Zuletzt verwaltetes Plugin entladen |
| Strg+S | Datei speichern |
| Strg+Q | Beenden, bei Änderungen erneut drücken zum Verwerfen |

## Arbeitsbereich

```sh
sued edit notizen.txt ideen.txt
```

Jede UTF-8-Datei erhält einen Tab mit eigenem Cursor und eigener
Rückgängig-Historie. Klicke einen Tab an oder wechsle mit Strg+T.
Ein Punkt markiert ungespeicherte Änderungen. Der Dateiexplorer zeigt das
Arbeitsverzeichnis beim Start. Öffne eine Datei per Klick oder mit Pfeiltasten
und Enter. Ist sie bereits geöffnet, wechselt SUED zu ihrem Tab.

- **Datei** bietet neue Entwürfe, Öffnen, Speichern, Speichern unter,
  Tab schließen und Beenden. „Speichern unter“ benötigt einen neuen Dateinamen.
  Bei externen Änderungen verweigert SUED das Überschreiben.
- **Bearbeiten** enthält Rückgängig, Wiederholen und die Aktionsliste.
- **Ansicht** schaltet den Explorer um und verwaltet Tabs.
- **Plugins** öffnet die Plugin-Verwaltung.

Beim Schließen eines geänderten Tabs kannst du abbrechen oder den Entwurf
verwerfen. Zweimal Strg+Q verwirft Änderungen in **allen** offenen Tabs.

## Plugin-Fenster und Dialoge

Das Beispielplugin enthält zwei über F2 erreichbare Aktionen.
`example.stats` zeigt das Ergebnis in einem schließbaren Ausgabefenster
unterhalb des Editors. `example.trim` fragt vor der Textänderung nach.
Die Registrierung im eigenen Plugin funktioniert so:

```python
def activate(actions):
    actions.register("demo.count", lambda text: str(len(text)), window="Zeichen")
    actions.register("demo.trim", str.strip, dialog="Leerraum entfernen?")
```

`window` zeigt eine Momentaufnahme, ohne den Text zu ersetzen. `dialog`
öffnet eine Bestätigung vor der Ausführung. In der CLI geben beide Varianten
direkt den Ergebnistext aus. Fenster und Dialoge sind Textual-Komponenten
innerhalb des Terminals.

## Kontextmenü und Plugin-Editor

Rechtsklick auf einen Button oder eine Aktion öffnet das Kontextmenü.
Wenn das Terminal den Rechtsklick abfängt, nutze F2, Pfeiltasten und F3.
Probiere beim Button „Begrüßen“ den Eintrag „Laut begrüßen“ aus.

- Trage etwa `f11` ein und drücke Enter. Das ersetzt alle bisherigen Kürzel
  der Aktion sofort. „Kürzel entfernen“ hebt die Belegung wieder auf.
  Mit `--keymap` schreibt SUED die Änderung in die angegebene Datei,
  sonst gilt sie für diese Sitzung.
- „Python bearbeiten“ öffnet die UTF-8-Quelldatei eines Plugins separat.
  Strg+S oder „Speichern und neu laden“ führt den neuen Code aus und
  ersetzt bei erfolgreicher Registrierung die Originaldatei. Bei einem
  Fehler bleibt der Entwurf offen. Zweimal Esc verwirft Änderungen.
  Integrierte Textaktionen haben keine bearbeitbare Plugin-Datei.
- Für Experimente eine Kopie von `sued/example.py` mit `--plugin` öffnen.
  Auch bei fehlgeschlagener Registrierung kann bereits ausgeführter Python-Code
  Nebenwirkungen haben.

Eigene Menüeinträge definierst du in `activate` nach der Registrierung beider
Aktionen im selben Plugin. Die Zielaktion ist auch per CLI aufrufbar.

```python
def activate(actions):
    actions.register("demo.strip", str.strip, button="Leerraum entfernen")
    actions.register("demo.left", str.lstrip)
    actions.add_menu_item("demo.strip", "Nur links entfernen", "demo.left")
```

## Eigene Tastenkürzel

Starte im Projektverzeichnis mit
`sued --keymap keymap.toml edit notizen.txt`. Die Beispieldatei enthält folgende
Zuordnungen für den gesamten Text.

```toml
[keymap]
f8 = "text.upper"
f9 = "text.lower"
f10 = "example.hello"
```

Externe Änderungen werden beim nächsten Start eingelesen. Verfügbar sind F1, F8 bis F12 und freie Strg+Buchstabe-
Kombinationen wie `"ctrl+g"`. Der Terminalemulator kann Tasten abfangen.
SUED prüft reservierte und doppelte Belegungen sowie unbekannte Aktions-IDs
beim Start. Bei inaktiven Aktionen bleibt der Text unverändert.

## Mehrere Plugins

Wiederhole `--plugin` für jede vertrauenswürdige Python-Datei vor dem
Unterbefehl. Beispiel mit einem eigenen zweiten Plugin:

```sh
sued --plugin sued/example.py --plugin mein_plugin.py edit notizen.txt
```

F4 öffnet die Liste. Wähle mit den Pfeiltasten ein Plugin, drücke Enter
und gehe mit Tab zur gewünschten Schaltfläche. Enter bestätigt, Esc bricht ab.
Alternativ kannst du die Schaltflächen anklicken. F5 und F6 beziehen sich
anfangs auf das erste Plugin, danach auf das zuletzt verwaltete.

Stoppen entfernt Aktionen und Buttons. Starten verwendet die im Speicher
gehaltenen Funktionen. Nach dem Entladen liest Starten die Datei neu ein.
F5 liest immer neu ein. Bei Konflikten bleibt die bisherige Registrierung erhalten.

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

Ein optionaler Button ruft dieselbe Aktion wie CLI und Aktionsliste auf.
Speichere beispielsweise folgenden Code als `mein_plugin.py`.

```python
def activate(actions):
    actions.register("demo.strip", str.strip, button="Leerraum entfernen")
```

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
