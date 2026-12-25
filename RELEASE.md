# Veröffentlichung auf GitHub und GHCR

[English](RELEASE.en.md) · **Deutsch** · [Übersicht](README.de.md)

Das Repository und das Containerpaket haben eigene Sichtbarkeitseinstellungen. Ein Git-Commit startet keine Veröffentlichung.

1. Unter [Actions → Release](https://github.com/F1N4R/radicale-mcp/actions/workflows/release.yml) **Run workflow** wählen. Falls nötig GitHub Actions im Repository aktivieren.
2. Branch **main** und eine neue Versionsnummer wählen. **v1.0.0** ist bereits veröffentlicht. Vor dem Start prüfen, dass der Tag noch frei ist. Später nur aufsteigende stabile Versionen verwenden, da jeder Lauf latest ersetzt.
3. Der Workflow testet Python und startet den MCP-Container mit Testkonfiguration. Der zweite Job baut das Linux-amd64-Image, lädt den gewählten Versions-Tag und `latest` hoch und erzeugt danach Git-Tag und [GitHub Release](https://github.com/F1N4R/radicale-mcp/releases). Das temporäre GITHUB_TOKEN benötigt dafür packages:write und contents:write. Keine echten Kalender- oder Tunnelschlüssel hinterlegen.
4. Unter [Packages](https://github.com/F1N4R?tab=packages) das Paket radicale-mcp öffnen. Für anonymes Herunterladen unter **Package settings → Change visibility** die Sichtbarkeit auf **Public** stellen. Diese Freigabe ist dauerhaft. Für private Nutzung das Paket privat lassen und vor dem Pull bei GHCR anmelden.
5. Image auf einem Linux-amd64-Host prüfen und ohne lokalen Build verwenden. In der installierten compose.yaml unter mcp die Zeile `build: .` durch `image: ghcr.io/f1n4r/radicale-mcp:v1.0.0` ersetzen. Die übrigen Einstellungen bleiben erhalten.

```bash
docker compose --profile tunnel pull mcp
docker compose --profile tunnel up -d --force-recreate --no-build --wait
docker compose --profile tunnel ps
```

Bei einer späteren Aktualisierung den Versions-Tag in Compose anpassen und die Befehle wiederholen. Für ein Rollback den vorherigen Tag wählen. Die lokale Änderung an compose.yaml vor git pull sichern.

Scheitert nur der letzte Schritt, zuerst das Image, den Commit und vorhandene Tags prüfen. Über Releases → Draft a new release den fehlenden Release für genau diesen Commit erstellen. Bereits veröffentlichte Tags nicht überschreiben.

[GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) · [GitHub CLI für Releases](https://cli.github.com/manual/gh_release_create)
