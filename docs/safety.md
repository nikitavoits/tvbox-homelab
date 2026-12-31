# Safety and device compatibility

TV boxes shipped with the same product name may have different board revisions,
Wi-Fi chips or storage layouts. Verify your exact device before following any
future installation instructions.

- Back up internal storage and test recovery before modifying boot media.
- Never assume that a numbered mmcblk device is the internal eMMC.
- Prefer initial testing from removable USB/SD storage where supported.
- Do not mount or run filesystem repair against the wrong disk.
- Do not publish device serials, Wi-Fi credentials, VPN keys or private
  application configuration in diagnostic issues.
- Keep existing devices and working home automation instances unaffected.
- A low free-space warning is a heuristic, not proof of failure; eMMC health
  cannot be determined from free space alone.

The initial doctor is read-only and has no installer or disk-writing commands.
It does not verify firmware integrity or filesystem health.
