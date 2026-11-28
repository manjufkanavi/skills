---
topic: Best MCP tools for Reddit and Discord
source: deep-research run 20261128-112418 (148 unique pages: reddit + discord MCP landscape, all sources read Nov 28 2026)
---

# Best MCP Tools for Reddit and Discord (2026)

## 1. Executive Summary

**Bottom line.** There is no official Discord MCP server and no API-key-free Reddit MCP server anymore. Reddit's 2026 access tightening (logged-out `.json` returns 403 since May 2026; new API access requests stop Oct 31 2026; RSS ends Nov 13 2026) broke most open-source Reddit servers. The landscape splits cleanly:

- **Reddit** — hosted, independent-pipeline servers are the only ones that keep working (BigIdeasDB, Prowlo, Redditapis). Open-source local servers still work if you have credentials (Reddit Buddy, jordanburke/reddit-mcp-server). Anything built on anonymous endpoints is dead.
- **Discord** — no vendor-built server exists. PaSympa/discord-mcp (100 tools) leads on adoption/maintenance; cappyeo/discord-mcp (222 tools) for maximum typed coverage; MCPBundles / Enterpret for hosted OAuth / analyzed feedback intelligence.

**Recommendations at a glance:**
- Reddit, production/commercial: **Prowlo** (semantic search, filtering, $19/mo) or **BigIdeasDB** (no key, read-only, $49/mo or $399 lifetime).
- Reddit, local/free: **reddit-mcp-buddy** (6 tools, no key for browsing) — only for quick experiments; its no-key mode rides RSS, which ends Nov 13, 2026.
- Reddit, write (post/edit/delete): **jordanburke/reddit-mcp-server** (25 tools) — reads need a client id + secret, writes need your username/password.
- Discord, general multi-guild management: **PaSympa/discord-mcp**.
- Discord, maximum typed tool coverage: **cappyeo/discord-mcp**.
- Discord, hosted/safe: **MCPBundles** (OAuth, per-workspace scoping) or **Enterpret Wisdom** (analyzed feedback, revenue-weighted).
- Discord, least-privilege audits: **j-256/guildcontrol**.

## 2. The setting: why Reddit MCP changed in 2026

Reddit's API rules tightened across 2026:

- **Late 2025** — self-service app creation closed; new apps need manual approval.
- **Late May 2026** — logged-out `.json` endpoints return **403**; even `old.reddit.com` and unauthenticated `api.`/`oauth.` subdomains block. Reddit's `robots.txt` disallows every crawler on every path.
- **Oct 31, 2026** — new public API access requests are no longer accepted.
- **Nov 13, 2026** — Reddit stops supporting RSS feeds.

Consequence: every Reddit MCP server that read anonymous JSON (adhikasp `mcp-reddit`, Hawstein `mcp-server-reddit`, achetronic, GeLi2001, Arindam200) is degraded or broken. Servers on the official Data API still work but inherit limits, per-call pricing (~$0.24 per 1,000 reads) and commercial-use terms.

## 3. Reddit MCP servers, ranked

### 1. BigIdeasDB (hosted, no key, read-only) — best for no-key reliability
- **Tools:** search_reddit, fetch_subreddit, fetch_post_comments, fetch_reddit_json. 13 other data sources in the same MCP.
- **How it works:** proprietary session-based data layer; fetches run through your own Chrome via the Reddit Connector (Chrome Web Store, Oct 19 2026).
- **Works in:** Claude, Claude Code, ChatGPT, Cursor, VS Code, Windsurf, any hosted MCP client.
- **Cost:** Pro $49/mo or $399 lifetime (code SAVE20). No Reddit app or OAuth needed; returned data Oct 24 2026 while anonymous calls returned 403.
- **Trade-off:** read-only; Chrome dependency; paid.

### 2. Prowlo (hosted, independent pipeline) — best for production / commercial Reddit data
- **Tools:** `search_dataset`, `social_search`, `social_get_post`, `keyword_monitor_create`, `research_get`, watcher/alert controls — the agent can set up the whole monitoring operation.
- **How it works:** never touches Reddit's endpoints; independent data pipeline with filtering, ranking, embeddings (semantic search).
- **Works in:** Claude, Claude Code, Cursor, Cline over streamable HTTP at `https://api.prowlo.com/mcp` (one OAuth connect or JSON block).
- **Cost:** free 14-day trial, then $19/mo flat (Scale $79/mo, Team from $299/mo).
- **Trade-off:** paid; Reddit-only.

