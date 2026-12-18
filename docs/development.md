# Development

## Development

- `parse.py`, `models.py` and `api.py` have no Home Assistant import, so `tests/test_parse.py`, `tests/test_api.py` and `tests/test_throughput.py` (with `throughput.py`) run on a bare interpreter against saved real HTML (`tests/fixtures/`, with the household's WAN IP, MAC and serial replaced by documentation placeholders) and against aiohttp's real cookie jar.
- The Home Assistant layer is under `tests/ha/` and runs in the GitHub Tests workflow on every push, alongside `mypy --strict` with Home Assistant installed, hassfest and the HACS action.
- Coverage is measured over both suites into one file (the pure suite with `--cov`, then `tests/ha` with `--cov-append`) and the run fails below 95%. Measuring only the Home Assistant suite understates it, because those tests mock the client the pure suite exercises.
- `python tools/validate_local.py` runs the offline checks (manifest, translations, actions, icons, exception keys, the quality scale against the pinned rule list) before a push. It also fails on a development host named anywhere in the published tree, not only in `manifest.json`; `tools/_netblocks.py` pins the address space it refuses, and `ATT_ROUTER_DEV_HOSTNAMES` gives it the host names to refuse as well. A run without that variable checks addresses and URLs only and says so. The scan reads every file `git ls-files` reports except `tools/_netblocks.py` and the ones whose bytes do not decode as text, so extension is not what decides membership. The address matcher is fired on a control line first, and the name matcher too when names were given, so a clean result means the scan matched something.
- `python tools/make_brand.py` regenerates the brand images.
