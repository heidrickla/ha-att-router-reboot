# Examples

## Examples

Reboot the gateway when the internet has been down for ten minutes, but only if it has been up long enough that this is not a loop:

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

Reboot every Sunday at 04:00 with the action instead of the built-in schedule, for people who want it alongside other steps:

```yaml
automation:
  - alias: Weekly gateway reboot
    triggers:
      - trigger: time
        at: "04:00:00"
    conditions:
      - condition: time
        weekday: [sun]
    actions:
      - action: att_router_reboot.reboot
```

Say when the public address changes:

```yaml
automation:
  - alias: Public IP changed
    triggers:
      - trigger: state
        entity_id: sensor.at_t_gateway_wan_ip_address
    conditions:
      - "{{ trigger.from_state.state not in ['unknown', 'unavailable'] }}"
    actions:
      - action: notify.mobile_app_phone
        data:
          message: "The public IP is now {{ trigger.to_state.state }}."
```