### 3. Redditapis (redditapis-mcp) — best for broad reads without a Reddit app
- **Tools:** 76 — 40 Reddit reads + monitors/webhooks + 17 account actions + 5 credit/feedback tools.
- **How it works:** local `npx -y redditapis-mcp@latest` or hosted OAuth at `https://api.redditapis.com/mcp` (hosted carries everything except the 6 account-reader tools that need your own cookies).
- **Cost:** $0.0015/read; $0.50 signup credit (~333 reads); no Reddit developer app required.
- **Trade-off:** pay-per-call; fewer controls than Prowlo.

### 4. reddit-research-mcp (dialog-tools / king-of-the-grackles) — best open option for research
- Hosted remote endpoint; **no Reddit credentials from you**; semantic search across 20,000+ indexed subreddits with citation tracking; built on PRAW + Descope OAuth.
- **Trade-off:** still rides Reddit's official API (rate limits, commercial-use terms); Reddit-only.

### 5. Reddit Buddy MCP (karanb192/reddit-mcp-buddy) — best zero-setup local option
- Local (npx), read-only, ~854–908 stars; 6 tools: `browse_subreddit`, `search_reddit`, `get_post_details`, `user_analysis`, `reddit_explain` — Glama graded its tool descriptions A.
- Browsing works without keys (RSS-backed); search/comments/user analysis need a client id + secret (~10 req/min anonymous; 60/min with id+secret; 100/min with all four).
- **Trade-off:** no-key mode ends Nov 13 2026 (RSS); ~10 req/min; no filtering or semantic search.

### 6. reddit-mcp-server (jordanburke) — best for read *and* write
- Local (npx), 288–338 stars; 10 read tools + 25 write tools (`create_post`, `reply_to_post`, `edit_post`, `delete_post`, save/unsave).
- Reads need `REDDIT_CLIENT_ID` + `REDDIT_CLIENT_SECRET`; writes additionally need your Reddit username and password. Safe mode available; still the rare server that posts.
- **Trade-off:** posting carries account-ban risk; needs approved credentials; local only.

### Other options worth knowing
- **ChatterAPI** (hosted, one key, Reddit + X): Reddit read-only, X reads.
- **Activepieces** (hosted/self-hosted, OAuth 2.0): 10 Reddit tools (retrieve/get/create post, comment, edit, delete, custom call).
- **StackOne** (hosted): 57 Reddit actions incl. search, subreddits, inbox; managed OAuth + prompt-injection scanning.
- **Adhikasp/mcp-reddit** (433 stars, May 2025) and **Hawstein/mcp-server-reddit** (184 stars, Jun 2026): built on anonymous access — broken by the May 2026 403.
- **Arindam200 / GeLi2001 / achetronic**: PRAW/official-API-based; needs an app; same 2026 risk for new users.

**Quick comparison**

| Server | Hosted? | Needs Reddit app? | Read | Write | Semantic | Last commit |
|---|---|---|---|---|---|---|
| BigIdeasDB | Yes (Chrome Connector) | No | Yes | No | No | Oct 19 2026 |
| Prowlo | Yes | No | Yes | No | Yes | active |
| Redditapis | Local + hosted | No | Yes | 17 acct actions | No | active |
| reddit-research-mcp | Yes | No (managed) | Yes | No | Yes | active |
| reddit-mcp-buddy | Local | Optional (reads) | Yes | No | No | Aug 17 2026 |
| reddit-mcp-server (jordanburke) | Local | Yes (reads + writes) | Yes | Yes | No | Sep 27 2026 |
| ChatterAPI | Yes | No | Yes | — | No | active |
| Activepieces | Cloud/self-host | OAuth | Yes | Yes | — | Oct 2026 |
| StackOne | Yes | No (OAuth) | Yes | Yes | — | active |

## 4. Discord MCP servers, ranked

No official Discord MCP exists. All community servers use a bot token with static credentials and no OAuth; a 2026 review of ~7,000 public MCP servers found only 8.5% use OAuth and 41% require no authentication at all. Choose accordingly.

