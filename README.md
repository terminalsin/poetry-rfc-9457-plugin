# Poetry RFC 9457 plugin

See why a package source rejected a request when `poetry lock` or `poetry install` fails.

```text
packages.example.org returned HTTP 451: Release blocked: demo 1.0 is 2 days old. Minimum age is 7 days.
```

## Install

Install the plugin in Poetry's own environment. For Poetry 2.2–2.5 running on Python 3.10 or newer, run

```sh
poetry self add git+https://github.com/terminalsin/poetry-rfc-9457-plugin.git
poetry self show plugins
```

If you installed Poetry with pipx, use `pipx inject poetry git+https://github.com/terminalsin/poetry-rfc-9457-plugin.git` instead.

Run your usual Poetry commands. To compare behavior for one command, run `poetry --no-plugins lock`. To uninstall, use `poetry self remove poetry-rfc-9457-plugin` or `pipx uninject poetry poetry-rfc-9457-plugin`.

## How it works

The plugin reads [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html) errors from the original HTTP response, following [PEP 847](https://peps.python.org/pep-0847/). The source must return an HTTP error with `Content-Type: application/problem+json` and a string `title` or `detail`.

```json
{
  "type": "https://example.org/policy",
  "title": "Release blocked",
  "status": 451,
  "detail": "demo 1.0 is 2 days old. Minimum age is 7 days."
}
```

On failure, the plugin writes the latest message per host and path to stderr. It adds no requests and leaves Poetry's retry policy and exit code unchanged. Messages come from the server, so keep secrets out of them.

It covers configured HTTP package sources, including explicit sources, and PyPI's file host. A download linked directly to a separate, unconfigured host can use a different session. Errors without a response body, ordinary JSON and documents over 64 KiB are ignored.

## Test

From a checkout, run the following in a clean virtual environment.

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

The CLI tests use the installed plugin and a local index. They exercise resolution and a wheel download with an existing lockfile.
