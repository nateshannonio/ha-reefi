# ReeFi for Home Assistant

A Home Assistant integration for [ReeFi](https://reefi.us) reef aquarium LED
controllers (Uno Pro 2.x). Talks directly to the device on your local network
over HTTP — no cloud, no MQTT bridge.

## What you get

For each controller:

- **Sensors**: Temperature, Power (W), Fan Speed (RPM), Fan Duty (%),
  Moon Phase (%), Mode, Uptime.
- **Channel sliders**: 9 number entities (CH0–CH8) for direct LED control,
  ranging 0–1000.
- **Profile select**: applies any of the device's stored profiles by name.
- **Resume button**: clears manual mode and returns to the device's schedule.

## Installation

### Via HACS (recommended)

1. In Home Assistant, open HACS → Integrations → ⋮ → *Custom repositories*.
2. Add `https://github.com/nateshannonio/ha-reefi` as an *Integration*.
3. Search for **ReeFi** and install.
4. Restart Home Assistant.
5. Settings → Devices & Services → *Add Integration* → **ReeFi** → enter the
   controller's IP address.

### Manual

Copy `custom_components/reefi/` to your Home Assistant `config/custom_components/`
directory and restart.

## Adding multiple controllers

Each controller is added as a separate config entry. Just run *Add Integration*
again with the next IP.

## Polling interval

Default is 10 seconds. The device's HTTP endpoint is light, so this is
comfortable for two-controller setups. If you want a different interval, that's
a future config-options addition.

## Compatibility

Tested with **Uno Pro 2.1** running firmware **v5.44**. Older firmwares should
work as long as `/info4`, `/now.cfg`, and `/Lrequests` are present.

## License

MIT.
