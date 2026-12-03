# Reference

## What you get

One device, "AT&T Gateway", with these entities. All of the sensors are read from pages the gateway serves without a login, so they work even before you have entered an access code, and a wrong code never blanks them.

| Entity | Type | What it is |
|---|---|---|
| Reboot | button | Logs in to the gateway and submits its own restart form. |
| Uptime | sensor | Seconds since the gateway last booted, whether the gateway reports seconds or `DD:HH:MM:SS`. Resets to near zero after a reboot, which is how you can tell one worked. |
| Firmware | sensor | The gateway's software version, read from the same status page as Uptime. When it changes after an update, the device page's firmware line follows. |
| WAN IP address | sensor | The public IPv4 address on the broadband side. |
| Line rate | sensor | The broadband link speed in Mbit/s. |
| Downstream data, Upstream data | sensor | IPv4 byte counters, shown in GB. They reset when the gateway reboots. |
| Receive errors, Transmit errors | sensor | IPv4 error counters. |
| Reachable | binary sensor | On when the gateway answered the last poll. Stays available while everything else is unavailable, so the fault is visible. |
| Internet connection | binary sensor | On when the gateway reports its broadband link up. Separate from Reachable: a gateway can answer perfectly while its upstream is down. |

Reboot and Internet connection are the dashboard entities. Everything else is diagnostic: Reachable, Uptime, Firmware, the WAN address, the line rate and all of the counters.

### Actions

| Action | Does | Fields |
|---|---|---|
| `att_router_reboot.reboot` | Reboots the gateway now, the same way the button does. | None. The integration manages one gateway, so there is nothing to target. |

The action is registered when Home Assistant starts, so an automation that calls it while the integration is not loaded gets a clear "not loaded" error rather than an unknown-action error.

The action and the Reboot button are for administrators. A signed-in user who is not an administrator gets an authorization error and nothing is sent to the gateway. Automations, scripts and the built-in schedule run without a user and are unaffected.

## Supported devices

| Gateway | Firmware | Notes |
|---|---|---|
| BGW320-500 | 6.35.8 | The parser and the login are built against pages recorded from this unit. |
| BGW320-505 | 6.40.4 | Same web interface as the BGW320-500. Reported working on 6.40.4 under Home Assistant 2026.11.1. |
| BGW210-700 | any | Same web interface family (`sysinfo.ha`, `broadbandstatistics.ha`, `restart.ha`). Confirmed working by the maintainer. |

The gateway must serve its web interface over HTTPS on its LAN address, which every BGW does by default. If another model reads differently, open an issue with the debug log.

## Use cases

- Reboot the gateway from a dashboard button instead of walking to it.
- Reboot it on a schedule (nightly, or one night a week) without writing an automation, with a guard against rebooting a gateway that has only just come up.
- Reboot it automatically when the internet connection has been down for a while, from an automation on the Internet connection sensor.
- Know when the public IP address changes, and when the gateway rebooted on its own.

## Known limitations

- The integration reboots the gateway and reads its uptime and broadband statistics. The gateway's other pages (NAT tables, per-port LAN counters, fibre diagnostics) are out of scope: this is for fixing and watching a gateway, not managing one.
- The gateway drops the connection as it restarts, and the integration treats that as success. Uptime resetting is the confirmation; if it does not reset, the gateway did not restart.
- One gateway per Home Assistant instance. Reconfigure moves the entry to a new address; see [Reconfiguring](configuration.md#reconfiguring).
- The parser is built against BGW320-500 firmware 6.35.8. Other models render the same pages with small differences; a field the parser does not recognise reads unknown rather than a wrong number.
- No discovery: the gateway offers no SSDP, no UPnP and no mDNS, and it is a DHCP server rather than a DHCP client. Add it by address; see [Discovery](configuration.md#discovery).
