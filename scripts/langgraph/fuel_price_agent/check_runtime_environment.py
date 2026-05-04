from __future__ import annotations

import argparse
import ctypes.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from importlib import metadata
from typing import Any
from urllib.request import urlretrieve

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

# Official Microsoft installer URL for the latest x64 VC++ runtime package.
VC_REDIST_X64_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
HOMEBREW_INSTALL_SCRIPT_URL = "https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"
HOMEBREW_LIBOMP_FORMULA_URL = "https://formulae.brew.sh/formula/libomp"

# ONNX Runtime depends on these DLLs being present on Windows.
VC_RUNTIME_REQUIRED_DLLS = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll")

# Success codes returned by vc_redist installer.
VC_REDIST_SUCCESS_EXIT_CODES = {0, 1638, 3010}

# Project root resolved from this module path.
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Runtime profile used by Fuel Price Agent bootstrap installs.
FUEL_AGENT_RUNTIME_REQUIREMENTS_PATH = PROJECT_ROOT / "requirements-runtime.txt"


# Cross-platform installer links exposed in the runtime report.
def installer_links_catalog() -> dict[str, list[dict[str, str]]]:
    return {
        "windows": [
            {
                "name": "Microsoft Visual C++ Redistributable (x64)",
                "url": VC_REDIST_X64_URL,
            }
        ],
        "macos": [
            {
                "name": "Homebrew Installer Script",
                "url": HOMEBREW_INSTALL_SCRIPT_URL,
            },
            {
                "name": "Homebrew libomp Formula",
                "url": HOMEBREW_LIBOMP_FORMULA_URL,
            },
        ],
    }


# Return platform-aware locked versions for this interpreter runtime.
def locked_versions_for_current_runtime() -> dict[str, str]:
    locked_versions = dict(FUEL_AGENT_LOCKED_VERSIONS)
    # Docker image uses Python 3.10 where ONNX Runtime 1.25.1 wheels are unavailable.
    if sys.version_info < (3, 11):
        locked_versions["onnxruntime"] = "1.23.2"
    return locked_versions


# Return True when running on Windows.
def is_windows_host() -> bool:
    return os.name == "nt"


def is_macos_host() -> bool:
    return sys.platform == "darwin"


# Return the System32 path where VC runtime DLLs should exist.
def windows_system32_path() -> Path:
    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    return system_root / "System32"


# Check if Windows VC runtime DLLs needed by ONNX Runtime are present.
def check_windows_vc_runtime() -> dict[str, Any]:
    if not is_windows_host():
        return {
            "required": False,
            "ready": True,
            "missingDlls": [],
            "system32Path": "",
            "attemptedInstall": False,
            "installerExitCode": None,
            "error": "",
        }

    system32 = windows_system32_path()
    missing_dlls = [dll_name for dll_name in VC_RUNTIME_REQUIRED_DLLS if not (system32 / dll_name).exists()]
    return {
        "required": True,
        "ready": not missing_dlls,
        "missingDlls": missing_dlls,
        "system32Path": str(system32),
        "attemptedInstall": False,
        "installerExitCode": None,
        "error": "",
    }


