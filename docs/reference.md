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
| LAN port 1-4 data received, LAN port 1-4 data sent | sensor | Each LAN port's byte counters, shown in MB, with the total-increasing state class for long-term statistics. Only with the Home network statistics option. |
| LAN port 1-4 receive throughput, LAN port 1-4 send throughput | sensor | Each LAN port's average Mbit/s between the last two polls. Only with the option. |
| Wi-Fi 2.4 GHz / 5 GHz data received, data sent | sensor | Each Wi-Fi band's byte counters, shown in MB. Only with the option. |
| Wi-Fi 2.4 GHz / 5 GHz receive throughput, send throughput | sensor | Each Wi-Fi band's average Mbit/s between the last two polls. Only with the option. |
| Reachable | binary sensor | On when the gateway answered the last poll. Stays available while everything else is unavailable, so the fault is visible. |
| Internet connection | binary sensor | On when the gateway reports its broadband link up. Separate from Reachable: a gateway can answer perfectly while its upstream is down. |

Reboot and Internet connection are the dashboard entities, and so are the LAN port and Wi-Fi sensors when the option is on. Everything else is diagnostic: Reachable, Uptime, Firmware, the WAN address, the line rate and the broadband counters.

### Home network statistics

The LAN port and Wi-Fi sensors come from the gateway's home network statistics page (`lanstatistics.ha`), which also needs no login. The gateway takes about 12 seconds to build that page, against a fraction of a second for the status pages, so it is read only when the Home network statistics option is on (Configure). Turning the option off removes the 24 entities.

- The byte counters are the gateway's own. On a BGW320-500 they wrap at 4 GiB: port 1 read 4.0 GB after 800 million packets, which no real traffic allows. A wrap, like a gateway reboot, reads as a reset to the total-increasing state class, so Home Assistant's long-term statistics keep counting across it.
- Throughput is the change in a counter over the time between two polls (two minutes), in Mbit/s. A counter that went down is taken to have wrapped once; after a gateway reboot (Uptime went down) or a missed read the rate waits for the next pair of reads rather than reporting a number. One wrap per poll is the limit, so above about 286 Mbit/s sustained on one port the rate reads low.
- When the page cannot be read on a poll, only these sensors go unavailable; the rest keep working.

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

- The integration reboots the gateway and reads its uptime, broadband statistics and, as an option, its LAN port and Wi-Fi counters. The gateway's other pages (NAT tables, fibre diagnostics) are out of scope: this is for fixing and watching a gateway, not managing one.
- The gateway drops the connection as it restarts, and the integration treats that as success. Uptime resetting is the confirmation; if it does not reset, the gateway did not restart.
- One gateway per Home Assistant instance. Reconfigure moves the entry to a new address; see [Reconfiguring](configuration.md#reconfiguring).
- The parser is built against BGW320-500 firmware 6.35.8. Other models render the same pages with small differences; a field the parser does not recognise reads unknown rather than a wrong number.
- On BGW320-500 firmware 6.35.8 the gateway reports 0 for Wi-Fi received bytes and packets on both bands, so the Wi-Fi data received and receive throughput sensors read 0 there. The integration shows what the gateway reports.
- No discovery: the gateway offers no SSDP, no UPnP and no mDNS, and it is a DHCP server rather than a DHCP client. Add it by address; see [Discovery](configuration.md#discovery).
