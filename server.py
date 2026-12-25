from uuid import uuid4
from icalendar import Calendar, Event
import os
import re
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote, urlsplit

import caldav
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

READ = ToolAnnotations(readOnlyHint=True)


class ResourceError(ValueError):
    """Safe diagnostic without calendar data or URLs."""


def event_url(calendar_url, href):
    """Accept equivalent DAV hrefs but send requests only to the configured collection."""
    base = urlsplit(calendar_url)
    target = urlsplit(href)
    default = {"https": 443, "http": 80}[base.scheme]
    if target.scheme or target.netloc:
        if (target.scheme != base.scheme or target.hostname != base.hostname
                or target.username is not None
                or (target.port if target.port is not None else default)
                != (base.port if base.port is not None else default)):
            raise ResourceError("Unexpected CalDAV origin")
    if "?" in href or "#" in href or href.startswith("//"):
        raise ResourceError("Unexpected CalDAV resource URL")

    def segments(path):
        parts = [unquote(s, errors="strict") for s in path.split("/")]
        if any(s in (".", "..") or re.search(r"[/\\%\x00-\x1f]", s) for s in parts):
            raise ResourceError("Unsafe CalDAV path")
        return parts

    parts = segments(target.path)
    if len(parts) > 1 and parts[:-1] != segments(base.path.rstrip("/")):
        raise ResourceError("CalDAV resource outside configured calendar")
    filename = parts[-1]
    if not re.fullmatch(r"[a-zA-Z0-9._@+-]+[.]ics", filename):
        raise ResourceError("Unsupported CalDAV resource name")
    return calendar_url.rstrip("/") + "/" + filename


def interval(start: datetime, end: datetime):
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("Include UTC offset")
    start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if not timedelta(0) < end - start <= timedelta(days=31):
        raise ValueError("Expected positive interval up to 31 days")
    return start, end


def build():
    base = os.environ["RADICALE_URL"].rstrip("/") + "/"
    url = urlsplit(base)
    local = url.hostname in ("localhost", "127.0.0.1", "::1")
    if not url.hostname or url.username is not None or url.query or url.fragment or (
        url.scheme != "https" and not (local and url.scheme == "http")
    ):
        raise ValueError("Expected HTTPS account URL")
    user, password = os.environ["RADICALE_USERNAME"], os.environ["RADICALE_PASSWORD"]
    allowed = sorted(set(os.environ["CALENDAR_ALLOWLIST"].split(",")))
    if not user or not password or not all(re.fullmatch(r"[a-zA-Z0-9_-]+", c) for c in allowed):
        raise ValueError("Invalid credentials or calendar IDs")
    app = FastMCP("radicale-mcp", host="127.0.0.1", port=8000, stateless_http=True, json_response=True)

    @contextmanager
    def calendar(cid):
        if cid not in allowed:
            raise ValueError("Unknown calendar")
        try:
            with caldav.DAVClient(url=base, username=user, password=password,
                                  timeout=15, require_tls=not local,
                                  enable_rfc6764=False) as client:
                yield client.calendar(url=base + cid + "/")
        except ResourceError:
            raise
        except Exception:
            raise ValueError("CalDAV operation failed") from None

    @app.tool(annotations=READ)
    def list_calendars() -> list[str]:
        """List configured calendar IDs without probing other collections."""
        return allowed.copy()

    @app.tool(annotations=READ)
    def list_events(calendar_id: str, start: datetime, end: datetime) -> list[dict]:
        """Events overlapping an ISO 8601 interval with offsets, maximum 31 days."""
        start, end = interval(start, end)
        with calendar(calendar_id) as cal:
            rows = []
            for item in cal.search(event=True, start=start, end=end, expand=True):
                ev = item.icalendar_component
                rows.append(dict(uid=str(ev["UID"]), title=str(ev.get("SUMMARY", "")),
                                 start=ev.start.isoformat(), end=ev.end.isoformat()))
            return sorted(rows, key=lambda row: row["start"])

    def enabled(key):
        value = os.getenv(key, "false")
        if value not in ("true", "false"):
            raise ValueError(key)
        return value == "true"

    def existing(cal, uid):
        if not re.fullmatch(r"[a-zA-Z0-9._@+-]{1,255}", uid):
            raise ValueError()
        target = event_url(str(cal.url), str(cal.event_by_uid(uid).url))
        response = cal.client.request(target)
        data = Calendar.from_ical(response.raw)
        events = data.walk("VEVENT")
        if len(events) != 1 or str(events[0]["UID"]) != uid or any(
            key in events[0] for key in ("RRULE", "RDATE", "RECURRENCE-ID", "ATTENDEE", "ORGANIZER")
        ):
            raise ValueError()
        return target, data, events[0], {"If-Match": response.headers["ETag"]}

    def save(cal, target, data, headers):
        headers["Content-Type"] = "text/calendar; charset=utf-8"
        if cal.client.request(target, "PUT", data.to_ical().decode(), headers).status not in (201, 204):
            raise ValueError()

    if enabled("ENABLE_WRITE"):
        @app.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False))
        def create_event(calendar_id: str, title: str, start: datetime, end: datetime) -> str:
            """Create a timed event and return its UID."""
            start, end = interval(start, end)
            with calendar(calendar_id) as cal:
                uid = str(uuid4())
                data = Calendar()
                data.add("version", "2.0")
                data.add("prodid", "-//radicale-mcp//EN")
                ev = Event()
                ev.add("uid", uid)
                ev.add("summary", title)
                ev.add("dtstart", start)
                ev.add("dtend", end)
                ev.add("dtstamp", datetime.now(timezone.utc))
                data.add_component(ev)
                save(cal, str(cal.url).rstrip("/") + "/" + uid + ".ics", data, {"If-None-Match": "*"})
                return uid

        @app.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True))
        def update_event(calendar_id: str, uid: str, title: str, start: datetime, end: datetime) -> str:
            """Replace title and times of a standalone timed event."""
            start, end = interval(start, end)
            with calendar(calendar_id) as cal:
                target, data, ev, headers = existing(cal, uid)
                if not isinstance(ev.start, datetime):
                    raise ValueError()
                ev.pop("DURATION", None)
                for key, value in dict(summary=title, dtstart=start, dtend=end,
                                       dtstamp=datetime.now(timezone.utc)).items():
                    ev.pop(key, None)
                    ev.add(key, value)
                save(cal, target, data, headers)
                return uid

    if enabled("ENABLE_DELETE"):
        @app.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True))
        def delete_event(calendar_id: str, uid: str) -> str:
            """Permanently delete a standalone event."""
            with calendar(calendar_id) as cal:
                target, _, _, headers = existing(cal, uid)
                if cal.client.request(target, "DELETE", headers=headers).status not in (200, 204):
                    raise ValueError()
                return uid


    return app


if __name__ == "__main__":
    build().run(transport=os.getenv("MCP_TRANSPORT", "stdio"))
