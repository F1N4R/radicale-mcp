# Radicale MCP

**English** · [Deutsch](README.de.md)

Connect ChatGPT to selected Radicale calendars over CalDAV. Read events by default, then enable editing and deletion independently. The server uses the official Python MCP SDK and the `caldav` client.

[Installation](INSTALLATION.en.md) · [Docker images and releases](RELEASE.en.md) · [MIT license](LICENSE)

## Quick start

You need Docker Compose v2 and a Radicale account reachable over HTTPS. For Linux/AMD64, the [installation guide](INSTALLATION.en.md) also covers the prebuilt [v1.0.0 image](https://github.com/F1N4R/radicale-mcp/releases/tag/v1.0.0). To build from source, run these commands and fill in the calendar settings when the editor opens.

```bash
git clone https://github.com/F1N4R/radicale-mcp.git
cd radicale-mcp
umask 077
cp -n .env.example .env
nano .env
docker compose config --quiet
docker compose up -d --build --wait mcp
```

Run the [calendar read test](INSTALLATION.en.md) before connecting ChatGPT. Add the ID and runtime API key for a dedicated OpenAI Secure MCP Tunnel to `.env`, then start the tunnel.

```bash
docker compose --profile tunnel up -d --wait
docker compose --profile tunnel ps
```

## Available tools

| Tool | Enabled by | What it does |
| --- | --- | --- |
| `list_calendars` | Always | Lists configured calendar IDs without contacting Radicale |
| `list_events` | Always | Returns UID, title, start and end for up to 31 days, including recurring occurrences |
| `create_event` | ENABLE_WRITE=true | Creates a single timed event |
| `update_event` | ENABLE_WRITE=true | Replaces the title and times of a single timed event |
| `delete_event` | ENABLE_DELETE=true | Permanently deletes a single event, including an all-day event |

Use ISO 8601 timestamps with a UTC offset. To rename an event, pass its original start and end times. The server writes times in UTC and rejects updates and deletions for recurring events and invitations. Queries have no result count limit, so use shorter intervals for busy calendars.

## Access and privacy

- Set `CALENDAR_ALLOWLIST=personal,work` to allow two calendars. Use IDs separated by commas without spaces. Everyone using the connection shares one Radicale account. Queries send calendar data to ChatGPT.
- Back up calendars before enabling writes. Require confirmation for changes and treat event titles as untrusted data.
- Before updating or deleting an event, the server checks its origin, calendar path and UID. It accepts equivalent default ports and URL encodings. An ETag check protects against changes between the internal read and write.
- Compose uses Streamable HTTP on 127.0.0.1:8000 inside the network namespace shared by the server and tunnel. It publishes no host ports and needs no Docker socket. Running `python server.py` without MCP_TRANSPORT uses stdio.

## Development

Run the tests in a Python virtual environment from the project directory.

```bash
python -m pip install -r requirements.txt radicale==3.9.4
python -m unittest -v
```

The suite uses a temporary Radicale instance on loopback and an MCP stdio client. It covers creating, editing and deleting events, independent permissions and resource URL validation. No production credentials are needed.
