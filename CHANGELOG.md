# Changelog

All notable changes to this integration are recorded here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the version numbers follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

The newest version below is the version in `manifest.json` and in `const.VERSION`. HACS installs the tagged release rather than the default branch.

## [0.6.0] - 2026-12-18

### Added

- LAN port and Wi-Fi band sensors, behind a new Home network statistics option (off by default): data received and sent for LAN ports 1-4 and the 2.4 GHz and 5 GHz bands, with the total-increasing state class for long-term statistics, and the receive and send throughput of each in Mbit/s, worked out across the gateway's 4 GiB counter wrap and held back after a gateway reboot. Requested in issue #3.

## [0.5.1] - 2026-12-03

### Changed

- The three README screenshots are retaken, and the README's supported-devices table and quality-scale paragraph now match what the repository shows: the BGW210-700 row, which no recorded page backed, is gone, and all seven exempt quality-scale rules are named.
- `gates.toml` lists the lint, format, validation, type-check and test gates the repository's checks run.

## [0.5.0] - 2026-11-16

### Added

- A diagnostic Firmware sensor shows the gateway's software version, read from the same status page as Uptime, so a firmware update appears in its history next to the reboot it causes. Contributed by Matthew Wolter (PR #2).

### Changed

- The device page's firmware follows the gateway: when the version changes, or the gateway reboots, the device's software version is updated without a Home Assistant restart. A status page that leaves the version out never blanks it.

## [0.4.1] - 2026-11-13

### Fixed

- The Uptime sensor now reports the correct number of seconds on gateways that show time since reboot as `DD:HH:MM:SS`. Gateways that report seconds directly continue to work.

## [0.4.0] - 2026-10-30

### Changed

- The first setup screen asks only for the device access code. The gateway's address (`192.168.1.254`) and the certificate check (off) sit in a collapsed Advanced section with their defaults; an error opens it with what was typed, except the code.
- The first setup screen submits with Advanced collapsed: the section key carries no default, so the frontend fills in the address and the certificate check instead of refusing with "Not all required fields are filled in."
- When Home Assistant cannot reach the gateway, the setup shows what to check, keeps the typed code, and Submit tries again, with the address and certificate check on the same screen.
- The last setup step offers the automatic reboot schedule, off, so a schedule can be set without a trip to Configure.
- The integration ships `translations/en.json` alone; `strings.json` is gone and `hacs.json` no longer carries `render_readme`.
- The README opens the repository in HACS and starts the setup with My Home Assistant buttons, and installs from the HACS default store instead of a custom repository.

### Removed

- `tests/winposix.py`, the Windows stand-ins for the test suite. The tests run on Linux.

## [0.3.1] - 2026-10-22

### Changed

- The `att_router_reboot.reboot` action registers as an administrator action, and the Reboot button refuses a press by a signed-in user who is not an administrator. Automations, scripts and the built-in schedule are unaffected.
- The GitHub workflow pins every action to a commit and grants the job token no permissions.

## [0.3.0] - 2026-09-29

### Changed

- The entry is keyed on the gateway's serial number, else its MAC, read from `sysinfo.ha`, not on the host. Entries created on 0.2.x are re-keyed at setup once the serial is read.
- Reconfigure can change the address. The gateway at the new address must report the serial number the entry is keyed on, else the flow aborts with `another_gateway`. The default title follows the address; a renamed title is kept.
- A failed read of `broadbandstatistics.ha` marks the broadband sensors and Internet connection unavailable instead of repeating the previous poll's values. Logged at info once when the page is lost and once when it is back.
- The `scheduled_reboot_failed` repair issue clears when a reboot succeeds by any path, when the schedule is set to Off, and when the entry is removed.
- The README says reconfigure moves the entry to a new address, names the `another_gateway` refusal, and states supported gateways and discovery without dated notes.

### Added

- The `already_in_progress` abort has a string.

## [0.2.1] - 2026-09-16

### Changed