### 1. PaSympa/discord-mcp — best overall for multi-guild management
- 100 tools (messages, channels, roles, permissions, moderation, forums, webhooks, scheduled events, invites, DMs, embeds); tool descriptions graded **A**; 39 stars, 942 npm downloads/wk, 235 commits in 12 weeks; last commit 3 days ago; Glama score 80.9.
- Needs a bot token with Server Members Intent + Message Content Intent, Node 22+ via npx.

### 2. cappyeo/discord-mcp — most typed Discord coverage
- 222 tools (messages, channels, roles, emojis, stickers, permission operations); Glama score high (community favourite, active).
- Best when the agent needs deep typed operations across a server.

### 3. goul4rt/mcp-discord — most complete open-source (80+ tools)
- JDA-based server with 80+ tools; but last commit 171 days ago — use only if you want to maintain it.

### 4. MCPBundles Discord — best hosted / OAuth-secured option
- Hosted bundle with OAuth, per-workspace scoping; messages, threads, reactions, pins for workflow automation.
- **Best for:** hosted automation with better credential handling than any local server.

### 5. Enterpret Wisdom MCP Server — best for community-feedback analysis
- Ingests Discord (plus 50+ other channels), categorizes with an adaptive taxonomy, ties messages to accounts/ARR via a customer context graph.
- Best for: teams that want deduped, revenue-weighted feedback — not just raw message access.

### 6. Other notable options
- **Graphlit** — RAG over Discord + other sources (Slack, GitHub, etc.) with citations; better cross-channel context than a Discord pipe.
- **Apify** — scrape Discord bulk data into your own pipeline; max DIY.
- **j-256/guildcontrol** — least-privilege reads/audits; explicit scope policy file.
- **socialclaw (ndesv21)** — cross-post/schedule Discord announcements across platforms.
- **SaseQ/discord-mcp** — 611 stars, JDA-based HTTP `/mcp` (Docker, port 8085); good for controlled bot-control.
- **jonasgantner/discord-mcp** — 66 tools; +**bookedsolidtech/discord-ops** — agency-grade multi-guild ops.
- **reduck-ai/discord-mcp** — posts as your own account rather than a bot (chrome-extension session routing); watch security implications.

**Quick comparison**

| Server | Tools | Hosted | Auth | Last commit | Quality signal |
|---|---|---|---|---|---|
| PaSympa/discord-mcp | 100 | No (local) | Bot token | 3 days ago | Glama 80.9, A-grade tool descriptions |
| cappyeo/discord-mcp | 222 | No (local) | Bot token | active | Community favourite |
| goul4rt/mcp-discord | 80+ | No (local) | Bot token | 171 days ago | Stale |
| MCPBundles Discord | — | Yes | OAuth | active | Better cred hygiene |
| Enterpret Wisdom | — | Yes | OAuth | active | Analyzed feedback (not raw ops) |
| Graphlit | — | Yes | OAuth | active | Cross-source RAG |
| j-256/guildcontrol | — | No (local) | Bot token | active | Least-privilege audits |
| SaseQ/discord-mcp | JDA | No (local/Docker) | Bot token | 30 days ago | ~79.7 Glama |

## 5. Recommendations by use case

| Goal | Reddit | Discord |
|---|---|---|
| Production / commercial | **Prowlo** or **BigIdeasDB** | **MCPBundles** or **Enterpret** |
| Local, free, quick | **reddit-mcp-buddy** (RSS caveat) | **PaSympa/discord-mcp** |
| Read + write | **jordanburke/reddit-mcp-server** | **cappyeo** or **SaseQ** (bot token) |
| Maximum breadth | **Redditapis** (76 tools) | **cappyeo** (222 tools) |
| Semantic/research | **reddit-research-mcp** | **Graphlit** (cross-source RAG) |
| Audit / least privilege | — | **j-256/guildcontrol** |
| Posts on schedule | **Creator OS** / **Postiz** (Reddit + Discord) | **socialclaw** |

## 6. Watch-outs

- **Reddit write tools = ban risk.** Posting on a schedule is the fastest way to get an account flagged. Keep read-only by default; get human approval for writes.
- **Unauthenticated Reddit access is gone.** Anything listing `.json`-based browsing as the primary mode is marketing — check the last commit and README before trusting it.
- **Discord MCPs leak the bot's permissions.** Bot tokens are readable from process env; restrict the token to read-only channels and narrow intents, and never run community-discord MCPs on production customer data without review.
- **Glama scores weight adoption/maintenance, not fit.** Verify against your actual workload before committing.

