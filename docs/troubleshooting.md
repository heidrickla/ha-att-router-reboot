# Troubleshooting

## Troubleshooting

| Symptom | Cause |
|---|---|
| Setup shows "Home Assistant cannot reach the gateway" | Home Assistant cannot route to the gateway, or the address is wrong. Open `https://<address>/` from the Home Assistant host's network; the BGW answers on 443 only. Correct the address on that step if needed and press Submit. |
| Setup says "The access code was rejected" | The code is the Device Access Code on the gateway's label, not the Wi-Fi password. If you changed it in the gateway's web interface, use the new one. |
| Setup says "Unexpected error talking to the gateway" | The gateway answered with a page the integration did not expect; the log has the detail. The usual one is its "please enable cookies" page, meaning the session cookie is not round-tripping. This integration keeps cookies for the gateway's IP address on purpose, so that page means the firmware has changed. Report the log line. |
| Setup cannot reach the gateway with the certificate check on | The gateway's certificate is self-signed. Turn the check off unless you installed your own trusted certificate on the gateway. |
| Reconfigure says "That address answers as a different gateway" | The gateway at the new address reports a different serial number from the one the entry is keyed on. To switch to that gateway, delete the entry and add it again. |
| Everything is unavailable except Reachable, which is off | The gateway is not answering. The log has one line saying so and one when it recovers. |
| Internet connection is off but the sensors update | The gateway is up and its upstream is down. This is the case the Reboot button is for. |
| The Reboot button did nothing; Uptime did not reset | Look for "reboot returned HTTP" or "still on the login form" in the log. The first means the gateway refused the form; the second means the login did not stick and a reauth prompt has been raised. |
| The action says the integration is not loaded | The config entry is disabled, failed to set up or is still retrying. Its card under Devices & services says why. |
| A scheduled reboot did not happen | The gateway had been up for less than 30 minutes, logged at info as skipped, or the weekly schedule's day did not match. An attempt that failed raises a repair notice carrying the error. |

For more detail:

```yaml
logger:
  logs:
    custom_components.att_router_reboot: debug
```

Download diagnostics from the device page for a report with the access code, host, serial, MAC and public IP address redacted.
