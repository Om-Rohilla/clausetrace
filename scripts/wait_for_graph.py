"""Wait for a successful authenticated read before running the impact proof."""

import asyncio

from neo4j.exceptions import ServiceUnavailable, SessionExpired

from graph import QUERY, query


async def wait():
    while True:
        try:
            await query(QUERY, ns="readiness", ids=["clause:c1"])
            return
        except (ServiceUnavailable, SessionExpired, OSError):
            await asyncio.sleep(1)


if __name__ == "__main__":
    try:
        asyncio.run(asyncio.wait_for(wait(), timeout=45))
    except TimeoutError:
        raise SystemExit(
            "HydraDB unavailable after 45 seconds. Inspect Compose logs for db."
        )
