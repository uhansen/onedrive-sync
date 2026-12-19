#!/usr/bin/env python3
"""Open folders and reveal files with the desktop's configured file manager."""

import argparse
import json
from pathlib import Path
import subprocess


class LaunchError(RuntimeError):
    pass


def run_command(command, timeout):
    try:
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as error:
        raise LaunchError(f"Command not found: {command[0]}") from error
    except subprocess.TimeoutExpired as error:
        raise LaunchError(f"Timed out launching {command[0]}") from error
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip()
        raise LaunchError(detail or f"{command[0]} exited with status {error.returncode}") from error


def launch_command(command, settle_seconds=1):
    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except FileNotFoundError as error:
        raise LaunchError(f"Command not found: {command[0]}") from error
    try:
        exit_code = process.wait(timeout=settle_seconds)
    except subprocess.TimeoutExpired:
        return
    if exit_code != 0:
        raise LaunchError(f"{command[0]} exited with status {exit_code}")


def open_folder(path, launcher=launch_command):
    folder = Path(path).expanduser().resolve()
    launcher(["xdg-open", str(folder)])
    return "Opened folder"


def reveal_file(path, runner=run_command, launcher=launch_command):
    file_path = Path(path).expanduser().resolve()
    uri = file_path.as_uri()
    try:
        runner(
            [
                "gdbus",
                "call",
                "--session",
                "--dest",
                "org.freedesktop.FileManager1",
                "--object-path",
                "/org/freedesktop/FileManager1",
                "--method",
                "org.freedesktop.FileManager1.ShowItems",
                f"[{json.dumps(uri)}]",
                "",
            ],
            5,
        )
        return "Revealed file"
    except LaunchError:
        open_folder(file_path.parent, launcher)
        return "File selection unavailable; opened containing folder"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("folder", "reveal"))
    parser.add_argument("path")
    args = parser.parse_args()
    try:
        message = open_folder(args.path) if args.action == "folder" else reveal_file(args.path)
    except LaunchError as error:
        parser.exit(1, str(error) + "\n")
    print(message)


if __name__ == "__main__":
    main()