- `hacs.json` declares `"country": ["US"]`. The integration works only against an AT&T residential gateway, and AT&T sells that service only in the United States, so HACS's include rules require the key.
- The licence moves from GPL-3.0-or-later to MIT. No file here derives from a GPL-licensed work. `NOTICE` names the one third-party file, a captured gateway page carrying BSD-licensed md5.js, which keeps its own licence.
- `tools/validate_local.py` fails, rather than notes, when `documentation` or `issue_tracker` in `manifest.json` points at a private, CGNAT, loopback, link-local, reserved, unspecified or unique-local address, at `localhost`, at a `.corp`, `.home`, `.home.arpa`, `.intranet`, `.internal`, `.lan`, `.local` or `.localdomain` name, or at a bare hostname. It also requires `country` in `hacs.json`.
- `tools/validate_local.py` scans every file `git ls-files` reports and fails on a development host named anywhere in one, not only in the manifest. Membership is decided by content, not by extension: the only files skipped are `tools/_netblocks.py` and the ones whose bytes do not decode as text, so a `Makefile`, a `Dockerfile`, a shell script and a `.env.example` are read. Loopback, the unspecified address and `localhost` are allowed there: they name no machine on this network and are ordinary in a socket test. `192.168.1.254` and `10.0.0.1` are allow-listed with the reason on each line. The refused address space is pinned in `tools/_netblocks.py`, which the scan skips because it would otherwise report itself, and the scan fails if that file grows anything beyond the three pinned names. The captured gateway pages under `tests/fixtures/` are in the scan. Development host names are matched too, read from `ATT_ROUTER_DEV_HOSTNAMES` rather than a tracked file, because naming them in a published file is the disclosure the scan exists to prevent; the run prints how many it was given. Without git the scan walks the tree and says so, and fails if it read no files.
- Diagnostics redact the config entry's options with the same key set as its data.
- `tests/winposix.py` runs the suite on a Windows workstation. It stands in for `fcntl` and `resource`, lets `socket.socketpair()` past the harness's socket block for that one call, and puts the suite on the selector event loop, which `aiodns` needs. `pyproject.toml` loads it with `-p tests.winposix`, which pytest handles before entry point plugins, because `homeassistant/runner.py` imports `fcntl` while the harness plugin is still loading. Every function in it returns immediately off Windows, so Linux and CI are unaffected. Observed 2026-09-16: 85 tests passed under Python 3.14.7 with pytest-homeassistant-custom-component 0.13.357.
- `pyproject.toml` carries Home Assistant core's own generated `[mypy]` block at 2026.8.3 plus `strict`. It adds `platform`, `local_partial_types`, `no_implicit_optional`, `strict_bytes`, `warn_unreachable`, `extra_checks`, `enable_error_code` and `show_error_codes`, replaces `ignore_missing_imports` with core's `disable_error_code` list, and moves `follow_imports` from `silent` to `normal`. The `tests.*` override drops `strict = false`: mypy 1.18.2 does not accept `strict` per module and silently discards the whole section that holds it, taking the relaxations beside it.
- Eleven methods gain `@typing.override`, which `enable_error_code` now requires.
- `AttRouterSensor.native_value` and `AttRouterWanConnectedSensor.is_on` drop their `coordinator.data is None` guards, which `warn_unreachable` reports as dead code. `async_config_entry_first_refresh` raises `ConfigEntryNotReady` when the first poll fails, so setup aborts and no entity is constructed; three tests assert `ConfigEntryState.SETUP_RETRY` on that path. The guard in `coordinator._async_update_data` is kept: it runs during the first refresh, where `self.data` is genuinely `None`.
- `pyproject.toml` gains a `[project]` table holding the repository name, the version and the description. `tools/validate_local.py` cross-checks a `[project]` version against the manifest, so the version now has to agree across three files: `manifest.json`, `const.VERSION` and `[project] version`.
- Ruff targets `py314`, the interpreter CI installs and the one `[tool.mypy]` pins as `python_version`. Home Assistant 2026.3.0, the floor `hacs.json` declares, requires Python 3.14.2, so the unparenthesized `except` group the formatter writes in `api.py` and the unquoted self-referential annotation in `tests/test_api.py` parse on every install that meets that floor.
- The tree scan fires each of its matchers on a synthetic line before it reports a clean tree. The address control is the first address in the pinned space that is not allow-listed. The name control is the first name the run was given, so it runs only when names were given. Observed 2026-09-16: breaking either matcher exits 1 naming the control that failed, and both controls pass on the tree as it stands.
- The note the scan prints when it is given no development host names says its name half did not run, so an address-only scan does not read as a scan that found nothing.
- `tools/validate_local.py` fails when `pyproject.toml` has no `[project]` version to cross-check, rather than skipping the check.
- The docstring in `tools/validate_local.py` that describes the name matcher names no example host. A real name there is the disclosure the scan exists to prevent, and a fictional one misfires against a machine later named that.

## [0.2.0] - 2026-09-05

### Changed

