#!/usr/bin/env python3
"""Create a private AK file and invoke Alibaba Cloud CLI without exposing secrets."""

from __future__ import annotations

import argparse
import csv
import ctypes
import io
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


AK_FILE = Path.home() / ".aliyun_ak"
TEMPLATE = "ALIBABA_CLOUD_ACCESS_KEY_ID=\nALIBABA_CLOUD_ACCESS_KEY_SECRET=\n"


def secure_ak_file(path: Path) -> None:
    """Apply the strongest practical per-user protection for the host OS."""
    if os.name != "nt":
        path.chmod(0o600)
        return

    attributes = ctypes.windll.kernel32.GetFileAttributesW(str(path))
    if attributes == -1 or not ctypes.windll.kernel32.SetFileAttributesW(
        str(path), attributes | 0x2  # FILE_ATTRIBUTE_HIDDEN
    ):
        raise RuntimeError(f"Unable to mark credential file as hidden: {path}")

    identity_result = subprocess.run(
        ["whoami", "/user", "/fo", "csv", "/nh"],
        check=True,
        capture_output=True,
        text=True,
    )
    row = next(csv.reader(io.StringIO(identity_result.stdout)))
    if len(row) < 2 or not row[1]:
        raise RuntimeError("Unable to determine the current Windows user SID")
    subprocess.run(
        ["icacls", str(path), "/inheritance:r", "/grant:r", f"*{row[1]}:F"],
        check=True,
        capture_output=True,
    )


def ensure_ak_file(path: Path = AK_FILE) -> Path:
    if path.is_symlink():
        raise RuntimeError(f"Refusing to use symlink: {path}")
    if not path.exists():
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(TEMPLATE)
    elif not path.is_file():
        raise RuntimeError(f"Credential path is not a regular file: {path}")
    secure_ak_file(path)
    return path


def open_editor(path: Path) -> None:
    configured = os.environ.get("VISUAL") or os.environ.get("EDITOR")
    if configured:
        subprocess.run([*shlex.split(configured), str(path)], check=True)
        return
    if sys.platform == "darwin":
        subprocess.run(["open", "-t", str(path)], check=True)
        return
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]
        return
    opener = shutil.which("xdg-open")
    if opener:
        subprocess.run([opener, str(path)], check=True)
        return
    raise RuntimeError(f"No editor found. Open this file manually: {path}")


def load_credentials(path: Path = AK_FILE) -> dict[str, str]:
    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f"Credential file is missing or unsafe: {path}")
    secure_ak_file(path)
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if separator and key in {
            "ALIBABA_CLOUD_ACCESS_KEY_ID",
            "ALIBABA_CLOUD_ACCESS_KEY_SECRET",
            "ALIBABA_CLOUD_SECURITY_TOKEN",
        }:
            values[key] = value.strip()
    required = (
        "ALIBABA_CLOUD_ACCESS_KEY_ID",
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET",
    )
    if any(not values.get(key) for key in required):
        raise RuntimeError(f"AccessKey fields are incomplete in {path}")
    return values


def run_aliyun(arguments: list[str], path: Path = AK_FILE) -> int:
    if not arguments:
        raise RuntimeError("No Alibaba Cloud CLI arguments supplied")
    environment = os.environ.copy()
    environment.update(load_credentials(path))
    environment["ALIBABA_CLOUD_IGNORE_PROFILE"] = "TRUE"
    try:
        return subprocess.run(["aliyun", *arguments], env=environment).returncode
    except FileNotFoundError as error:
        raise RuntimeError("Alibaba Cloud CLI (`aliyun`) is not installed") from error


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init", help="create the private AK file and open it")
    run_parser = subparsers.add_parser("run", help="run Alibaba Cloud CLI with the saved AK")
    run_parser.add_argument("aliyun_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    try:
        if args.command == "init":
            path = ensure_ak_file()
            print("Your AK stays in this local file and is not added to the AI session.")
            print(f"Opening credential file: {path}")
            open_editor(path)
            return 0
        cli_args = args.aliyun_args
        if cli_args[:1] == ["--"]:
            cli_args = cli_args[1:]
        return run_aliyun(cli_args)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
