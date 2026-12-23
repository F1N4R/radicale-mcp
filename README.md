# radicale-mcp

Python-MCP-Server für Radicale. Compose verwendet Streamable HTTP auf Loopback. Ohne MCP_TRANSPORT verwendet Python stdio. Kein veröffentlichter Port.

## Einrichtung auf dem Docker-Host

1. Eigenes Radicale-Konto mit Leserechten nur für die gewünschten Kalender einrichten. Alle Nutzer dieses Tunnels teilen diese Rechte. Den Zugriff auf den Tunnel entsprechend einschränken.
2. .env.example nach .env kopieren und die Datei nur dem Betreiber zugänglich machen. RADICALE_URL ist die HTTPS-Adresse direkt oberhalb der Kalender, einschließlich Benutzerpfad. Bei https://dav.example.org/alice/abc-123/ lautet die ID abc-123. IDs mit Komma ohne Leerzeichen trennen. Nur Buchstaben (ASCII), Ziffern, Unterstriche und Bindestriche sind erlaubt. Das Passwort in einfache Anführungszeichen setzen. HTTP ist nur auf Loopback für Tests erlaubt.
3. Im Projektordner ausführen

    docker compose config --quiet
    docker compose build

## OpenAI Secure MCP Tunnel

Für Radicale einen eigenen Tunnel mit eigenem Runtime API Key (Tunnels Read und Use) anlegen. In der vorhandenen .env RADICALE_TUNNEL_ID und RADICALE_TUNNEL_KEY ergänzen. Keine Jotty-Werte übernehmen. Beide Felder vor dem Start ausfüllen.

    docker compose --profile tunnel config --quiet
    docker compose --profile tunnel up -d --build
    docker compose --profile tunnel ps
    docker compose --profile tunnel logs --tail=40 tunnel

Der Tunnel teilt den Netzwerkbereich des MCP-Containers und erreicht http://127.0.0.1:8000/mcp ohne Portfreigabe oder Docker-Socket. Beide Dienste starten automatisch neu. Für Updates immer beide Dienste zusammen mit dem Profil aktualisieren. Ohne Tunnel genügt docker compose up -d mcp. Einen laufenden Tunnel mit docker compose --profile tunnel stop tunnel anhalten. Der Healthcheck prüft den TCP-Port, keine Kalenderrechte. Das [offizielle Image](https://github.com/openai/tunnel-client/blob/master/docs/deployment/docker.md) nutzt latest wie beim Jotty-Stack. Für reproduzierbare Deployments eine geprüfte Version festlegen.

In ChatGPT beim Anlegen der benutzerdefinierten MCP-Verbindung denselben Tunnel wählen. Siehe [OpenAI-Anleitung und Berechtigungen](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). Zuerst list_calendars aufrufen, danach list_events für einen bekannten Testtermin. Nur der zweite Aufruf prüft die Verbindung zu Radicale.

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
