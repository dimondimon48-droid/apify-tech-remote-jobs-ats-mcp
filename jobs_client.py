"""Zero-block Tech & Remote Jobs ATS aggregator (Greenhouse, Lever, Ashby, Remotive, Arbeitnow)."""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import urllib.error
import urllib.request
from typing import Any

USER_AGENT = "TechRemoteJobsATS/1.0 (+https://apify.com/dmkwon)"

DEFAULT_GREENHOUSE_SLUGS = ["stripe", "anthropic", "databricks", "figma", "cloudflare", "coinbase", "discord"]
DEFAULT_LEVER_SLUGS = ["palantir", "plaid", "spotify"]
DEFAULT_ASHBY_SLUGS = ["openai", "linear", "notion", "ramp"]
DEFAULT_SOURCES = ["greenhouse", "lever", "ashby", "remotive", "arbeitnow"]


def _get_json(url: str, timeout: int = 18) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _is_remote_text(text: str) -> bool:
    low = (text or "").lower()
    return any(tok in low for tok in ("remote", "anywhere", "worldwide", "distributed", "work from home"))


def _iso_from_ms(ms: Any) -> str:
    try:
        val = float(ms)
        if val > 1e11:
            val /= 1000.0
        return datetime.datetime.fromtimestamp(val, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        return ""


def _fmt_md(rec: dict[str, Any]) -> str:
    rem = " | Remote" if rec.get("is_remote") else ""
    sal = f" | {rec['salary_text']}" if rec.get("salary_text") else ""
    return (
        f"**{rec['title']}** — {rec['company']} ({rec['source']}){rem} | "
        f"{rec['location'] or 'N/A'}{sal} — {rec['apply_url']}"
    )


def fetch_greenhouse(slug: str) -> list[dict[str, Any]]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug.strip()}/jobs?content=false"
    try:
        data = _get_json(url)
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for row in data.get("jobs") or []:
        loc = ((row.get("location") or {}).get("name") or "").strip()
        depts = [d.get("name", "") for d in (row.get("departments") or []) if d.get("name")]
        comp = (row.get("company_name") or slug.capitalize()).strip()
        out.append(
            {
                "source": "greenhouse",
                "company": comp,
                "title": str(row.get("title") or "").strip(),
                "location": loc,
                "is_remote": _is_remote_text(loc),
                "department": ", ".join(depts),
                "employment_type": "",
                "posted_at": str(row.get("updated_at") or "")[:10],
                "salary_text": "",
                "apply_url": str(row.get("absolute_url") or ""),
                "job_id": f"gh:{slug}:{row.get('id', '')}",
            }
        )
    return out


def fetch_lever(slug: str) -> list[dict[str, Any]]:
    url = f"https://api.lever.co/v0/postings/{slug.strip()}?mode=json"
    try:
        rows = _get_json(url)
    except Exception:
        return []
    if not isinstance(rows, list):
        return []
    out: list[dict[str, Any]] = []
    for row in rows:
        cats = row.get("categories") or {}
        loc = str(cats.get("location") or "").strip()
        wp_type = str(row.get("workplaceType") or "")
        sal_range = row.get("salaryRange") or {}
        sal_text = ""
        if sal_range.get("min") or sal_range.get("max"):
            cur = sal_range.get("currency", "USD")
            sal_text = f"{cur} {sal_range.get('min', '')}-{sal_range.get('max', '')}".strip("-")
        out.append(
            {
                "source": "lever",
                "company": slug.capitalize(),
                "title": str(row.get("text") or "").strip(),
                "location": loc,
                "is_remote": wp_type.lower() == "remote" or _is_remote_text(loc),
                "department": str(cats.get("team") or cats.get("department") or ""),
                "employment_type": str(cats.get("commitment") or ""),
                "posted_at": _iso_from_ms(row.get("createdAt")),
                "salary_text": sal_text,
                "apply_url": str(row.get("hostedUrl") or row.get("applyUrl") or ""),
                "job_id": f"lv:{slug}:{row.get('id', '')}",
            }
        )
    return out


def fetch_ashby(slug: str) -> list[dict[str, Any]]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{slug.strip()}"
    try:
        data = _get_json(url)
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for row in data.get("jobs") or []:
        if row.get("isListed") is False:
            continue
        loc = str(row.get("location") or "").strip()
        is_rem = bool(row.get("isRemote")) or _is_remote_text(loc)
        comp_sum = ""
        comp_obj = row.get("compensation") or {}
        if isinstance(comp_obj, dict) and comp_obj.get("compensationTierSummary"):
            comp_sum = str(comp_obj["compensationTierSummary"])
        out.append(
            {
                "source": "ashby",
                "company": slug.capitalize(),
                "title": str(row.get("title") or "").strip(),
                "location": loc,
                "is_remote": is_rem,
                "department": str(row.get("department") or row.get("team") or ""),
                "employment_type": str(row.get("employmentType") or ""),
                "posted_at": str(row.get("publishedAt") or "")[:10],
                "salary_text": comp_sum,
                "apply_url": str(row.get("jobUrl") or row.get("applyUrl") or ""),
                "job_id": f"ab:{slug}:{row.get('id', '')}",
            }
        )
    return out


