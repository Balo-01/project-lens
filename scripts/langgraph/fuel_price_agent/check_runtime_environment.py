from __future__ import annotations

import json
import sys
from importlib import metadata

# Pinned package versions that were validated with the current Fuel Price Agent behavior.
FUEL_AGENT_LOCKED_VERSIONS: dict[str, str] = {
    "openai": "2.33.0",
    "pydantic": "2.13.3",
    "python-dotenv": "1.2.2",
    "requests": "2.33.1",
    "pycountry": "26.2.16",
    "country-converter": "1.3.2",
    "pycountry-convert": "0.7.2",
    "rapidocr-onnxruntime": "1.4.4",
    "tiktoken": "0.12.0",
}


def build_runtime_report() -> dict[str, object]:
    packages: list[dict[str, str]] = []
    mismatches: list[dict[str, str]] = []
    missing: list[dict[str, str]] = []

    for package_name, expected_version in FUEL_AGENT_LOCKED_VERSIONS.items():
        try:
            installed_version = metadata.version(package_name)
        except metadata.PackageNotFoundError:
            installed_version = ""

        package_row = {
            "package": package_name,
            "expected": expected_version,
            "installed": installed_version or "missing",
        }
        packages.append(package_row)

        if not installed_version:
            missing.append(package_row)
        elif installed_version != expected_version:
            mismatches.append(package_row)

    return {
        "pythonExecutable": sys.executable,
        "pythonVersion": sys.version.split(" ")[0],
        "packages": packages,
        "missing": missing,
        "mismatches": mismatches,
        "isLockedProfile": not missing and not mismatches,
    }


def main() -> int:
    report = build_runtime_report()
    print(json.dumps(report, indent=2))
    return 0 if report["isLockedProfile"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
