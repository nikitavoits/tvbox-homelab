import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import homelab


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def part(self, name, start, size, number):
        base = "sys/block/mmcblk2/" + name
        self.put(base + "/partition", str(number))
        self.put(base + "/start", str(start))
        self.put(base + "/size", str(size))

    def test_geometry_overlap_and_outside_disk(self):
        self.put("sys/block/mmcblk2/size", "1000")
        self.put("sys/block/mmcblk2/device/type", "MMC")
        self.put("sys/block/mmcblk2/ro", "0")
        self.part("mmcblk2p1", 10, 100, 1)
        self.part("mmcblk2p2", 100, 100, 2)
        self.part("mmcblk2p3", 990, 20, 3)
        disk, = homelab.storage_inventory(self.root)
        self.assertEqual(disk["transport"], "emmc")
        self.assertEqual(disk["sectors_512b"], 1000)
        self.assertEqual({flag["type"] for flag in disk["review_flags"]},
                         {"possible_overlap", "outside_disk"})

    def test_adjacent_partitions_do_not_overlap(self):
        self.put("sys/block/mmcblk2/size", "1000")
        self.part("mmcblk2p1", 10, 90, 1)
        self.part("mmcblk2p2", 100, 900, 2)
        disk, = homelab.storage_inventory(self.root)
        self.assertEqual(disk["review_flags"], [])

    def test_unknown_geometry_and_excluded_devices(self):
        self.put("sys/block/loop0/size", "1000")
        self.put("sys/block/mmcblk2boot0/size", "1000")
        self.put("sys/block/mmcblk2/mmcblk2p1/partition", "1")
        disks = homelab.storage_inventory(self.root)
        self.assertEqual([d["name"] for d in disks], ["mmcblk2"])
        self.assertIsNone(disks[0]["sectors_512b"])
        self.assertEqual(disks[0]["review_flags"][0]["type"], "geometry_unavailable")

    def test_board_data_is_optional(self):
        self.assertIsNone(homelab.board_model(self.root))
        self.put("proc/device-tree/model", "Example TV Box\x00")
        self.put("proc/device-tree/serial-number", "PRIVATE-SERIAL")
        self.assertEqual(homelab.board_model(self.root), "Example TV Box")


class PlannerTests(unittest.TestCase):
    def overview(self, ram, disk, readonly=False):
        return {"memory": {"available_mib": ram},
                "root_storage": {"available_mib": disk, "read_only": readonly}}

    def test_budget_and_deduplication(self):
        result = homelab.plan(self.overview(1000, 5000),
                              ["mosquitto", "adguard-home", "mosquitto"])
        self.assertEqual(result["status"], "within_estimated_budget")
        self.assertEqual(result["estimated_additional_mib"], {"ram": 192, "root_disk": 384})
        self.assertEqual(result["planning_budget_mib"], {"ram": 744, "root_disk": 2952})

    def test_excess_memory_and_disk(self):
        result = homelab.plan(self.overview(300, 2048), ["home-assistant"])
        self.assertEqual(result["status"], "insufficient")
        self.assertEqual(len(result["reasons"]), 2)

    def test_missing_data_or_readonly(self):
        self.assertEqual(homelab.plan(self.overview(None, 5000), ["mosquitto"])["status"], "unknown")
        self.assertEqual(homelab.plan(self.overview(2000, 5000, True), ["mosquitto"])["status"], "insufficient")
        self.assertEqual(homelab.plan(self.overview(2000, 5000, None), ["mosquitto"])["status"], "unknown")

    def test_report_and_plan_cli(self):
        for args in (["report"], ["plan", "mosquitto"]):
            result = subprocess.run([sys.executable, "-B", "homelab.py", *args],
                                    check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(result.stdout)["homelab_version"], "0.2.0")


if __name__ == "__main__":
    unittest.main()
