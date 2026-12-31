# Contributing

Issues and small pull requests are welcome. Russian and English are supported.

For hardware reports, include the board/SoC, RAM, storage type, OS, kernel,
and redacted output of `python3 doctor.py --json`. Never post secrets or full
disk images. Describe what has actually been tested and distinguish assumptions
from observations.

For code, prefer Python standard library and read-only defaults. Avoid root-only
operations in diagnostics. Run `python3 -m unittest discover -s tests -v`
before submitting changes. Add synthetic tests for new hardware detection logic.