## References (top sources, Nov 2026)

- [Best Reddit MCP Server in 2026 (BigIdeasDB ranking, all 8 servers)](https://bigideasdb.com/best-reddit-mcp-servers)
- [The Best Reddit MCP Servers for AI Agents (Prowlo comparison)](https://prowlo.com/blog/best-reddit-mcp-servers)
- [Reddit and X MCP servers compared (ChatterAPI, GitHub stars/commits)](https://chatterapi.com/blog/best-mcp-servers-reddit-x)
- [Reddit MCP: 76 tools, one line (redditapis.com)](https://www.redditapis.com/mcp)
- [Best Reddit automation tools (Reduck)](https://reduck.ai/use-cases/best-reddit-automation-tools)
- [Reddit MCP alternatives (TryGlen)](https://tryglen.com/mcp/servers/reddit/alternatives)
- [Reddit MCP Server for AI Agents — 57 actions (StackOne)](https://www.stackone.com/connectors/reddit/mcp/)
- [Reddit MCP server (Activepieces)](https://www.activepieces.com/mcp/reddit)
- [Best MCP Servers for Discord Community Feedback in 2026 (Enterpret)](https://www.enterpret.com/guides/the-5-best-mcp-servers-for-discord-community-feedback)
- [20 Best Discord MCP Servers, Compared (Glama)](https://glama.ai/mcp/best/discord)
- [20 Best Social Media MCP Servers, Compared (Glama)](https://glama.ai/mcp/best/social-media)
- [Reddit and X MCP: auth, reads and writes (ChatterAPI)](https://chatterapi.com/blog/best-mcp-servers-reddit-x)
- [Which Reddit Marketing Tools Have an MCP Server? 12 Checked](https://communitymentions.com/docs/which-reddit-marketing-service-tools-have-an-mcp-server)
- [Post to Reddit and Discord from Claude (Creator OS)](https://www.creatoros.ca/blog/post-to-reddit-and-discord-from-claude/)
- [12 Social Media MCP Servers Compared (Pallyy)](https://pallyy.com/blog/social-media-mcp-servers)
- [Best Social Media MCP Servers Compared (SocialPilot)](https://www.socialpilot.co/insights/best-social-media-mcp-servers)
- [GitHub — PaSympa/discord-mcp](https://github.com/PaSympa/discord-mcp)
- [GitHub — cappyeo/discord-mcp](https://github.com/cappyeo/discord-mcp)
- [GitHub — karanb192/reddit-mcp-buddy](https://github.com/karanb192/reddit-mcp-buddy)
- [GitHub — jordanburke/reddit-mcp-server](https://github.com/jordanburke/reddit-mcp-server)
- [GitHub — dialog-tools/reddit-research-mcp](https://github.com/dialog-tools/reddit-research-mcp)
- [GitHub — goul4rt/mcp-discord](https://github.com/goul4rt/mcp-discord)
- [GitHub — jonasgantner/discord-mcp](https://github.com/jonasgantner/discord-mcp)
- [GitHub — SaseQ/discord-mcp (Glama listing)](https://glama.ai/mcp/servers/SaseQ/discord-mcp)
- [Reddit MCP Buddy (Glama listing)](https://glama.ai/mcp/servers/karanb192/reddit-mcp-buddy)
- [Reddit MCP Buddy vs reddit-mcp-server (Glama social-media ranking)](https://glama.ai/mcp/best/social-media)
- [r/mcp: Is there a good reliable Discord MCP?](https://www.reddit.com/r/ClaudeAI/comments/1sn2bq8/is_there_a_good_reliable_discord_mcp/)
- [r/mcp: Top MCP servers that actually turn Claude into a productivity machine](https://www.reddit.com/r/mcp/comments/1shby0r/top_mcp_servers_that_actually_turn_claude_into_a/)
- [r/ClaudeCode: Reddit MCP for research](https://www.reddit.com/r/ClaudeCode/comments/1rwsiyf/i_use_claude_code_to_research_reddit_before/)
- [r/mcp: 280+ open source MCP tools](https://www.reddit.com/r/mcp/comments/1jr9c5f/280_open_source_mcp_tools_to_use_with_llms/)
