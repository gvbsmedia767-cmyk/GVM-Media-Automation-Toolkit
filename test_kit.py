import asyncio
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gvm import build, plan
from media import choose, validate
from qc import verify


class Suite(unittest.TestCase):
    def test_grid(self):
        r = random.Random(12)
        for _ in range(500):
            n = r.randint(1, 32)
            f = r.choice([24, 25, 30, 50, 60])
            end = n * f + r.randint(0, 1000)
            c = plan([r.random() * end / f for _ in range(24)], end, f, n, 1)
            self.assertEqual((c[0], c[-1], len(c)), (0, end, n + 1))
            self.assertTrue(all(y - x >= f for x, y in zip(c, c[1:])))

    def test_short(self):
        with self.assertRaises(ValueError):
            plan([], 9, 25, 2, 1)

    def test_ranges(self):
        for a, b, i in [(1, 10, 0), (0, 10, 1), (0, 10, -1), (0, 0, 0)]:
            with self.assertRaises(ValueError):
                validate([dict(start=a, end_exclusive=b, in_frame=i, available=10)], 10)

    def test_srt(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "test.srt"
            for s in [
                "",
                "1\n00:70:00,000 --> 00:71:00,000\nhi",
                "1\n00:00:00,300 --> 00:00:00,300\nhi",
                "1\n00:00:00,000 --> 00:00:03,000\nhi",
            ]:
                p.write_text(s)
                with self.assertRaises(ValueError):
                    verify(p, 2)
            p.write_text("1\n00:00:00,000 --> 00:00:01,000\nHi", encoding="utf-8-sig")
            self.assertEqual(verify(p, 1), 1)

    def test_failure_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "edit"
            with self.assertRaises(FileNotFoundError):
                build(p, [p], p)
            self.assertFalse(p.exists())

    def test_smart(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "тест clip.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=black:s=320x180:d=2",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=s=320x180:d=3",
                    "-filter_complex",
                    "[0:v][1:v]concat=n=2:v=1:a=0",
                    str(p),
                ],
                check=True,
            )
            self.assertGreaterEqual(choose(p, 5, 25, 25)[0], 50)

    def test_mcp(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            async with stdio_client(
                StdioServerParameters(
                    command=sys.executable,
                    args=[str(Path(__file__).with_name("bridge.py"))],
                )
            ) as (r, w):
                async with ClientSession(r, w) as c:
                    await c.initialize()
                    self.assertEqual(
                        [t.name for t in (await c.list_tools()).tools], ["cut_frames"]
                    )
                    result = await c.call_tool(
                        "cut_frames", dict(beats=[2.2], frames=100, fps=25, count=2)
                    )
                    self.assertFalse(result.isError)
                    self.assertIn("55", str(result.content))

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
