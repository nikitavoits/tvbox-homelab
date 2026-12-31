#!/usr/bin/env python3
"""Read-only hardware inventory and estimated service budgets for Linux."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

# Importing the local module must not create bytecode files.
sys.dont_write_bytecode = True
import doctor

VERSION = "0.2.0"
# Planning allowances, not benchmark results, guarantees or package sizes.
# Storage includes a modest initial data allowance; large histories, logs,
# databases, models, images and backups can exceed it by orders of magnitude.
PROFILES = {
    "mosquitto": {"ram_mib": 64, "disk_mib": 128},
    "adguard-home": {"ram_mib": 128, "disk_mib": 256},
    "uptime-kuma": {"ram_mib": 256, "disk_mib": 1024},
    "node-red": {"ram_mib": 320, "disk_mib": 512},
    "home-assistant": {"ram_mib": 768, "disk_mib": 2048},
    "matter-server": {"ram_mib": 384, "disk_mib": 1024},
    "piper": {"ram_mib": 256, "disk_mib": 512},
}
RAM_RESERVE = 256
DISK_RESERVE = 2048
# Only common whole-disk types; deliberately exclude loop, dm, zram, ram,
# eMMC hardware boot areas and RPMB. These are not a complete disk inventory.
DISK_NAME = re.compile(r"(?:mmcblk\d+|sd[a-z]+|nvme\d+n\d+|vd[a-z]+|xvd[a-z]+)")

def read_nonnegative(path):
    value = doctor.read(path)
    try:
        number = int(value)
        return number if number >= 0 else None
    except ValueError:
        return None

def children(path):
    try:
        return sorted(path.iterdir(), key=lambda p: p.name)
    except OSError:
        return []

def storage_inventory(root):
    """Report Linux block-device geometry; never open /dev or modify disks."""
    disks = []
    for path in children(root / "sys/block"):
        if not DISK_NAME.fullmatch(path.name):
            continue
        size = read_nonnegative(path / "size")
        transport = "unknown"
        if path.name.startswith("mmcblk"):
            kind = doctor.read(path / "device/type")
            transport = {"MMC": "emmc", "SD": "sd"}.get(kind, "mmc_unknown")
        elif any(re.fullmatch(r"usb\d+", part) for part in path.resolve().parts):
            transport = "usb"
        elif path.name.startswith("nvme"):
            transport = "nvme"
        partitions, issues = [], []
        for part in children(path):
            if read_nonnegative(part / "partition") is None:
                continue
            start = read_nonnegative(part / "start")
            count = read_nonnegative(part / "size")
            partitions.append({"name": part.name, "start_sector": start, "sectors": count})
            if start is None or count is None:
                issues.append({"type": "geometry_unavailable", "partition": part.name})
            elif count == 0:
                issues.append({"type": "zero_size", "partition": part.name})
            elif size is not None and start + count > size:
                issues.append({"type": "outside_disk", "partition": part.name})
        intervals = sorted(
            (p["start_sector"], p["start_sector"] + p["sectors"], p["name"])
            for p in partitions
            if p["start_sector"] is not None and p["sectors"] is not None and p["sectors"] > 0
        )
        for i, (start, end, name) in enumerate(intervals):
            for other_start, other_end, other in intervals[i+1:]:
                if other_start >= end:
                    break
                if start < other_end:
                    issues.append({"type": "possible_overlap", "partitions": [name, other]})
        disks.append({"name": path.name, "transport": transport,
                      "sectors_512b": size, "read_only": read_nonnegative(path / "ro"),
                      "partitions": partitions, "review_flags": issues})
    return disks

def board_model(root):
    # The standard model property is board identification, not a serial field.
    # Limit length and remove control characters from the public report.
    raw = doctor.read(root / "proc/device-tree/model").rstrip("\x00")
    raw = "".join(c for c in raw if c.isprintable())[:160].strip()
    return raw or None

def report(root=Path("/")):
    overview = doctor.collect(root)
    return {
        "schema_version": 1,
        "homelab_version": VERSION,
        "overview": overview,
        "hardware": {
            "board_model": board_model(root),
            "logical_cpus": os.cpu_count(),
            "block_devices": storage_inventory(root),
        },
        "limitations": [
            "Block geometry is kernel-reported; it does not validate filesystems, firmware or disk health.",
            "Possible overlaps may be legitimate legacy extended-partition containers; investigate before any changes.",
            "Only selected whole-disk types are included. Missing devices or fields mean unknown, not healthy.",
            "Review hardware reports before sharing them publicly.",
        ],
    }

def plan(overview, services):
    services = list(dict.fromkeys(services))
    if not services or any(name not in PROFILES for name in services):
        raise ValueError("Select one or more supported services.")
    memory = overview["memory"]["available_mib"]
    disk = overview["root_storage"]["available_mib"]
    readonly = overview["root_storage"]["read_only"]
    needed_ram = sum(PROFILES[name]["ram_mib"] for name in services)
    needed_disk = sum(PROFILES[name]["disk_mib"] for name in services)
    alloc_ram = max(0, memory - RAM_RESERVE) if memory is not None else None
    alloc_disk = max(0, disk - DISK_RESERVE) if disk is not None else None
    reasons = []
    if readonly is True:
        reasons.append("Root filesystem is read-only.")
    if alloc_ram is not None and needed_ram > alloc_ram:
        reasons.append("Estimated extra RAM exceeds planning budget.")
    if alloc_disk is not None and needed_disk > alloc_disk:
        reasons.append("Estimated extra storage exceeds planning budget.")
    if reasons:
        status = "insufficient"
    elif alloc_ram is None or alloc_disk is None or readonly is None:
        status = "unknown"
        reasons.append("Some live capacity or mount information is unavailable.")
    else:
        status = "within_estimated_budget"
    return {
        "schema_version": 1, "homelab_version": VERSION,
        "status": status, "services": [{"name": n, **PROFILES[n]} for n in services],
        "available_now_mib": {"ram": memory, "root_disk": disk},
        "reserved_mib": {"ram": RAM_RESERVE, "root_disk": DISK_RESERVE},
        "planning_budget_mib": {"ram": alloc_ram, "root_disk": alloc_disk},
        "estimated_additional_mib": {"ram": needed_ram, "root_disk": needed_disk},
        "reasons": reasons,
        "limitations": [
            "Illustrative allowances, not measurements or compatibility checks.",
            "Treat all selected services as new additional loads; existing instances are not detected.",
            "Swap is not counted as service RAM. Workload spikes, container runtime, image cache, dependencies and data growth may need substantially more.",
            "Planning only. No packages, services, ports, Docker or disks are changed.",
            "A positive result does not guarantee safe installation; evaluate actual requirements and keep backups.",
        ],
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("report", help="Print read-only hardware inventory as JSON.")
    planning = commands.add_parser("plan", help="Estimate additional service capacity (JSON).")
    planning.add_argument("services", nargs="+", choices=sorted(PROFILES))
    args = parser.parse_args(argv)
    if not sys.platform.startswith("linux"):
        parser.error("Linux is required.")
    result = report() if args.command == "report" else plan(doctor.collect(), args.services)
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
