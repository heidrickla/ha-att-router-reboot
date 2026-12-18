# Configuration

## Screenshots

![The AT&T Gateway setup screen asking for the device access code](images/setup.png)

Setup asks only for the device access code; the address and certificate check wait in Advanced.

![The setup screen shown when Home Assistant cannot reach the gateway](images/unreachable.png)

When the gateway does not answer, setup lists what to check and tries again on Submit.

![The AT&T Gateway device page with the reboot button and line counters](images/device.png)

The device page, captured against the test suite's recorded gateway pages.

## Requirements

- Home Assistant 2026.3 or newer. The code needs Python 3.14.2, and 2026.3.0 is the first release to require it; the in-repo brand images are served from the same release on.
- An AT&T gateway reachable on your LAN, usually at `192.168.1.254`. Home Assistant must be able to reach that address - on a segmented network, put Home Assistant where it can route to the gateway.
- The device access code printed on the gateway's label. This is what its web interface logs in with. It is needed for the reboot, not for the statistics.

## Installation

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=heidrickla&repository=ha-att-router-reboot&category=integration)

1. Press the button above, then Download in HACS, and restart Home Assistant when it asks.
2. Press this button to start the setup:

[![Open your Home Assistant instance and start setting up AT&T Router Reboot.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=att_router_reboot)

The setup asks only for the device access code on the gateway's label:

1. AT&T Gateway: type the device access code and press Submit. The integration logs in before it saves anything, so a wrong code is caught here.
2. Automatic reboot schedule: the schedule is off. Press Submit, or choose Daily or Weekly first.

The Advanced section of the first screen holds the gateway's address (`192.168.1.254`, AT&T's default) and the certificate check (off); the defaults fit a gateway as AT&T ships it. If Home Assistant cannot reach the gateway, the setup says what to check, keeps the access code, and Submit tries again.

Without the buttons: HACS, search for AT&T Router Reboot, download it and restart; then Settings, Devices & services, Add integration, AT&T Router Reboot. Manual install: copy `custom_components/att_router_reboot` into your configuration's `custom_components` folder and restart.

Only one gateway can be added to a Home Assistant instance.

### Discovery

Add the gateway by address. It offers nothing to be discovered by. A BGW320-500 in AT&T IP passthrough mode answers no SSDP search (`ssdp:all`, `upnp:rootdevice` or either InternetGatewayDevice target), serves no UPnP description on port 1900, 49152, 5000 or 80, and announces nothing over mDNS. Its web interface has no UPnP settings. It is the LAN's DHCP server rather than a client, so it never sends the DHCP request Home Assistant's DHCP discovery listens for.

### Installation parameters

| Field | Where | Default | What it is |
|---|---|---|---|
| Device access code | First screen | none, required | The code on the gateway's label. Stored in the config entry, never logged, redacted from diagnostics. |
| Host | Advanced | `192.168.1.254` | The gateway's LAN address. |
| Verify the gateway's certificate | Advanced | off | The gateway ships a self-signed certificate on its LAN address, so leave this off unless you have installed your own trusted certificate on it. |

### Configuration parameters

The last setup step offers these, and Settings -> Devices & services -> AT&T Router Reboot -> Configure changes them later.

| Option | Default | What it is |
|---|---|---|
| Schedule | Off | `Off`, `Daily` or `Weekly`. Off leaves rebooting entirely to the button, the action and your own automations. |
| Time of day | 04:00:00 | Local time at which a scheduled reboot runs. Ignored when the schedule is off. |
| Day of week | Sunday | Used only by a weekly schedule. |
| Home network statistics | Off | Adds data and throughput sensors for each LAN port and Wi-Fi band. Only under Configure, not at setup. Each poll then also reads the gateway's home network statistics page, which takes it about 12 seconds; see [Home network statistics](reference.md#home-network-statistics). |

A scheduled reboot is skipped when the gateway has been up for less than 30 minutes. That stops a schedule firing right after a manual reboot, or a gateway stuck in a restart loop, from power-cycling the one device the house depends on for internet. The skip is logged at info.

A failed scheduled reboot raises a repair notice under Settings -> System -> Repairs, because nobody is watching a timer fire at four in the morning. The notice names the error and says what to check. It clears itself when a reboot succeeds by any path, when the schedule is set to Off, or when the entry is removed. A rejected access code raises a re-authentication prompt instead.

### Reconfiguring

Settings -> Devices & services -> AT&T Router Reboot -> the three dots -> Reconfigure changes the address, the access code or the certificate check. Leave the access code blank to keep the stored one; the stored code is never shown. The entry is keyed on the gateway's serial number, else its MAC, so a gateway moved to a new address keeps its entry, and a different gateway at the address is refused. The default title follows the address; a title you renamed is kept.

If a reboot is refused because the access code has changed, the integration starts a re-authentication flow and Home Assistant asks for the new code.

### Removing it

Settings -> Devices & services -> AT&T Router Reboot -> the three dots -> Delete. That removes the entry, its device and every entity. Nothing is written to the gateway, so there is nothing to undo on it. To remove the code as well, delete `custom_components/att_router_reboot` (or uninstall it in HACS) and restart Home Assistant.
