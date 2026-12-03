# How it works

## How it updates

- Statistics are polled every two minutes from the gateway's status pages, `sysinfo.ha` and `broadbandstatistics.ha`. Model, serial, firmware and MAC are read when the entry loads; the firmware is read again on every poll, from the same page as uptime, so an update shows without a restart. If the broadband page cannot be read, the broadband sensors and Internet connection become unavailable, uptime is still updated, and the log says so once. If the uptime page cannot be read, everything but Reachable becomes unavailable and the log says so once.
- Reboot happens only when asked: the button, the action or the schedule. It logs in the way the gateway's own web page does. The access code is hashed (`md5(code + nonce)`) against a per-request nonce, over a session of its own that keeps the gateway's cookie. It then replays the gateway's own restart form rather than posting a hardcoded body. If a firmware update renames a form field, replaying still submits the right thing. A refresh is requested straight after, so Uptime shows the reset within a poll or two of the gateway coming back.

## Quality scale

Built to Home Assistant's Integration Quality Scale, rule by rule, in [`quality_scale.yaml`](../custom_components/att_router_reboot/quality_scale.yaml). Every rule is listed; no rule is `todo`. Seven are `exempt`, each with its reason in the file: `docs-conditions` and `docs-triggers` (the integration has none), `dynamic-devices` and `stale-devices` (one fixed device), `entity-disabled-by-default` (every entity is useful enabled), and `discovery` and `discovery-update-info`, which the measurement under [Discovery](configuration.md#discovery) supports - the rule allows it for a device that cannot be discovered. The badge itself is only awarded to core integrations, so the manifest claims no tier.

`CHANGELOG.md` records what changed in each version.