def fetch_remotive(keyword: str = "", limit: int = 100) -> list[dict[str, Any]]:
    url = "https://remotive.com/api/remote-jobs?limit=" + str(max(10, min(200, limit)))
    try:
        data = _get_json(url)
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for row in data.get("jobs") or []:
        loc = str(row.get("candidate_required_location") or "Worldwide").strip()
        out.append(
            {
                "source": "remotive",
                "company": str(row.get("company_name") or "").strip(),
                "title": str(row.get("title") or "").strip(),
                "location": loc,
                "is_remote": True,
                "department": str(row.get("category") or ""),
                "employment_type": str(row.get("job_type") or ""),
                "posted_at": str(row.get("publication_date") or "")[:10],
                "salary_text": str(row.get("salary") or "").strip(),
                "apply_url": str(row.get("url") or ""),
                "job_id": f"rm:{row.get('id', '')}",
            }
        )
    return out


def fetch_arbeitnow() -> list[dict[str, Any]]:
    try:
        data = _get_json("https://www.arbeitnow.com/api/job-board-api")
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for row in data.get("data") or []:
        loc = str(row.get("location") or "").strip()
        tags = row.get("tags") or []
        jtypes = row.get("job_types") or []
        out.append(
            {
                "source": "arbeitnow",
                "company": str(row.get("company_name") or "").strip(),
                "title": str(row.get("title") or "").strip(),
                "location": loc,
                "is_remote": bool(row.get("remote")) or _is_remote_text(loc),
                "department": ", ".join(str(t) for t in tags[:4]),
                "employment_type": ", ".join(str(t) for t in jtypes[:2]),
                "posted_at": _iso_from_ms(row.get("created_at")),
                "salary_text": "",
                "apply_url": str(row.get("url") or ""),
                "job_id": f"an:{row.get('slug', '')}",
            }
        )
    return out


def search_jobs(
    sources: list[str] | None = None,
    keyword: str = "",
    remote_only: bool = False,
    location_filter: str = "",
    greenhouse_slugs: list[str] | None = None,
    lever_slugs: list[str] | None = None,
    ashby_slugs: list[str] | None = None,
    max_jobs: int = 50,
    include_markdown: bool = True,
) -> list[dict[str, Any]]:
    wanted_sources = {s.strip().lower() for s in (sources or DEFAULT_SOURCES) if s.strip()}
    gh = [s.strip() for s in (greenhouse_slugs or DEFAULT_GREENHOUSE_SLUGS) if s.strip()]
    lv = [s.strip() for s in (lever_slugs or DEFAULT_LEVER_SLUGS) if s.strip()]
    ab = [s.strip() for s in (ashby_slugs or DEFAULT_ASHBY_SLUGS) if s.strip()]

    tasks: list[tuple[Any, tuple[Any, ...]]] = []
    if "greenhouse" in wanted_sources:
        for s in gh:
            tasks.append((fetch_greenhouse, (s,)))
    if "lever" in wanted_sources:
        for s in lv:
            tasks.append((fetch_lever, (s,)))
    if "ashby" in wanted_sources:
        for s in ab:
            tasks.append((fetch_ashby, (s,)))
    if "remotive" in wanted_sources:
        tasks.append((fetch_remotive, (keyword, 100)))
    if "arbeitnow" in wanted_sources:
        tasks.append((fetch_arbeitnow, ()))

    all_jobs: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(fn, *args) for fn, args in tasks]
        for f in futs:
            try:
                all_jobs.extend(f.result())
            except Exception:
                continue

    kw = (keyword or "").strip().lower()
    loc_f = (location_filter or "").strip().lower()
    filtered: list[dict[str, Any]] = []
    seen: set[str] = set()
    for job in all_jobs:
        if not job.get("title"):
            continue
        if remote_only and not job.get("is_remote"):
            continue
        if loc_f and loc_f not in (job.get("location") or "").lower():
            continue
        if kw:
            hay = " ".join(
                [job.get("title", ""), job.get("company", ""), job.get("department", ""), job.get("location", "")]
            ).lower()
            if kw not in hay:
                continue
        dedupe_key = f"{job.get('company','').lower()}|{job.get('title','').lower()}|{job.get('location','').lower()}"
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        if include_markdown:
            job["markdown_summary"] = _fmt_md(job)
        filtered.append(job)

    filtered.sort(key=lambda r: r.get("posted_at") or "", reverse=True)
    return filtered[: max(1, min(500, int(max_jobs)))]


def _cli() -> int:
    ap = argparse.ArgumentParser(description="Live CLI test for Zero-Block Tech & Remote Jobs ATS API.")
    ap.add_argument("--keyword", default="engineer")
    ap.add_argument("--remote", action="store_true")
    ap.add_argument("--max-jobs", type=int, default=15)
    args = ap.parse_args()

    jobs = search_jobs(keyword=args.keyword, remote_only=args.remote, max_jobs=args.max_jobs)
    by_src: dict[str, int] = {}
    for j in jobs:
        by_src[j["source"]] = by_src.get(j["source"], 0) + 1
    print(
        json.dumps(
            {
                "count": len(jobs),
                "by_source": by_src,
                "sample": jobs[:5],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
