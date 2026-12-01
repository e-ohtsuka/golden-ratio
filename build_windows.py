from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("Run this build on Windows.")

    root = Path(__file__).resolve().parent
    subprocess.run(
        [
            sys.executable, "-m", "PyInstaller",
            "--clean", "--noconfirm", "--onefile", "--windowed",
            "--name", "GoldenRatio",
            "--manifest", str(root / "GoldenRatio.manifest"),
            "--add-data", f"{root / 'design_theme.json'}:.",
            "--distpath", str(root / "dist"),
            "--workpath", str(root / "build" / "pyinstaller"),
            "--specpath", str(root / "build"),
            "golden-ratio.py",
        ],
        cwd=root,
        check=True,
    )


if __name__ == "__main__":
    main()
