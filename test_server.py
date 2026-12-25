import os
import subprocess
import sys
import tempfile
import socket
import time
import unittest
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
import caldav
from server import build


class Integration(unittest.IsolatedAsyncioTestCase):
    async def test_server(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        with tempfile.TemporaryDirectory() as root:
            proc = subprocess.Popen([sys.executable, "-m", "radicale", "--hosts",
                f"127.0.0.1:{port}", "--auth-type", "none", "--storage-filesystem-folder",
                root, "--logging-level", "error", "--config", ""])
            try:
                for _ in range(10):
                    try:
                        socket.create_connection(("127.0.0.1", port), timeout=.2).close()
                        break
                    except OSError:
                        time.sleep(.05)
                base = f"http://127.0.0.1:{port}/tester/"
                with patch.dict(os.environ, RADICALE_URL=base, RADICALE_USERNAME="tester",
                                RADICALE_PASSWORD="fake", CALENDAR_ALLOWLIST="home",
                                ENABLE_WRITE="false", ENABLE_DELETE="false"):
                    await self.check_api(base)
            finally:
                proc.terminate()
                proc.wait()

    async def check_api(self, base):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        end = start + timedelta(hours=1)
        with caldav.DAVClient(url=base.removesuffix("tester/"), auth_type="basic", username="tester", password="fake",
                              require_tls=False) as client:
            cal = client.principal().make_calendar(name="Home", cal_id="home")
            cal.save_event(dtstart=start, dtend=end, summary="Example")
        app = build()
        self.assertEqual({t.name for t in await app.list_tools()}, {"list_calendars","list_events"})
        args = dict(calendar_id="home", start=start, end=end)
        result = await app.call_tool("list_events", args)
        self.assertIn("Example", str(result))
        for bad in [dict(calendar_id="../private"), dict(end=end+timedelta(days=32)),
                    dict(start=start.replace(tzinfo=None))]:
            with self.assertRaises(Exception):
                await app.call_tool("list_events", args | bad)
        os.environ["ENABLE_WRITE"] = "true"
        app = build()
        self.assertNotIn("delete_event", [t.name for t in await app.list_tools()])
        await app.call_tool("create_event", args | dict(title="New"))
        rows = (await app.call_tool("list_events", args))[1]["result"]
        uid = next(r["uid"] for r in rows if r["title"] == "New")
        await app.call_tool("update_event", args | dict(title="Changed", uid=uid))
        self.assertIn("Changed", str(await app.call_tool("list_events", args)))
        os.environ.update(ENABLE_WRITE="false", ENABLE_DELETE="true")
        app = build()
        self.assertNotIn("update_event", [t.name for t in await app.list_tools()])
        await app.call_tool("delete_event", dict(calendar_id="home", uid=uid))
        self.assertNotIn(uid, str(await app.call_tool("list_events", args)))

    async def test_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        params = StdioServerParameters(command=sys.executable, args=["server.py"],
            env=dict(RADICALE_URL="https://example.org/test/", RADICALE_USERNAME="test",
                     RADICALE_PASSWORD="fake", CALENDAR_ALLOWLIST="home"))
        async with stdio_client(params) as streams, ClientSession(*streams) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            self.assertEqual(len(tools), 2)
            self.assertTrue(all(t.annotations.readOnlyHint for t in tools))
            result = await session.call_tool("list_calendars", {})
            self.assertEqual(result.structuredContent["result"], ["home"])

class ResourcePaths(unittest.TestCase):
    def test_equivalent_urls(self):
        from server import event_url
        base = "https://dav.example/test@example.org/personal/"
        for href in ["https://DAV.example:443/test%40example.org/personal/item.ics",
                     "/test@example.org/personal/item.ics", "item.ics"]:
            with self.subTest(href=href):
                self.assertEqual(event_url(base, href), base + "item.ics")

    def test_reject_other_resources(self):
        from server import event_url, ResourceError
        base = "https://dav.example/u/personal/"
        for href in ["https://other.example/u/personal/x.ics",
                     "http://dav.example/u/personal/x.ics",
                     "https://dav.example:444/u/personal/x.ics",
                     "//dav.example/u/personal/x.ics", "/u/work/x.ics",
                     "/u/personal2/x.ics", "../x.ics", "a%2fb.ics",
                     "%2e%2e/x.ics", "%252f.ics", "x.ics?foo", "a.ics#x"]:
            with self.subTest(href=href), self.assertRaises(ResourceError):
                event_url(base, href)
