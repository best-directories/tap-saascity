# tap-saascity

Zero-dependency [Singer](https://www.singer.io/) / [Meltano](https://meltano.com/) extractor (`tap-saascity`) for **[SaaSCity](https://saascity.io)** — extracts SaaSCity's verified 1,600+ startup, SaaS, and AI launch directories dataset (`directories`) and community launch leaderboard (`leaderboard`) via SaaSCity's keyless Streamable HTTP **Model Context Protocol (MCP)** API (`https://saascity.io/api/mcp`).

- **SaaSCity Homepage:** [https://saascity.io](https://saascity.io)
- **MCP Server Documentation:** [https://saascity.io/mcp](https://saascity.io/mcp)
- **Dataset Benchmark:** [https://saascity.io/best-saas-directories](https://saascity.io/best-saas-directories)

## Capabilities

- `catalog`
- `discover`
- `state`
- `about`

## Settings

| Setting | Type | Default | Description |
| --- | --- | --- | --- |
| `api_url` | `string` | `https://saascity.io` | Base URL for the SaaSCity keyless MCP API |
| `category` | `string` | `null` | Optional directory category (`SaaS Tools`, `AI Tools`, `Developer Tools`, etc.) |
| `min_dr` | `integer` | `0` | Minimum Ahrefs Domain Rating (0–100) |
| `dofollow_only` | `boolean` | `false` | Filter to verified `dofollow` directories only |

## Install & Usage

```bash
pip install git+https://github.com/best-directories/tap-saascity.git@v0.1.0
tap-saascity --about --format=json
tap-saascity --discover > catalog.json
tap-saascity --catalog catalog.json
```

## License

MIT — see [LICENSE](LICENSE).
