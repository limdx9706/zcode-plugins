# Bruno CLI Plugin

[中文文档](./README_CN.md)

This plugin is a lightweight Skill wrapper around the official Bruno CLI (`bru`, npm `@usebruno/cli`). It drives the user's locally installed CLI and collection folders and bundles no CLI binary, credentials, an MCP server, or a remote service.

Wrapper maintained by lidongxin; this is not a Bruno (usebruno) publication. Bruno is MIT-licensed open source — upstream CLI, documentation, and trademarks remain attributed to their respective owners.

## Quick setup

Run `/bruno:setup`. Reuse an installed CLI first: verify with `command -v bru && bru --version` (install is `npm install -g @usebruno/cli`; official Docker image `usebruno/cli` covers headless hosts). The CLI has no login, no service port, and no daemon — a collection is just a plain-text folder on disk (`bruno.json` + `*.bru`, or `opencollection.yml` + `*.yml` for the OpenCollection format; the CLI runs both). Verify with one harmless read-only run — `bru run "<request>" --env <env> --reporter-json /tmp/bru-check.json` — and call success only when the report shows a 2xx `response.status`: without assertions, even a connection failure is reported as PASS with exit code 0.

## Skills

| Skill | Entry | Purpose |
| --- | --- | --- |
| `setup` | `/bruno:setup` | Check or install the CLI, locate the collection and environments, run one read-only verification |
| `cli` | Context-triggered | Run requests/folders, select environments, capture reports, import OpenAPI/WSDL, generate collection docs |

## Safety boundary

- The default output is a summary table on stdout (error lines go to stderr) and contains no response bodies; parse `--reporter-json` for status and body.
- `PASS / exit 0` does not mean the API call succeeded when requests carry no test/assertion blocks; judge by `response.status` in the report.
- Always run from the collection root; map the user's environment name (e.g. 测试01 / 测试02) to a real `environments/<name>.yml` before running.
- Requests that mutate shared test environments (mock data, payment callbacks) need the target environment and the request list confirmed first; read-only queries run directly. Prefer `--env-var` overrides over editing collection files.
- Report JSON contains full headers and bodies; extract only the fields the user needs, and keep secrets and internal hosts out of logs and reports.

## Upstream documentation

- [Bruno CLI](https://docs.usebruno.com/bru-cli/overview)
- [Bruno](https://github.com/usebruno/bruno)
- [Official MCP (very early, 0.1.0)](https://github.com/usebruno/mcp)

Open a new ZCode session after enabling or updating the plugin so the Skill catalog is refreshed.