- `discovery` and `discovery-update-info` in `quality_scale.yaml` move from `todo` to `exempt`. The gateway was measured on 2026-09-05: in AT&T IP passthrough mode it answers no SSDP search from either of two hosts that reach it, serves no UPnP description on port 1900, 49152, 5000 or 80, announces nothing over mDNS, and its web interface carries no UPnP settings at all. The rule exempts a device that cannot be discovered, which this one cannot.
- README gains a Discovery section saying the gateway is added by address and why nothing can find it, and its Known limitations and Quality scale sections now match.
- The version in `manifest.json` and `const.VERSION` moves to 0.2.0, the first version carrying a git tag and a GitHub release.

## [0.1.0] - 2026-09-04

First working version. Everything below happened on the day the integration was written and reviewed against the Integration Quality Scale.

### Added

- Reboot an AT&T BGW-series residential gateway from a button, from the `att_router_reboot.reboot` action, or on an optional built-in off / daily / weekly schedule. A scheduled reboot is skipped when the gateway has been up for less than 30 minutes, so a schedule cannot power-cycle the house's internet in a loop.
- Sensors read without a login: uptime, WAN IPv4 address, line rate, the IPv4 byte counters (shown in GB) and the IPv4 error counters, plus Reachable and Internet connection binary sensors. Reachable stays available while the rest go unavailable, so the fault itself is visible.
- A repair notice when a scheduled reboot fails, because nobody is watching a timer fire. It names the error, says what to check, and clears itself the next time a scheduled reboot succeeds. A rejected access code raises a re-authentication prompt instead.
- Re-authentication: a rejected access code from the button, the action or the schedule asks for the new code rather than only failing.
- A reconfigure flow for the address, the access code and the certificate check. Leaving the access code blank keeps the stored one.
- Downloadable diagnostics, with the access code, host, serial, MAC and the public WAN IPv4 address redacted.
- Brand icon and logo shipped in `custom_components/att_router_reboot/brand/`, which Home Assistant serves for a custom integration from 2026.3.
- README sections for supported devices, use cases, every installation and configuration parameter with its default, reconfiguring, removal, the update cadence, three example automations and troubleshooting.
- `tools/validate_local.py`, an offline stand-in for hassfest and the HACS action plus the cross-file checks nothing else makes, including the quality scale against a pinned list of all 54 rules and against the mechanisms it claims. `tools/make_brand.py` regenerates the brand images.
- A GitHub `Tests` workflow that runs ruff, both test suites, `mypy --strict` with Home Assistant installed, the offline validator, hassfest and the HACS action on every push, with nothing allowed to fail quietly. Coverage is measured across both suites and the run fails below 95%.

### Changed

- Minimum Home Assistant is 2026.3.0 (`hacs.json`). At this release the code needed 2025.3 for `AddConfigEntryEntitiesCallback`; 2026.3 is the release that serves the in-repo brand images. 0.2.1 raised the code floor itself to 2026.3.0, the first release to require Python 3.14.2.
- The access code is a masked password field in the setup, reconfigure and re-authentication forms, and is never sent back to the browser as a default or a suggested value.
- Icons come from the device class wherever one supplies an icon. `icons.json` now covers only the WAN address, the two byte counters (deliberately directional, overriding the generic `data_size` icon) and the error counters.
- Setup and poll failures carry translation keys, so the integration card shows a real reason instead of an f-string.
- `quality_scale.yaml` states each rule as it stands, with a written reason on every exemption and on the two rules then still `todo` (both `exempt` since 2026-09-05, see 0.2.0).

### Fixed

- The reboot could not work at all. aiohttp's default cookie jar discards cookies set by an IP-address host, and the gateway is addressed by IP, so its `SessionID` never came back and the gateway served its "enable cookies" stub. Both sessions now come from `async_create_clientsession` with `cookie_jar=CookieJar(unsafe=True)`.
- The setup form accepted any access code. A login now has to produce the authenticated restart form; the cookies stub and a re-served login form both fail.
- The public WAN IPv4 address was not redacted from diagnostics: the redaction helper walks mappings, and the poll data is a dataclass. It is converted with `dataclasses.asdict` first.
- The reconfigure form pre-filled the stored access code as clear text.
- The reconfigure description claimed a gateway at a new address would be added as a new entry, which `single_config_entry` forbids. It now says to delete the entry and add the gateway again, as the README does.
- An SSL context was built on the event loop during setup and validation. The session's connector carries Home Assistant's context instead.
- `async_setup` had no `CONFIG_SCHEMA`, which hassfest warns about.

### Removed

- The `entry_id` field on the `att_router_reboot.reboot` action. It was accepted and ignored; the integration allows one entry, so the action takes no fields.

### Known limitations

- No discovery. `discovery` and `discovery-update-info` were filed `todo` pending a measurement from a host on the gateway's LAN. Superseded on 2026-09-05: the measurement was taken and both rules are now `exempt`, see the entry above.
