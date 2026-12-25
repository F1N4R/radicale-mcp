# Install Radicale MCP with Docker Compose

**English** · [Deutsch](INSTALLATION.md) · [Overview](README.md)

This guide sets up a standalone stack on Linux. You need Git, Docker Compose v2 and an existing Radicale server reachable over HTTPS from Docker. To connect ChatGPT, you also need access to Secure MCP Tunnel and custom apps.

## 1. Prepare the project

For an existing installation, skip to section 5. Keep `.env` on the host.

```bash
cd ~
git clone https://github.com/F1N4R/radicale-mcp.git
cd radicale-mcp
umask 077
cp -n .env.example .env
chmod 600 .env
nano .env
```

By default, Compose builds from source. To use the prebuilt Linux/AMD64 image, replace `build: .` under `mcp` in compose.yaml with `image: ghcr.io/f1n4r/radicale-mcp:v1.0.0`. In section 3, replace the build command with `docker compose pull mcp` followed by `docker compose up -d --no-build --wait mcp`. See [image upgrades](RELEASE.en.md) for future updates.

## 2. Configure calendars

For a calendar at https://dav.example.org/alice/personal/ use these settings in `.env`.

```dotenv
RADICALE_URL=https://dav.example.org/alice/
RADICALE_USERNAME=alice
RADICALE_PASSWORD='REPLACE_ME'
CALENDAR_ALLOWLIST=personal
ENABLE_WRITE=false
ENABLE_DELETE=false
```

The final path segment is the calendar ID. It may differ from the display name. Separate multiple IDs with commas and no spaces, for example `personal,work`. IDs may contain ASCII letters, digits, hyphens and underscores. Use a dedicated account with the minimum permissions required. Inside Docker, localhost refers to the container's own network namespace.

## 3. Test read access without the tunnel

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
    print(cid, "events in the next 14 days", len(result[1]["result"]))

asyncio.run(check())
PY
```

This checks the first calendar in alphabetical order. Zero events is a valid result. If the check fails, verify the URL, TLS certificate, credentials, calendar ID and read permissions.

## 4. Connect ChatGPT

Create a dedicated tunnel and a runtime API key with Tunnels Read and Use on the [OpenAI Platform](https://platform.openai.com/). See the [Secure MCP Tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) for roles and setup. Add both values to `.env`.

```dotenv
RADICALE_TUNNEL_ID=tunnel_REPLACE_ME
RADICALE_TUNNEL_KEY='sk-REPLACE_ME'
```

```bash
docker compose --profile tunnel config --quiet
docker compose --profile tunnel up -d --wait
docker compose --profile tunnel ps
docker compose --profile tunnel logs --tail=40 tunnel
```

The tunnel connects to http://127.0.0.1:8000/mcp in the MCP container's network namespace. No host port or Docker socket is required. Local OAuth discovery is disabled and the tunnel client waits up to 60 seconds for MCP at startup.

In ChatGPT, open Apps and add a custom MCP connection using this tunnel. Grant access only to the intended users. Everyone shares the same Radicale account. Select the app in a chat and ask “What events are on my personal calendar in the next 14 days?” A live calendar query checks the entire connection.

## 5. Enable changes and install updates

Back up the calendar first. Set `ENABLE_WRITE=true` to create and edit events. Enable permanent deletion separately with `ENABLE_DELETE=true`. Radicale must grant the corresponding permissions. After changing `.env`, recreate both containers and refresh the tool list in ChatGPT.

```bash
cd ~/radicale-mcp
docker compose --profile tunnel up -d --force-recreate --wait
```

To test the tools, create a single event with a unique title, retrieve it, rename it and optionally delete that exact UID. Query the same interval again to verify the result.

**Source builds only** – Review local changes before pulling. If compose.yaml contains only the two tunnel options now included upstream, save them with `git stash push -m tunnel-local -- compose.yaml`. Reconcile any other edits separately. Your local `.env` stays in place.

```bash
git diff -- compose.yaml
git pull --ff-only
docker compose --profile tunnel up -d --build --force-recreate --wait
```

## 6. Troubleshooting

- **App refresh fails** – Run `docker compose --profile tunnel logs -f --tail=30 tunnel mcp` while refreshing. If polling is disabled, check MCP health first, then run `docker compose --profile tunnel restart tunnel`.
- **Missing tools** – Run `docker compose exec mcp printenv ENABLE_WRITE ENABLE_DELETE`. A restart alone can leave old values in place.
- **Deletion fails** – Verify the UID, write permissions and event type. Recurring events and invitations are protected. Equivalent URLs with default ports or encoded path characters are supported.
- **Support requests** – Keep credentials, private events, your .env file and expanded Compose configuration out of public reports.
