# Radicale MCP

[English](README.md) · **Deutsch**

Mit Radicale MCP kann ChatGPT Termine in ausgewählten CalDAV-Kalendern lesen, anlegen, bearbeiten und löschen. Der Server verwendet das offizielle Python MCP SDK und `caldav`. Standardmäßig sind nur die beiden Lesewerkzeuge aktiv.

[Installation und Betrieb](INSTALLATION.md) · [Docker-Image und Releases](RELEASE.md) · [MIT-Lizenz](LICENSE)

Für Linux/AMD64 steht das [Image v1.0.0](https://github.com/F1N4R/radicale-mcp/releases/tag/v1.0.0) bereit. Die [Installationsanleitung](INSTALLATION.md) erklärt den Betrieb ohne lokalen Build.

## Schnellstart mit Docker Compose aus dem Quellcode

Voraussetzungen sind Docker Compose v2 und ein erreichbares Radicale-Konto über HTTPS. Für ChatGPT wird zusätzlich ein OpenAI Secure MCP Tunnel benötigt.

```bash
git clone https://github.com/F1N4R/radicale-mcp.git
cd radicale-mcp
umask 077
cp -n .env.example .env
nano .env
docker compose config --quiet
docker compose up -d --build --wait mcp
```

Zuerst den [Kalenderabruf testen](INSTALLATION.md). Danach die Tunnel-ID und den Runtime API Key in .env ergänzen und den Tunnel starten.

```bash
docker compose --profile tunnel up -d --wait
docker compose --profile tunnel ps
```

## Welche Werkzeuge stehen zur Verfügung?

| Werkzeug | Freigabe | Funktion |
| --- | --- | --- |
| `list_calendars` | immer | Konfigurierte Kalender-IDs anzeigen, ohne Radicale abzufragen |
| `list_events` | immer | UID, Titel, Beginn und Ende für maximal 31 Tage lesen, inklusive Serienvorkommen |
| `create_event` | ENABLE_WRITE=true | Einzeltermin mit Uhrzeit anlegen |
| `update_event` | ENABLE_WRITE=true | Titel und Zeiten eines Einzeltermins ersetzen |
| `delete_event` | ENABLE_DELETE=true | Einzeltermin dauerhaft löschen, auch ganztägig |

Für Zeitangaben ISO 8601 mit UTC-Offset verwenden. Bei einer reinen Titeländerung die bisherigen Start- und Endzeiten mitgeben. Geschrieben wird in UTC. Änderungen und Löschungen an Serien oder Einladungen werden abgelehnt. Die Zahl der Treffer pro Intervall ist unbegrenzt.

## Zugriff und Datenschutz

- Die Allowlist beschränkt die Kalender. Alle Benutzer derselben Verbindung teilen die Rechte des konfigurierten Kontos. Kalenderdaten werden bei Abfragen an ChatGPT übermittelt.
- Schreib- und Löschrechte getrennt aktivieren. Vorher Backups einrichten und Tool-Aufrufe in ChatGPT bestätigen lassen. Termintitel als Daten behandeln.
- Beim Bearbeiten und Löschen prüft der Server Herkunft, Kalenderpfad und UID. Gleichwertige URLs mit Standardport oder URL-Kodierung werden akzeptiert. If-Match schützt vor Änderungen zwischen internem Abruf und Schreiben.
- Compose verwendet Streamable HTTP auf 127.0.0.1:8000 im gemeinsamen Netzwerkbereich von MCP und Tunnel. Kein veröffentlichter Port, kein Docker-Socket. Ohne MCP_TRANSPORT startet `python server.py` über stdio.

## Entwicklung

In einer virtuellen Python-Umgebung aus dem Projektordner ausführen.

```bash
python -m pip install -r requirements.txt radicale==3.9.4
python -m unittest -v
```

Die Tests verwenden eine temporäre Radicale-Instanz auf Loopback und einen MCP-stdio-Client. Sie prüfen unter anderem Anlegen, Ändern, Löschen, die getrennten Berechtigungen und die URL-Prüfung. Für die Tests sind keine produktiven Zugangsdaten nötig.
