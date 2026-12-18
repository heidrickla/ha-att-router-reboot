# AT&T Router Reboot for Home Assistant

Reboot an AT&T residential gateway from Home Assistant on demand or on a schedule, and watch its uptime, broadband statistics and per-port LAN and Wi-Fi traffic, over your local network with no AT&T account or cloud.

![The AT&T Gateway device page with the reboot button and line counters](docs/images/device.png)

The device page, captured against the test suite's recorded gateway pages.

## Install

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=heidrickla&repository=ha-att-router-reboot&category=integration)

Press the button, then Download, and restart Home Assistant when it asks.

Manual install: copy `custom_components/att_router_reboot` into your configuration's `custom_components` folder and restart.

Then start the setup:

[![Open your Home Assistant instance and start setting up AT&T Router Reboot.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=att_router_reboot)

## Requirements

| Need | Detail |
|---|---|
| Gateway | An AT&T BGW-series gateway: BGW320-500 (firmware 6.35.8), BGW320-505 (6.40.4) or BGW210-700. See [supported devices](docs/reference.md#supported-devices). |
| Network | Home Assistant can reach the gateway's LAN address over HTTPS, usually `192.168.1.254`. |
| Access code | The device access code on the gateway's label, needed for the reboot only. |
| Home Assistant | 2026.3 or newer. |

## Setup

| Field | What to enter |
|---|---|
| Device access code | The code on the gateway's label, not the Wi-Fi password. |
| Host (Advanced) | The gateway's LAN address; default `192.168.1.254`. |
| Verify the gateway's certificate (Advanced) | Off by default; turn on only if you installed your own trusted certificate. |

After setup, Configure offers:

- Schedule: Off, Daily or Weekly automatic reboot; default Off.
- Time of day: when a scheduled reboot runs; default 04:00:00.
- Day of week: for a weekly schedule; default Sunday.
- Home network statistics: data and throughput sensors for each LAN port and Wi-Fi band; default off, because the gateway takes about 12 seconds to build that page.

A scheduled reboot is skipped when the gateway has been up for less than 30 minutes. Reconfigure changes the address, the access code or the certificate check. One gateway per Home Assistant instance.

## What you get

| Kind | Name | What it shows or does |
|---|---|---|
| button | Reboot | Logs in to the gateway and restarts it (admin). |
| binary sensor | Internet connection | On when the gateway reports its broadband link up. |
| binary sensor | Reachable | On when the gateway answered the last poll. |
| sensor | Uptime | Seconds since the gateway last booted; resets after a reboot. |
| sensor | Firmware | The gateway's software version. |
| sensor | WAN IP address | The public IPv4 address. |
| sensor | Line rate | The broadband link speed in Mbit/s. |
| sensor | Downstream data, Upstream data | IPv4 byte counters in GB. |
| sensor | Receive errors, Transmit errors | IPv4 error counters. |
| sensor | LAN port 1-4 data received, data sent | Each LAN port's byte counters, for long-term statistics (option). |
| sensor | LAN port 1-4 receive throughput, send throughput | Each LAN port's average Mbit/s since the previous poll (option). |
| sensor | Wi-Fi 2.4 GHz and 5 GHz data received, data sent, receive throughput, send throughput | The same for each Wi-Fi band (option). |
| action | `att_router_reboot.reboot` | Reboots the gateway now, like the button (admin). |
| repair | The scheduled gateway reboot failed | Raised when a scheduled reboot fails; clears on the next successful reboot. |

Admin means a signed-in user who is not an administrator gets an authorization error; automations, scripts and the built-in schedule run it. The sensors read pages the gateway serves without a login, so they work without an access code. Full detail is in [docs/reference.md](docs/reference.md).

## Example

Reboot the gateway when the internet has been down for ten minutes, unless it has only just come up:

```yaml
automation:
  - alias: Reboot the gateway when the internet stays down
    triggers:
      - trigger: state
        entity_id: binary_sensor.at_t_gateway_internet_connection
        to: "off"
        for: "00:10:00"
    conditions:
      - condition: numeric_state
        entity_id: sensor.at_t_gateway_uptime
        above: 1800
    actions:
      - action: button.press
        target:
          entity_id: button.at_t_gateway_reboot
```

## Documentation

| Page | Covers |
|---|---|
| [docs/configuration.md](docs/configuration.md) | Setup screens, discovery, options, the schedule and its repair, reconfigure, removal |
| [docs/reference.md](docs/reference.md) | Every entity and action, supported devices, use cases, known limitations |
| [docs/examples.md](docs/examples.md) | Automations |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Symptoms and fixes, debug logging, diagnostics |
| [docs/how-it-works.md](docs/how-it-works.md) | Polling, the reboot login, quality scale |
| [docs/development.md](docs/development.md) | Tests and checks |
| [Issues](https://github.com/heidrickla/ha-att-router-reboot/issues) | Bug reports and requests |
| [CHANGELOG.md](CHANGELOG.md) | Changes by version |
| [LICENSE](LICENSE), [NOTICE](NOTICE) | MIT; the BSD-licensed md5.js in a test fixture |
