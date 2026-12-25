# Radicale MCP mit Docker Compose installieren

[English](INSTALLATION.en.md) · **Deutsch** · [Übersicht](README.de.md)

Diese Anleitung richtet einen eigenen Stack auf einem Linux-Host ein. Radicale läuft bereits und ist aus Docker über HTTPS erreichbar. Du brauchst Git, Docker mit Compose v2 und für ChatGPT Zugriff auf Secure MCP Tunnel und benutzerdefinierte Apps.

## 1. Projekt vorbereiten

```bash
cd ~
git clone https://github.com/F1N4R/radicale-mcp.git
cd radicale-mcp
umask 077
cp -n .env.example .env
chmod 600 .env
nano .env
```

**Optional für Linux/AMD64** – Für das fertige Image in compose.yaml unter mcp `build: .` durch `image: ghcr.io/f1n4r/radicale-mcp:v1.0.0` ersetzen. In Abschnitt 3 statt des Build-Befehls zuerst `docker compose pull mcp` und dann `docker compose up -d --no-build --wait mcp` ausführen. Für spätere Image-Updates die [Versionsanleitung](RELEASE.md) verwenden.

Bei einer bestehenden Installation direkt zu Abschnitt 5 springen. Die Datei .env bleibt auf dem Host.

## 2. Kalender zuordnen

Beispiel für die Kalenderadresse https://dav.example.org/alice/personal/

```dotenv
RADICALE_URL=https://dav.example.org/alice/
RADICALE_USERNAME=alice
RADICALE_PASSWORD='HIER_ERSETZEN'
CALENDAR_ALLOWLIST=personal
ENABLE_WRITE=false
ENABLE_DELETE=false
```

Die letzte Pfadkomponente ist die Kalender-ID. Der Anzeigename kann abweichen. Mehrere IDs wie `personal,work` ohne Leerzeichen angeben. Zulässig sind ASCII-Buchstaben, Ziffern, Bindestrich und Unterstrich. Verwende ein eigenes Konto mit möglichst wenigen Rechten. Loopback im Container verweist auf den Container selbst.

## 3. Lesen ohne Tunnel prüfen

```bash
docker compose config --quiet
docker compose up -d --build --wait mcp
docker compose exec -T mcp python - <<'PY'
import asyncio
from datetime import datetime, timedelta, timezone
from server import build

async def check():
    app = build()
    cid = (await app.call_tool("list_calendars", {}))[1]["result"][0]
    start = datetime.now(timezone.utc)
    result = await app.call_tool("list_events", dict(
        calendar_id=cid, start=start, end=start + timedelta(days=14)))
    print(cid, "Termine in den nächsten 14 Tagen", len(result[1]["result"]))

asyncio.run(check())
PY
```

Auch null Treffer sind ein gültiges Ergebnis. Bei einem Fehler URL, TLS-Zertifikat, Konto, Kalender-ID und Leserechte prüfen. Der Test verwendet den ersten alphabetisch sortierten Kalender.

## 4. ChatGPT verbinden

In den [OpenAI-Tunneleinstellungen](https://platform.openai.com/) einen eigenen Tunnel und einen Runtime API Key mit Tunnels Read und Use einrichten. Die [OpenAI-Anleitung](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) beschreibt die erforderlichen Rollen. Beide Werte in .env ergänzen.

```dotenv
RADICALE_TUNNEL_ID=tunnel_ERSETZEN
RADICALE_TUNNEL_KEY='sk-ERSETZEN'
```

```bash
docker compose --profile tunnel config --quiet
docker compose --profile tunnel up -d --wait
docker compose --profile tunnel ps
docker compose --profile tunnel logs --tail=40 tunnel
```

Der Tunnel nutzt denselben Netzwerkbereich wie der MCP-Server. Er erreicht ihn intern unter http://127.0.0.1:8000/mcp. Kein Host-Port oder Docker-Socket erforderlich. Die lokale OAuth-Erkennung ist deaktiviert, der Client wartet beim Start bis zu 60 Sekunden auf MCP.

In ChatGPT unter Apps eine benutzerdefinierte MCP-Verbindung mit diesem Tunnel anlegen und für den gewünschten Benutzer freigeben. Im Chat die App auswählen und fragen „Welche Termine habe ich in den nächsten 14 Tagen im Kalender personal?“ Nur ein echter Kalenderabruf prüft den gesamten Weg. Alle App-Nutzer teilen dasselbe Radicale-Konto.

## 5. Schreibrechte und Updates

Vor Änderungen ein Kalender-Backup anlegen. Für Anlegen und Bearbeiten `ENABLE_WRITE=true` setzen. Löschen separat mit `ENABLE_DELETE=true` aktivieren. Auch Radicale muss die Rechte gewähren. Nach Änderungen an .env beide Container neu erstellen und in ChatGPT die Werkzeugliste aktualisieren.

```bash
cd ~/radicale-mcp
docker compose --profile tunnel up -d --force-recreate --wait
```

Zum Testen einen einzelnen Termin mit eindeutigem Titel anlegen, erneut abrufen, den Titel ändern und bei Bedarf genau diese UID löschen. Danach denselben Zeitraum kontrollieren.

Nur für Installationen aus dem Quellcode gelten die nächsten Schritte. Für ein Quellcode-Update zuerst lokale Änderungen ansehen. Falls compose.yaml nur die beiden inzwischen übernommenen Tunnel-Optionen enthält, diese mit `git stash push -m tunnel-local -- compose.yaml` sichern. Weitere eigene Anpassungen separat abgleichen. Die .env bleibt unverändert.

```bash
git diff -- compose.yaml
git pull --ff-only
docker compose --profile tunnel up -d --build --force-recreate --wait
```

## 6. Fehler eingrenzen

- **App-Aktualisierung schlägt fehl** – Mit `docker compose --profile tunnel logs -f --tail=30 tunnel mcp` den Versuch beobachten. Bei „polling disabled“ zuerst den MCP-Status prüfen und danach `docker compose --profile tunnel restart tunnel` ausführen.
- **Werkzeuge fehlen** – Mit `docker compose exec mcp printenv ENABLE_WRITE ENABLE_DELETE` die aktiven Werte prüfen. Nach einem einfachen Neustart können alte Werte aktiv bleiben.
- **Löschen scheitert** – UID, Schreibrechte und Termintyp prüfen. Serien und Einladungen sind geschützt. Gleichwertige URLs mit Standardport oder kodierten Pfadzeichen werden unterstützt.
- **Support** – Keine .env, vollständige Compose-Ausgabe, Schlüssel oder privaten Termine veröffentlichen.
