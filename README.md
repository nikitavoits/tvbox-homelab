# TV Box Homelab

Turn retired ARM TV boxes into lightweight, self-hosted home servers.
Start with a safe diagnostic report before installing anything.

[Русская документация](README.ru.md)

**Status:** early prototype (0.1.0). Linux diagnostic utility only; no automated
installation, firmware flashing, or production-ready service profiles yet.

## Why this project?

Older Amlogic-based TV boxes can be useful for home automation, lightweight DNS,
MQTT and monitoring. Many have only 2 GiB RAM and 8 GiB internal storage, so
hardware identification, backups and resource budgets matter.

## Quick start

Requirements: Linux, Python 3.10+. No pip packages or root access.

```sh
python3 doctor.py
python3 doctor.py --json
```

The report reads local Linux metadata, identifies root storage when possible
(USB, eMMC, SD or unknown), and flags resource pressure. It does not collect
network addresses, hostnames, serial numbers, credentials or application
configuration. It does not use the network, install packages, mount disks or
modify boot media. Review any report before posting publicly.

## Scope and compatibility

Initial development target: Amlogic S905X / Cortex-A53, ARM64, Armbian,
2 GiB RAM and small eMMC. Actual compatibility depends on device revision,
bootloader, kernel and drivers. This repository's initial diagnostic version
has not been validated on physical S905X hardware yet. The unit tests use
synthetic Linux filesystem fixtures; they are not proof of hardware support.

## Roadmap

- [x] Read-only Linux diagnostics
- [x] Automated unit tests
- [ ] Physical-device test reports and compatibility matrix
- [ ] Safe backups and USB boot checklist
- [ ] Resource-aware service profiles: AdGuard Home, MQTT, Uptime Kuma, Node-RED
- [ ] Optional Home Assistant / Matter and local voice assistant profiles
- [ ] Guided installer with dry-run, explicit confirmation and rollback

See [safety notes](docs/safety.md) and [contributing](CONTRIBUTING.md).

## Development

```sh
python3 -m unittest discover -s tests -v
```
