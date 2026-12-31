# Physical-device validation checklist

This is a read-only test plan, not an installer. Use a copy of the source on the
target device, ideally on removable storage or an existing working directory;
do not change boot settings, partition tables, mounts, services or firewall rules.

## Commands

From the repository directory on a working Linux device:

```sh
python3 --version
python3 -B doctor.py --json
python3 -B homelab.py report
python3 -B homelab.py plan mosquitto adguard-home uptime-kuma node-red
```

All commands should work without sudo and without internet. Python 3.10+ is
required. Review the report before sharing. Omit private details if your
distribution places them in metadata fields.

## Test matrix (not yet verified)

| Target | Boot medium | Report | Planning | Status |
| --- | --- | --- | --- | --- |
| S905X / Cortex-A53, Armbian ARM64, 2 GiB | USB | Pending | Pending | Not tested |
| S905X / Cortex-A53, Armbian ARM64, 2 GiB | eMMC | Pending | Pending | Not tested |
| Linux x86_64 | Virtual | Completed in development environment | Completed | Smoke test only |

Check the reported board model, architecture, root transport, memory and
disk against what you know about the actual hardware. Report unknown fields
as unknown. Do not repair anything based solely on a geometry flag. Record
observed service load separately before any deployment.

If root is on eMMC and working, leave it untouched. If an already observed
filesystem issue exists, use removable boot media and a separate verified backup;
no write, repair or reinstallation is part of this test.
