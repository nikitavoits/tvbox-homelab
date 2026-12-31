#!/usr/bin/env python3
"""Read-only, offline diagnostics for small Linux TV-box homelabs."""

import argparse
import json
import os
import platform
import re
import sys
from pathlib import Path

VERSION = "0.1.0"
MIB = 1024 ** 2

def read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""

def meminfo(root):
    fields = {}
    for line in read(root / "proc/meminfo").splitlines():
        match = re.fullmatch(r"(MemTotal|MemAvailable|SwapTotal):\s+(\d+)\s+kB", line)
        if match:
            fields[match[1]] = round(int(match[2]) / 1024)
    return {
        "total_mib": fields.get("MemTotal"),
        "available_mib": fields.get("MemAvailable"),
        "swap_mib": fields.get("SwapTotal"),
    }

def distribution(root):
    values = {}
    for line in read(root / "etc/os-release").splitlines():
        key, sep, value = line.partition("=")
        if sep and key in ("ID", "VERSION_ID"):
            values[key] = value.strip('"\'')
    return {"id": values.get("ID"), "version": values.get("VERSION_ID")}

def root_mount(root):
    for line in read(root / "proc/self/mountinfo").splitlines():
        left, sep, right = line.partition(" - ")
        a, b = left.split(), right.split()
        if not sep or len(a) < 6 or len(b) < 2 or a[4] != "/":
            continue
        source, fstype = b[1], b[0]
        device = (root / "sys/dev/block" / a[2]).resolve()
        name = source.removeprefix("/dev/")
        # MMC denotes eMMC and SD denotes an SD card. Do not infer this
        # distinction from the Linux device's numeric index.
        match = re.fullmatch(r"(mmcblk\d+)(?:p\d+)?", device.name)
        if not match:
            match = re.fullmatch(r"(mmcblk\d+)(?:p\d+)?", name)
        if match:
            card = read(root / "sys/class/block" / match[1] / "device/type")
            transport = {"MMC": "emmc", "SD": "sd"}.get(card, "mmc_unknown")
        elif any(re.fullmatch(r"usb\d+", part) for part in device.parts):
            transport = "usb"
        elif fstype in ("overlay", "tmpfs"):
            transport = "virtual"
        else:
            transport = "unknown"
        return {"filesystem": fstype, "transport": transport,
                "read_only": "ro" in a[5].split(",")}
    return {"filesystem": None, "transport": "unknown", "read_only": None}

def capacity(root):
    try:
        stat = os.statvfs(root)
        return {
            "total_mib": round(stat.f_blocks * stat.f_frsize / MIB),
            "available_mib": round(stat.f_bavail * stat.f_frsize / MIB),
        }
    except OSError:
        return {"total_mib": None, "available_mib": None}

def collect(root=Path("/")):
    mi = meminfo(root)
    mount = root_mount(root)
    disk = capacity(root)
    warnings = []
    if mi["total_mib"] is not None and mi["total_mib"] < 1800:
        warnings.append("Low detected RAM; run only a small number of services.")
    if disk["available_mib"] is not None and disk["available_mib"] < 2048:
        warnings.append("Under 2 GiB available on root; avoid installing new services until space is reviewed.")
    if mount["read_only"]:
        warnings.append("Root filesystem is mounted read-only.")
    if mount["transport"] == "emmc":
        warnings.append("Root is on eMMC; back up data before storage or boot changes.")
    if mount["transport"] == "unknown":
        warnings.append("Root storage transport could not be determined.")
    return {
        "schema_version": 1,
        "tool_version": VERSION,
        "architecture": platform.machine(),
        "kernel": platform.release(),
        "os": distribution(root),
        "memory": mi,
        "root_storage": {**mount, **disk},
        "warnings": warnings,
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of a human-readable report.")
    args = parser.parse_args(argv)
    if not sys.platform.startswith("linux"):
        parser.error("Linux is required.")
    report = collect()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"TV Box Homelab Doctor {VERSION}")
        print(f"Architecture: {report['architecture']} | Kernel: {report['kernel']}")
        print(f"OS: {report['os']['id'] or 'unknown'} {report['os']['version'] or ''}")
        print(f"RAM (MiB): {report['memory']['total_mib']} total / {report['memory']['available_mib']} available")
        print(f"Swap (MiB): {report['memory']['swap_mib']}")
        disk = report["root_storage"]
        print(f"Root: {disk['transport']} / {disk['filesystem']} | {disk['available_mib']} MiB available")
        for warning in report["warnings"]:
            print(f"WARNING: {warning}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
