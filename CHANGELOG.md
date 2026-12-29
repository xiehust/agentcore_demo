# Changelog

All notable changes to this repository are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- `36-mcp-credential-proxy`: per-user MCP credential proxy — a Gateway REQUEST interceptor looks up each user's credential by JWT `sub` (DynamoDB + KMS envelope encryption) and injects it as a request header, so the Runtime agent never holds it. Covers Feishu (bring-your-own app, OAuth with PKCE, single-use refresh token handling) and a static API key service, with a localhost web UI, unit tests, end-to-end checks and cleanup.
- `34-relationship-agent-memory`: relationship-centric agent memory demo — async extraction of people, relations and events into a bi-temporal Neptune Analytics graph, answers ranked by validity, closeness and relevance, cascading "forget a person" deletion across graph, index and AgentCore Memory with an audit trail; includes a portal, a deck and an architecture doc.
- `31-runtime-privileged-mode`: Runtime instances privileged mode demo — the agent starts dockerd in its session, runs Postgres 16 and Redis 7 containers and passes 5 pytest integration tests; a standard-mode runtime from the same image is the control (apt and dockerd fail).
- `29-gateway-interceptor-search-routing`: Probe semgrep fixes — `mcp_client.py` calls `raise_for_status()`; intentional waits annotated with `nosemgrep: arbitrary-sleep`.
- `29-gateway-interceptor-search-routing`: pinned `requirements.txt`; probe scripts use `requests` and accept only https URLs; the interceptor no longer logs user queries (Holmes CSR findings).
- `29-gateway-interceptor-search-routing`: `harness_demo.py`, an AgentCore Managed Harness (GPT-6.1 Terra) that uses the routing Gateway for Chinese and English search.
- `29-gateway-interceptor-search-routing`: Bocha as a Chinese search route (`--cn-provider bocha`); generic `probe_mcp.py`. The mock Exa Lambda and target are removed.
- `29-gateway-interceptor-search-routing`: AnySearch as the default Chinese search route (key in AgentCore Identity, `Bearer` header injected by the Gateway, Markdown results normalized); `deploy.py --cn-provider mock|exa|anysearch` selects the route.
- `29-gateway-interceptor-search-routing`: AgentCore Gateway interceptor that routes web search by query language (English to AgentCore Web Search, Chinese to Exa), exposes a single search tool and normalizes both result formats.
- `25-patch-manager-china`: Patch Manager on-call agent on AgentCore (China regions).
- `26-runtime-dsh`: cold-start and first-message benchmark for a DeepSeek Harness (`dsh headless`) agent on AgentCore Runtime platform V2 (snapshot restore), with a page-pin optimization (sample code included) and a local Docker baseline.
- `CONTRIBUTING.md` with a how-to-build section.
- FAQ section and directory index in `README.md`.

### Fixed

- `34-relationship-agent-memory`: `cleanup.sh` releases the Elastic IP only after the NAT gateway is gone (with retries), keeps the Lambda role until its network interfaces are released, checks every item at the end and exits non-zero when something is left. Tested with a simulated `aws` command only.
- `16-shared-runtime-microvm`: `infra/destroy.sh` empties all object versions before deleting the bucket (still only with `DELETE_BUCKET=1`), deletes the Lambda and Runtime log groups, checks every item at the end and exits non-zero when something is left. Tested with a simulated `aws` command only.

### Changed

- `README.md` is now written in Chinese.