# Try to install VC runtime silently on Windows when it is missing.
def install_windows_vc_runtime() -> dict[str, Any]:
    runtime_status = check_windows_vc_runtime()
    if not runtime_status["required"] or runtime_status["ready"]:
        return runtime_status

    with tempfile.TemporaryDirectory(prefix="fuel-agent-vcredist-") as temp_directory:
        installer_path = Path(temp_directory) / "vc_redist.x64.exe"

        try:
            urlretrieve(VC_REDIST_X64_URL, installer_path)
        except Exception as exc:
            runtime_status["attemptedInstall"] = True
            runtime_status["error"] = f"download failed: {exc}"
            return runtime_status

        try:
            completed = subprocess.run(
                [str(installer_path), "/install", "/quiet", "/norestart"],
                check=False,
                capture_output=True,
                text=True,
            )
        except Exception as exc:
            runtime_status["attemptedInstall"] = True
            runtime_status["error"] = f"installer execution failed: {exc}"
            return runtime_status

    installer_exit_code = int(completed.returncode)
    refreshed_status = check_windows_vc_runtime()
    refreshed_status["attemptedInstall"] = True
    refreshed_status["installerExitCode"] = installer_exit_code

    if installer_exit_code in VC_REDIST_SUCCESS_EXIT_CODES and refreshed_status["ready"]:
        refreshed_status["error"] = ""
        return refreshed_status

    stderr_preview = (completed.stderr or "").strip()[:300]
    stdout_preview = (completed.stdout or "").strip()[:300]
    refreshed_status["error"] = (
        f"installer exit code {installer_exit_code}; "
        f"stdout='{stdout_preview}' stderr='{stderr_preview}'"
    ).strip()
    return refreshed_status


def find_brew_executable() -> str | None:
    brew_executable = shutil.which("brew")
    if brew_executable:
        return brew_executable

    for candidate_path in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew"):
        if Path(candidate_path).exists():
            return candidate_path

    return None


def check_macos_libomp_runtime() -> dict[str, Any]:
    if not is_macos_host():
        return {
            "required": False,
            "ready": True,
            "missingComponents": [],
            "attemptedInstall": False,
            "installerExitCode": None,
            "installerUrl": HOMEBREW_INSTALL_SCRIPT_URL,
            "packageUrl": HOMEBREW_LIBOMP_FORMULA_URL,
            "brewPath": "",
            "error": "",
        }

    brew_executable = find_brew_executable()
    libomp_found = bool(ctypes.util.find_library("omp"))
    if not libomp_found:
        for dylib_path in (
            "/opt/homebrew/opt/libomp/lib/libomp.dylib",
            "/usr/local/opt/libomp/lib/libomp.dylib",
        ):
            if Path(dylib_path).exists():
                libomp_found = True
                break

    missing_components: list[str] = []
    if brew_executable is None:
        missing_components.append("homebrew")
    if not libomp_found:
        missing_components.append("libomp")

    return {
        "required": True,
        "ready": not missing_components,
        "missingComponents": missing_components,
        "attemptedInstall": False,
        "installerExitCode": None,
        "installerUrl": HOMEBREW_INSTALL_SCRIPT_URL,
        "packageUrl": HOMEBREW_LIBOMP_FORMULA_URL,
        "brewPath": brew_executable or "",
        "error": "",
    }


