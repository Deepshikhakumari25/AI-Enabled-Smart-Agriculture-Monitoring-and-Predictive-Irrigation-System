"""Programmatic audit of the 12 social graphics.

Checks exact filenames, dimensions, PNG integrity, non-blank content and
near-duplicates (average hash). Run from the repository root:
    python scripts/verify_social_graphics.py
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parent.parent
LINKEDIN = ROOT / "screenshots/LinkedIn"
INSTAGRAM = ROOT / "screenshots/Instagram"

LINKEDIN_FILES = [
    "01-project-cover.png",
    "02-problem-and-solution.png",
    "03-system-architecture.png",
    "04-iot-hardware-simulation.png",
    "05-mqtt-backend-and-dashboard.png",
    "06-smart-irrigation-and-analytics.png",
    "07-project-results-and-future-scope.png",
]
INSTAGRAM_FILES = [
    "01-project-introduction.png",
    "02-smart-sensor-monitoring.png",
    "03-iot-system-architecture.png",
    "04-predictive-irrigation-automation.png",
    "05-complete-project-showcase.png",
]


def average_hash(image: Image.Image, size: int = 8) -> str:
    grayscale = image.convert("L").resize((size, size), Image.Resampling.LANCZOS)
    pixels = list(grayscale.tobytes())
    mean = sum(pixels) / len(pixels)
    return "".join("1" if pixel > mean else "0" for pixel in pixels)


def hamming(a: str, b: str) -> int:
    return sum(1 for x, y in zip(a, b) if x != y)


def main() -> int:
    problems: list[str] = []
    hashes: dict[str, str] = {}

    manifest_path = ROOT / "assets/social-media/graphics-manifest.json"
    if not manifest_path.exists():
        problems.append("graphics manifest is missing")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected_url = (
            "https://github.com/Deepshikhakumari25/"
            "AI-Enabled-Smart-Agriculture-Monitoring-and-Predictive-Irrigation-System"
        )
        if manifest["design"]["footer"] != expected_url:
            problems.append(
                f"manifest footer URL is wrong: {manifest['design']['footer']}"
            )
        if len(manifest["linkedin"]) != 7:
            problems.append("manifest does not list 7 LinkedIn graphics")
        if len(manifest["instagram"]) != 5:
            problems.append("manifest does not list 5 Instagram graphics")
        if manifest.get("issues"):
            problems.append(f"generator reported layout issues: {manifest['issues']}")
        print(f"Manifest footer URL: {manifest['design']['footer']}")
        print("Manifest footer URL matches the target repository: "
              f"{manifest['design']['footer'] == expected_url}")

    for label, directory, expected, size in (
        ("LinkedIn", LINKEDIN, LINKEDIN_FILES, (1200, 627)),
        ("Instagram", INSTAGRAM, INSTAGRAM_FILES, (1080, 1350)),
    ):
        actual = sorted(path.name for path in directory.glob("*.png"))
        print(f"{label}: {len(actual)} PNG files (expected {len(expected)})")
        if actual != sorted(expected):
            problems.append(f"{label}: file list mismatch: {actual}")
        for filename in expected:
            path = directory / filename
            if not path.exists():
                problems.append(f"{label}: missing {filename}")
                continue
            try:
                with Image.open(path) as image:
                    image.verify()
            except Exception as exc:  # noqa: BLE001
                problems.append(f"{label}: {filename} is not a valid PNG: {exc}")
                continue
            with Image.open(path) as image:
                if image.size != size:
                    problems.append(f"{label}: {filename} size {image.size} != {size}")
                stat = ImageStat.Stat(image.convert("RGB"))
                spread = sum(stat.stddev) / 3
                colors = len(image.convert("RGB").getcolors(maxcolors=1_000_000) or [])
                if spread < 5:
                    problems.append(f"{label}: {filename} looks blank (stddev {spread:.1f})")
                if colors < 50:
                    problems.append(f"{label}: {filename} has too few colors ({colors})")
                digest = average_hash(image)
                for other_name, other_hash in hashes.items():
                    if hamming(digest, other_hash) <= 4:
                        problems.append(
                            f"{label}: {filename} is nearly identical to {other_name}"
                        )
                hashes[f"{label}/{filename}"] = digest
                print(
                    f"  OK {filename:<44} {image.size[0]}x{image.size[1]} "
                    f"colors={colors:<6} stddev={spread:5.1f}"
                )

    print()
    if problems:
        print(f"PROBLEMS ({len(problems)}):")
        for problem in problems:
            print(f"  - {problem}")
        print("GRAPHICS AUDIT: FAIL")
        return 1
    print("All 12 graphics: correct dimensions, valid PNG, non-blank, all distinct.")
    print("GRAPHICS AUDIT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
