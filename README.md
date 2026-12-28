# Zero-Block Tech & Remote Jobs API (Greenhouse, Lever, Ashby, Remotive & Arbeitnow)

**Tired of broken LinkedIn & Indeed scrapers hitting CAPTCHAs and 403 blocks?**
This zero-browser, zero-proxy aggregator pulls **real-time, clean JSON openings directly from official ATS & remote job APIs**:
- **Greenhouse** (custom company slugs or curated default tech leaders: Stripe, Anthropic, Databricks, Figma, Cloudflare, Coinbase, Discord)
- **Lever** (custom slugs or Palantir, Plaid, Spotify)
- **Ashby** (custom slugs or OpenAI, Linear, Notion, Ramp)
- **Remotive** (global remote roles)
- **Arbeitnow** (European & remote tech jobs)

Built for **recruiting agencies, B2B sales hiring-signal workflows, AI job-matching agents, n8n, Clay, and MCP**.

## Example Input
```json
{
  "sources": ["greenhouse", "lever", "ashby", "remotive", "arbeitnow"],
  "keyword": "engineer",
  "remoteOnly": true,
  "maxJobs": 50,
  "includeMarkdownSummary": true
}
```

## Normalized Output Fields
- `source`, `company`, `title`, `location`, `is_remote`
- `department`, `employment_type`, `posted_at`, `salary_text`
- `apply_url`, `job_id`, `markdown_summary`

## Planned Pay-Per-Event Pricing
- `actor-start`: `$0.001` per run (`$1.00 / 1,000`)
- `job-record`: `$0.002` per normalized job returned (`$2.00 / 1,000`)