def install_macos_libomp_runtime() -> dict[str, Any]:
    runtime_status = check_macos_libomp_runtime()
    if not runtime_status["required"] or runtime_status["ready"]:
        return runtime_status

    install_exit_code: int | None = None

    # Install Homebrew first when missing.
    if "homebrew" in runtime_status["missingComponents"]:
        with tempfile.TemporaryDirectory(prefix="fuel-agent-homebrew-") as temp_directory:
            installer_path = Path(temp_directory) / "install_homebrew.sh"
            try:
                urlretrieve(HOMEBREW_INSTALL_SCRIPT_URL, installer_path)
            except Exception as exc:
                runtime_status["attemptedInstall"] = True
                runtime_status["error"] = f"homebrew installer download failed: {exc}"
                return runtime_status

            try:
                completed = subprocess.run(
                    ["/bin/bash", str(installer_path)],
                    check=False,
                    capture_output=True,
                    text=True,
                    env={**os.environ, "NONINTERACTIVE": "1"},
                )
            except Exception as exc:
                runtime_status["attemptedInstall"] = True
                runtime_status["error"] = f"homebrew installer execution failed: {exc}"
                return runtime_status

        install_exit_code = int(completed.returncode)
        if install_exit_code != 0:
            stderr_preview = (completed.stderr or "").strip()[:300]
            stdout_preview = (completed.stdout or "").strip()[:300]
            runtime_status["attemptedInstall"] = True
            runtime_status["installerExitCode"] = install_exit_code
            runtime_status["error"] = (
                f"homebrew installer exit code {install_exit_code}; "
                f"stdout='{stdout_preview}' stderr='{stderr_preview}'"
            )
            return runtime_status

    brew_executable = find_brew_executable()
    if brew_executable is None:
        runtime_status["attemptedInstall"] = True
        runtime_status["installerExitCode"] = install_exit_code
        runtime_status["error"] = "homebrew was not found after installation attempt"
        return runtime_status

    # Install libomp formula when missing.
    try:
        completed = subprocess.run(
            [brew_executable, "install", "libomp"],
            check=False,
            capture_output=True,
            text=True,
            env={**os.environ, "HOMEBREW_NO_AUTO_UPDATE": "1"},
        )
    except Exception as exc:
        runtime_status["attemptedInstall"] = True
        runtime_status["error"] = f"brew install libomp failed to start: {exc}"
        return runtime_status

    install_exit_code = int(completed.returncode)
    refreshed_status = check_macos_libomp_runtime()
    refreshed_status["attemptedInstall"] = True
    refreshed_status["installerExitCode"] = install_exit_code

    if install_exit_code == 0 and refreshed_status["ready"]:
        refreshed_status["error"] = ""
        return refreshed_status

    stderr_preview = (completed.stderr or "").strip()[:300]
    stdout_preview = (completed.stdout or "").strip()[:300]
    refreshed_status["error"] = (
        f"brew install libomp exit code {install_exit_code}; "
        f"stdout='{stdout_preview}' stderr='{stderr_preview}'"
    )
    return refreshed_status


def check_native_runtime_prerequisites() -> dict[str, Any]:
    if is_windows_host():
        windows_status = check_windows_vc_runtime()
        return {
            "platform": "windows",
            "required": bool(windows_status["required"]),
            "ready": bool(windows_status["ready"]),
            "primaryInstallerUrl": VC_REDIST_X64_URL,
            "secondaryInstallerUrl": "",
            "details": windows_status,
        }

    if is_macos_host():
        macos_status = check_macos_libomp_runtime()
        return {
            "platform": "macos",
            "required": bool(macos_status["required"]),
            "ready": bool(macos_status["ready"]),
            "primaryInstallerUrl": HOMEBREW_INSTALL_SCRIPT_URL,
            "secondaryInstallerUrl": HOMEBREW_LIBOMP_FORMULA_URL,
            "details": macos_status,
        }

    return {
        "platform": "other",
        "required": False,
        "ready": True,
        "primaryInstallerUrl": "",
        "secondaryInstallerUrl": "",
        "details": {
            "required": False,
            "ready": True,
            "error": "",
        },
    }


def install_native_runtime_prerequisites() -> dict[str, Any]:
    if is_windows_host():
        windows_status = install_windows_vc_runtime()
        return {
            "platform": "windows",
            "required": bool(windows_status["required"]),
            "ready": bool(windows_status["ready"]),
            "primaryInstallerUrl": VC_REDIST_X64_URL,
            "secondaryInstallerUrl": "",
            "details": windows_status,
        }

    if is_macos_host():
        macos_status = install_macos_libomp_runtime()
        return {
            "platform": "macos",
            "required": bool(macos_status["required"]),
            "ready": bool(macos_status["ready"]),
            "primaryInstallerUrl": HOMEBREW_INSTALL_SCRIPT_URL,
            "secondaryInstallerUrl": HOMEBREW_LIBOMP_FORMULA_URL,
            "details": macos_status,
        }

    return {
        "platform": "other",
        "required": False,
        "ready": True,
        "primaryInstallerUrl": "",
        "secondaryInstallerUrl": "",
        "details": {
            "required": False,
            "ready": True,
            "error": "",
        },
    }


