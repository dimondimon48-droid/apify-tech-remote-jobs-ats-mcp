"""Apify Store Actor entrypoint for Zero-Block Tech & Remote Jobs ATS API (PPE)."""
from __future__ import annotations

import asyncio

from apify import Actor

from jobs_client import search_jobs


async def _safe_charge(event_name: str, count: int = 1) -> None:
    if count <= 0:
        return
    try:
        await Actor.charge(event_name=event_name, count=count)
    except Exception as exc:  # pragma: no cover - local env compatibility
        Actor.log.debug(f"Skipping charge({event_name}, {count}): {exc}")


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        sources = inp.get("sources") or ["greenhouse", "lever", "ashby", "remotive", "arbeitnow"]
        keyword = str(inp.get("keyword", "")).strip()
        remote_only = bool(inp.get("remoteOnly", False))
        location_filter = str(inp.get("locationFilter", "")).strip()
        gh_slugs = inp.get("greenhouseSlugs") or None
        lv_slugs = inp.get("leverSlugs") or None
        ab_slugs = inp.get("ashbySlugs") or None
        max_jobs = max(1, min(500, int(inp.get("maxJobs", 50))))
        include_md = bool(inp.get("includeMarkdownSummary", True))

        await _safe_charge("actor-start", 1)
        Actor.log.info(
            f"Querying ATS/remote job APIs sources={sources}, keyword={keyword!r}, remoteOnly={remote_only}, max={max_jobs}"
        )
        jobs = search_jobs(
            sources=sources,
            keyword=keyword,
            remote_only=remote_only,
            location_filter=location_filter,
            greenhouse_slugs=gh_slugs,
            lever_slugs=lv_slugs,
            ashby_slugs=ab_slugs,
            max_jobs=max_jobs,
            include_markdown=include_md,
        )
        if jobs:
            await Actor.push_data(jobs)
            await _safe_charge("job-record", len(jobs))
        Actor.log.info(f"Pushed {len(jobs)} normalized job record(s).")


if __name__ == "__main__":
    asyncio.run(main())
