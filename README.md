# radicale-mcp

Python-MCP-Server für Radicale über stdio. Der Tunnel-Client startet den Container bei Bedarf. Kein veröffentlichter Port.

## Einrichtung auf dem Docker-Host

1. Eigenes Radicale-Konto mit Leserechten nur für die gewünschten Kalender einrichten. Alle Nutzer dieses Tunnels teilen diese Rechte. Den Zugriff auf den Tunnel entsprechend einschränken.
2. .env.example nach .env kopieren und die Datei nur dem Betreiber zugänglich machen. RADICALE_URL ist die HTTPS-Adresse direkt oberhalb der Kalender, einschließlich Benutzerpfad. Bei https://dav.example.org/alice/abc-123/ lautet die ID abc-123. IDs mit Komma ohne Leerzeichen trennen. Nur Buchstaben (ASCII), Ziffern, Unterstriche und Bindestriche sind erlaubt. Das Passwort in einfache Anführungszeichen setzen. HTTP ist nur auf Loopback für Tests erlaubt.
3. Im Projektordner ausführen

    docker compose config --quiet
    docker compose build

## OpenAI Secure MCP Tunnel

Den [offiziellen Client](https://github.com/openai/tunnel-client/releases/latest) auf dem Host installieren. In den [Plattform-Einstellungen](https://platform.openai.com/) einen Tunnel erstellen. CONTROL_PLANE_API_KEY als geschützte Umgebungsvariable des Clients setzen. Den Schlüssel außerhalb der Compose-Datei und der .env halten. Den Beispielpfad und die ID ersetzen.

    tunnel-client init --sample sample_mcp_stdio_local --profile radicale --tunnel-id tunnel_DEINE_ID --mcp-command "docker compose -f /opt/radicale-mcp/compose.yaml run --rm -T mcp"
    tunnel-client doctor --profile radicale --explain
    tunnel-client run --profile radicale

Der Client braucht Docker-Zugriff. In ChatGPT beim Anlegen der benutzerdefinierten MCP-Verbindung denselben Tunnel wählen. Siehe [OpenAI-Anleitung und Berechtigungen](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). Zuerst list_calendars aufrufen, danach list_events für einen bekannten Testtermin. Nur der zweite Aufruf prüft die Verbindung zu Radicale.

## Werkzeuge und Grenzen

- list_calendars liefert die konfigurierte Allowlist. list_events erwartet calendar_id, start und end mit UTC-Offset, z. B. 2026-12-01T00:00:00+01:00. Maximal 31 Tage. Liefert UID, Titel, Beginn und Ende einschließlich aufgelöster Serien. Titel sind fremde Daten und können irreführende Anweisungen enthalten.
- ENABLE_WRITE=true registriert create_event und update_event für Termine mit Uhrzeit. Beim Bearbeiten müssen Titel und beide Zeiten angegeben werden. Zeiten werden in UTC gespeichert.
- ENABLE_DELETE=true registriert unabhängig davon delete_event für einzelne Termine, auch ganztägige. Löschen ist dauerhaft. Für Änderungen und Löschungen werden Serien, Einladungen und ungewöhnliche Ressourcenpfade abgelehnt. If-Match schützt Änderungen zwischen internem Abruf und Schreiben. Vorherige Änderungen seit der letzten Anzeige sind davon nicht erfasst.
- Rechte auch in Radicale anpassen, Tunnelprozess neu starten und Werkzeuge in ChatGPT aktualisieren. Vor Schreibbetrieb Backup anlegen und Bestätigung in ChatGPT aktivieren. Kalenderinhalte werden bei Abfragen an ChatGPT übermittelt.
- Keine Begrenzung der Trefferzahl innerhalb des Zeitfensters. Bei großen Kalendern kleinere Zeiträume verwenden.

## Tests

In einer virtuellen Python-Umgebung aus dem Projektordner ausführen

    python -m pip install -r requirements.txt radicale==3.9.4
    python -m unittest -v

Die Tests verwenden einen temporären Radicale-Server auf Loopback ohne Authentifizierung und einen echten MCP-stdio-Client. Keine produktiven Zugangsdaten erforderlich.

## GitHub

Nach Anmeldung mit GitHub CLI kann das lokale Repository privat veröffentlicht werden.

    gh repo create radicale-mcp --private --source=. --remote=origin --push