def install_runtime_requirements(requirements_path: Path) -> dict[str, Any]:
    if not requirements_path.exists():
        return {
            "attemptedInstall": False,
            "ready": False,
            "requirementsPath": str(requirements_path),
            "installerExitCode": None,
            "error": "requirements file not found",
        }

    try:
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "-r",
                str(requirements_path),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    except Exception as exc:
        return {
            "attemptedInstall": True,
            "ready": False,
            "requirementsPath": str(requirements_path),
            "installerExitCode": None,
            "error": f"requirements install failed to start: {exc}",
        }

    install_exit_code = int(completed.returncode)
    if install_exit_code == 0:
        return {
            "attemptedInstall": True,
            "ready": True,
            "requirementsPath": str(requirements_path),
            "installerExitCode": install_exit_code,
            "error": "",
        }

    stderr_preview = (completed.stderr or "").strip()[:300]
    stdout_preview = (completed.stdout or "").strip()[:300]
    return {
        "attemptedInstall": True,
        "ready": False,
        "requirementsPath": str(requirements_path),
        "installerExitCode": install_exit_code,
        "error": f"pip install exit code {install_exit_code}; stdout='{stdout_preview}' stderr='{stderr_preview}'",
    }


def check_ocr_runtime() -> dict[str, Any]:
    try:
        import numpy as np
        from .page_fetcher import get_rapidocr_engine
    except Exception as exc:
        return {
            "enabled": False,
            "healthy": False,
            "error": f"import failed: {exc}",
        }

    try:
        engine = get_rapidocr_engine()
        if engine is None:
            return {
                "enabled": False,
                "healthy": False,
                "error": "RapidOCR engine initialization failed",
            }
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


def build_runtime_report(*, build: bool = False) -> dict[str, object]:
    native_runtime_status = (
        install_native_runtime_prerequisites()
        if build
        else check_native_runtime_prerequisites()
    )
    vc_runtime_status = check_windows_vc_runtime()
    macos_runtime_status = check_macos_libomp_runtime()
    requirements_bootstrap_status = (
        install_runtime_requirements(FUEL_AGENT_RUNTIME_REQUIREMENTS_PATH)
        if build
        else {
            "attemptedInstall": False,
            "ready": True,
            "requirementsPath": str(FUEL_AGENT_RUNTIME_REQUIREMENTS_PATH),
            "installerExitCode": None,
            "error": "",
        }
    )

    packages: list[dict[str, str]] = []
    mismatches: list[dict[str, str]] = []
    missing: list[dict[str, str]] = []
    locked_versions = locked_versions_for_current_runtime()

    for package_name, expected_version in locked_versions.items():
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
    is_locked_profile = (
        bool(requirements_bootstrap_status.get("ready"))
        and
        not missing
        and not mismatches
        and bool(ocr_status.get("healthy"))
        and bool(native_runtime_status.get("ready"))
    )

    return {
        "pythonExecutable": sys.executable,
        "pythonVersion": sys.version.split(" ")[0],
        "selectedInstallerPlatform": native_runtime_status.get("platform", "other"),
        "installerLinks": installer_links_catalog(),
        "packages": packages,
        "missing": missing,
        "mismatches": mismatches,
        "nativeRuntime": native_runtime_status,
        "vcRuntime": vc_runtime_status,
        "macosRuntime": macos_runtime_status,
        "requirementsBootstrap": requirements_bootstrap_status,
        "ocrStatus": ocr_status,
        "isLockedProfile": is_locked_profile,
    }


# Build parser used by CLI mode.
def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check Fuel Price Agent runtime parity and OCR health. "
            "Use --build to auto-install runtime requirements and native OCR prerequisites for Windows/macOS."
        )
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="Install requirements-runtime.txt and bootstrap native runtime prerequisites before validation.",
    )
    return parser


def main() -> int:
    parser = build_argument_parser()
    args = parser.parse_args()

    report = build_runtime_report(build=bool(args.build))
    print(json.dumps(report, indent=2))
    return 0 if report["isLockedProfile"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
