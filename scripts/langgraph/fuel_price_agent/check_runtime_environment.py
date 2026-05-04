from __future__ import annotations

import json
import sys
from importlib import metadata
from typing import Any

# Pinned package versions that were validated with the current Fuel Price Agent behavior.
FUEL_AGENT_LOCKED_VERSIONS: dict[str, str] = {
    "openai": "2.33.0",
    "pydantic": "2.13.3",
    "python-dotenv": "1.2.2",
    "requests": "2.33.1",
    "pycountry": "26.2.16",
    "country-converter": "1.3.2",
    "pycountry-convert": "0.7.2",
    "rapidocr-onnxruntime": "1.2.3",
    "onnxruntime": "1.25.1",
    "tiktoken": "0.12.0",
}


def check_ocr_runtime() -> dict[str, Any]:
    try:
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
    except Exception as exc:
        return {
            "enabled": False,
            "healthy": False,
            "error": f"import failed: {exc}",
        }

    try:
        engine = RapidOCR()
        dummy_image = np.zeros((64, 320, 3), dtype=np.uint8)
        engine(dummy_image)
        return {
            "enabled": True,
            "healthy": True,
            "error": "",
        }
    except Exception as exc:
        return {
            "enabled": True,
            "healthy": False,
            "error": f"runtime failed: {exc}",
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

    ocr_status = check_ocr_runtime()
    is_locked_profile = not missing and not mismatches and bool(ocr_status.get("healthy"))

    return {
        "pythonExecutable": sys.executable,
        "pythonVersion": sys.version.split(" ")[0],
        "packages": packages,
        "missing": missing,
        "mismatches": mismatches,
        "ocrStatus": ocr_status,
        "isLockedProfile": is_locked_profile,
    }


def main() -> int:
    report = build_runtime_report()
    print(json.dumps(report, indent=2))
    return 0 if report["isLockedProfile"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
