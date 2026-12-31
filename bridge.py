"""Local, stateless MCP planning. No filesystem or editor tools."""

import math

from mcp.server.fastmcp import FastMCP

from gvm import plan

server = FastMCP("GVM Toolkit")


@server.tool()
def cut_frames(
    beats: list[float], frames: int, fps: int, count: int, minimum: float = 1.0
) -> list[int]:
    """Return frame boundaries from beat times in seconds, including 0 and end."""
    if not (
        1 <= fps <= 120
        and 0 < frames <= fps * 600
        and 1 <= count <= 32
        and 0 < minimum <= 600
        and len(beats) <= 5000
        and all(math.isfinite(t) and 0 <= t <= 600 for t in beats)
    ):
        raise ValueError("Invalid planning bounds")
    return plan(beats, frames, fps, count, minimum)


def main():
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
