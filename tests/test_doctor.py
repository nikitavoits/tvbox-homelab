import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import doctor


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_emmc_not_guessed_from_index(self):
        self.put("proc/self/mountinfo", "23 1 179:2 / / rw - ext4 /dev/mmcblk2p2 rw\n")
        self.put("sys/class/block/mmcblk2/device/type", "MMC\n")
        self.assertEqual(doctor.root_mount(self.root)["transport"], "emmc")
        self.put("sys/class/block/mmcblk2/device/type", "SD\n")
        self.assertEqual(doctor.root_mount(self.root)["transport"], "sd")
        self.put("sys/class/block/mmcblk2/device/type", "")
        self.assertEqual(doctor.root_mount(self.root)["transport"], "mmc_unknown")

    def test_usb_transport_from_sysfs(self):
        self.put("proc/self/mountinfo", "24 1 8:2 / / rw - ext4 /dev/sda2 rw\n")
        target = self.root / "sys/devices/platform/usb1/1-1/block/sda/sda2"
        target.mkdir(parents=True)
        dev = self.root / "sys/dev/block"
        dev.mkdir(parents=True)
        (dev / "8:2").symlink_to(target)
        self.assertEqual(doctor.root_mount(self.root)["transport"], "usb")

    def test_missing_data_is_not_fabricated(self):
        self.assertIsNone(doctor.meminfo(self.root)["total_mib"])
        self.assertIsNone(doctor.root_mount(self.root)["filesystem"])

    def test_warning_and_privacy(self):
        self.put("proc/meminfo", "MemTotal: 1048576 kB\nMemAvailable: 524288 kB\nSwapTotal: 0 kB\n")
        self.put("etc/os-release", 'ID=debian\nVERSION_ID="12"\nPRIVATE=secret\n')
        self.put("proc/self/mountinfo", "23 1 179:2 / / ro - ext4 /dev/mmcblk2p2 ro\n")
        self.put("sys/class/block/mmcblk2/device/type", "MMC\n")
        with patch("doctor.capacity", return_value={"total_mib": 7000, "available_mib": 1000}):
            report = doctor.collect(self.root)
        self.assertEqual(report["memory"]["total_mib"], 1024)
        self.assertEqual(report["memory"]["available_mib"], 512)
        self.assertEqual(len(report["warnings"]), 4)
        self.assertNotIn("secret", json.dumps(report))
        self.assertNotIn("/dev/mmcblk2p2", json.dumps(report))

    def test_json_cli(self):
        result = subprocess.run([sys.executable, "doctor.py", "--json"], check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout)["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
