[![Poetry · RFC 9457](https://raw.githubusercontent.com/terminalsin/poetry-rfc-9457-plugin/master/assets/header.png)](#install)

[![Poetry 2.2–2.5](https://img.shields.io/badge/Poetry-2.2%E2%80%932.5-35658F?style=flat-square&logo=poetry&logoColor=white&labelColor=242424)](https://github.com/terminalsin/poetry-rfc-9457-plugin/blob/master/pyproject.toml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-35658F?style=flat-square&logo=python&logoColor=white&labelColor=242424)](https://github.com/terminalsin/poetry-rfc-9457-plugin/blob/master/pyproject.toml)
[![PEP 847](https://img.shields.io/badge/PEP-847-50545B?style=flat-square&labelColor=242424)](https://peps.python.org/pep-0847/)
[![RFC 9457](https://img.shields.io/badge/RFC-9457-50545B?style=flat-square&labelColor=242424)](https://www.rfc-editor.org/rfc/rfc9457.html)
[![License MIT](https://img.shields.io/badge/License-MIT-50545B?style=flat-square&labelColor=242424)](https://github.com/terminalsin/poetry-rfc-9457-plugin/blob/master/LICENSE)

When a package index rejects a request, this plugin prints the server’s explanation in your terminal and CI logs.

> **Release blocked** — demo 1.0 is 2 days old. Minimum age is 7 days.

## Table of Contents

- [Install](#install)
  - [With Poetry](#with-poetry)
  - [With pipx](#with-pipx)
  - [Verify the installation](#verify-the-installation)
- [Demo](#demo)
- [CI](#ci)
  - [Pin the plugin to a version](#pin-the-plugin-to-a-version)
- [Troubleshooting](#troubleshooting)
  - [Missing error details](#missing-error-details)
  - [Package index response format](#package-index-response-format)
  - [Disable or remove the plugin](#disable-or-remove-the-plugin)

## Install

Choose the command that matches how you installed Poetry.

### With Poetry

```sh
poetry self add poetry-rfc-9457-plugin
```

### With pipx

```sh
pipx inject poetry poetry-rfc-9457-plugin
```

### Verify the installation

Run `poetry self show plugins` and look for `poetry-rfc-9457-plugin`.

Rerun the command that failed, such as `poetry install` or `poetry lock`. The plugin needs no project configuration and makes no extra requests.

## Demo

Both runs hit the same local index and exit with code `1`. The second run shows why the index blocked the release.

![Poetry lock with plugins disabled shows only HTTP 451. With the plugin, Poetry also shows the seven-day minimum release age.](https://raw.githubusercontent.com/terminalsin/poetry-rfc-9457-plugin/master/assets/poetry-lock.gif)

## CI

Install the plugin before the dependency step and capture **stderr**.

### Pin the plugin to a version

```sh
poetry self add poetry-rfc-9457-plugin==0.1.0
```

## Troubleshooting

### Missing error details

- Run `poetry self show plugins` in the failing environment. Look for `poetry-rfc-9457-plugin` and check that the command runs without `--no-plugins`.
- Check that your index or proxy preserves the error body and its `application/problem+json` media type. The plugin ignores empty bodies, plain `application/json` and documents over 64 KiB.
- An index that silently filters versions and returns HTTP 200 provides no error to display.
- The plugin covers configured HTTP sources and PyPI’s file host. Direct links to other hosts may use a separate session.

### Package index response format

Return an HTTP error with a string `title`, `detail`, or both. Keep secrets out of these fields because they appear in logs.

```http
HTTP/1.1 451 Unavailable For Legal Reasons
Content-Type: application/problem+json

{
  "type": "https://example.org/policy",
  "title": "Release blocked",
  "status": 451,
  "detail": "demo 1.0 is 2 days old. Minimum age is 7 days."
}
```

See the [Simple Repository API error format](https://packaging.python.org/en/latest/specifications/simple-repository-api/#simple-repository-api-error-responses) and [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html).

### Disable or remove the plugin

For one run, `poetry --no-plugins install` disables all plugins.

To remove this plugin, run `poetry self remove poetry-rfc-9457-plugin` or `pipx uninject poetry poetry-rfc-9457-plugin`, depending on how you installed it.
