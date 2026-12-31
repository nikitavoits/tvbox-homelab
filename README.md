# TV Box Homelab

Turn retired ARM TV boxes into lightweight, self-hosted home servers.
Start with a safe diagnostic report before installing anything.

[Русская документация](README.ru.md)

**Status:** early prototype (0.2.0). Read-only Linux diagnostics, disk geometry
review and an estimated service budget; no installation or firmware flashing yet.

## Why this project?

Older Amlogic-based TV boxes can be useful for home automation, lightweight DNS,
MQTT and monitoring. Many have only 2 GiB RAM and 8 GiB internal storage, so
hardware identification, backups and resource budgets matter.

## Quick start

Requirements: Linux, Python 3.10+. No pip packages or root access.

```sh
python3 doctor.py
python3 doctor.py --json
python3 -B homelab.py report
python3 -B homelab.py plan mosquitto adguard-home uptime-kuma node-red
```

The report reads local Linux metadata, identifies root storage when possible
(USB, eMMC, SD or unknown), and flags resource pressure. It does not collect
network addresses, hostnames, serial numbers, credentials or application
configuration. It does not use the network, install packages, mount disks or
modify boot media. Review any report before posting publicly.

## Hardware report and service planning

The hardware report reads the board model and selected block-device partition
geometry from Linux metadata, without opening device files. It flags possible
partition overlaps or boundaries outside the reported disk size. Such flags
need investigation; they do not prove corruption (for example, legacy
extended partitions can overlap their logical children).

The service planner estimates *additional* RAM and initial root-disk usage,
leaving 256 MiB RAM and 2 GiB free disk as planning reserves. Its figures are
illustrative, not measured requirements or a compatibility guarantee. It
does not count swap as available RAM, detect installed services, account for
all dependencies or install anything. Review actual workload and data growth.

See the [hardware validation checklist](docs/hardware-validation.md).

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
- [x] Estimated resource planner (no installation)
- [ ] Resource-aware service deployment profiles: AdGuard Home, MQTT, Uptime Kuma, Node-RED
- [ ] Optional Home Assistant / Matter and local voice assistant profiles
- [ ] Guided installer with dry-run, explicit confirmation and rollback

See [safety notes](docs/safety.md) and [contributing](CONTRIBUTING.md).

## Development

```sh
python3 -m unittest discover -s tests -v
```
