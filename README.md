[![RFC 9457 for Poetry — See why a package was blocked, right in your terminal.](assets/header.png)](#quick-start)

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> &nbsp;·&nbsp;
  <a href="#demo"><strong>Demo</strong></a> &nbsp;·&nbsp;
  <a href="#ci"><strong>CI</strong></a> &nbsp;·&nbsp;
  <a href="#troubleshooting"><strong>Troubleshooting</strong></a>
</p>

A package index says **HTTP 451**. Should you wait, try another version, or ask for access?
This plugin prints the explanation the index sent with the error.

> **Release blocked** — demo 1.0 is 2 days old. Minimum age is 7 days.

## Quick start

**Five minutes** · Poetry 2.2–2.5 · Python 3.10+ running Poetry

### 1. Install and verify

Using pipx? Expand the pipx instructions below. Otherwise, copy both lines to install the plugin for all your Poetry projects.

```sh
poetry self add git+https://github.com/terminalsin/poetry-rfc-9457-plugin.git
poetry self show plugins
```

Look for **`poetry-rfc-9457-plugin`** in the list.

<details>
<summary><strong>I installed Poetry with pipx</strong></summary>

```sh
pipx inject poetry git+https://github.com/terminalsin/poetry-rfc-9457-plugin.git
poetry self show plugins
```

</details>

### 2. Run your usual command

From your project directory, rerun the command that failed.

```sh
poetry install
```

Already troubleshooting `poetry lock`? Rerun that instead. The plugin works automatically, with no project configuration or extra HTTP requests.

### 3. Read the reason

On failure, look for a line with the repository host, HTTP status and the server's explanation. In the example above, you could choose an older release or wait five days.

**Nothing extra appeared?** The index needs to send a supported error body. [Check the response format](#troubleshooting).

## Demo

The same local index rejects both requests. The first run disables plugins. The second shows the reason. Both exit with code `1`.

![Poetry lock with plugins disabled shows only HTTP 451. With the plugin, Poetry also shows the seven-day minimum release age.](assets/poetry-lock.gif)

## CI

Install the plugin once in the environment that runs Poetry, before the dependency step. Keep the existing install command and capture **stderr** in your job logs. Retries and exit codes stay the same.

<details>
<summary><strong>Pin the plugin to a commit</strong></summary>

This example pins the tested 0.1.0 implementation. Quote the URL so your shell passes the revision to Poetry.

```sh
poetry self add "git+https://github.com/terminalsin/poetry-rfc-9457-plugin.git#98c2deb5c1d525743c630b4e3b92114d6fa18cdc"
```

</details>

## Troubleshooting

<details>
<summary><strong>Which responses work?</strong></summary>

The index or file server must return an HTTP error with `Content-Type: application/problem+json` and a string `title`, `detail`, or both. Here is the response used in the demo.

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

The same format works for other HTTP errors, including expired credentials and access restrictions. Keep secrets out of server messages because they appear in logs.

</details>

<details>
<summary><strong>Why do I still see only the original error?</strong></summary>

- Run `poetry self show plugins` in the same environment as the failing job. Check that the job doesn't pass `--no-plugins`.
- Check that your registry or proxy preserves the error body and media type. Plain `application/json`, empty responses and documents over 64 KiB are ignored.
- A source that silently filters versions can return HTTP 200. There's no error message to display in that case.
- The plugin covers configured HTTP sources and PyPI's file host. A direct link to a different, unconfigured host may use a separate session.

</details>

<details>
<summary><strong>How do I disable or remove it?</strong></summary>

For one run, use `poetry --no-plugins install`. This disables **all** Poetry plugins for that command.

To remove just this plugin, use the command matching your installation method.

```sh
poetry self remove poetry-rfc-9457-plugin
```

For pipx, run `pipx uninject poetry poetry-rfc-9457-plugin`.

</details>

<details>
<summary><strong>How do I run the tests?</strong></summary>

From a checkout in a fresh virtual environment, run

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

The CLI tests run Poetry against a local index, including a blocked wheel download with an existing lockfile.

</details>

---

[PEP 847](https://peps.python.org/pep-0847/) · [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html) · [Poetry plugins](https://python-poetry.org/docs/plugins/) · [Upstream support](https://github.com/python-poetry/poetry/issues/11360)
