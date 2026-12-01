"""Open a URL in the default browser. On WSL, open the Windows default browser."""

from __future__ import annotations

import platform
import shutil
import subprocess
import webbrowser
from typing import Protocol


class Launcher(Protocol):
    def open(self, url: str) -> None: ...


def is_wsl() -> bool:
    return "microsoft" in platform.uname().release.lower()


class DefaultBrowser:
    def open(self, url: str) -> None:
        if is_wsl():
            for cmd in (["wslview", url], ["explorer.exe", url]):
                if shutil.which(cmd[0]):
                    # explorer.exe gives exit code 1 also when it opens the URL.
                    subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
        webbrowser.open(url)


class NoBrowser:
    def open(self, url: str) -> None:
        print(f"Open {url}")
