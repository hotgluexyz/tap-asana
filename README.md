# tap-asana

Scoped Asana extraction built from the Hotglue Singer tap cookiecutter using
`hotglue-singer-sdk`. This demo tap leaves the upstream legacy tap unchanged.

## Streams and scope

| Stream | Endpoint | Key | Replication |
| --- | --- | --- | --- |
| projects | Portfolio items, project details and task counts | gid | Full table |
| users | Workspace users | gid | Full table |

Projects include typed custom fields, owner, dates, permalink, latest status and
completion counts. Full refresh is intentional: completing a task need not change
the project's `modified_at`. Non-project portfolio items are ignored. Pagination
uses Asana's `next_page.offset`, 100 items per page. GET requests retry up to five
attempts, honoring `Retry-After` with exponential jitter otherwise.

## Configuration

| Setting | Required | Description |
| --- | --- | --- |
| access_token | Yes | Sensitive Asana personal access token |
| workspace_gid | Yes | Workspace whose users are extracted |
| portfolio_gid | Yes | Portfolio limiting the extracted projects |

The API host is fixed to `https://app.asana.com/api/1.0`.
Keep real configuration, catalogs, and output under ignored `.secrets/`.

## Development

Requires Python 3.10 and pins `hotglue-singer-sdk==1.0.56`.

```bash
uv venv --python 3.10 --seed .venv
uv pip install --python .venv/bin/python -e . pytest ruff
.venv/bin/tap-asana --config /path/to/private/config.json --discover
.venv/bin/tap-asana --config /path/to/private/config.json --catalog /path/to/catalog.json
.venv/bin/pytest
```

Environment configuration is supported with `--config=ENV`; see `.env.example`.
API reference: https://developers.asana.com/docs.
