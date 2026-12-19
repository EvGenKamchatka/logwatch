"""Сбор журнала роутера через ros-ro и доступность по успеху опроса."""
import os
import subprocess
import sys

from .config import Router

MAX_LINES = 500
TIMEOUT_S = 30


def collect_log(router: Router, ros_ro: str, profiles_ini: str) -> tuple:
    """("ok" | "unreachable" | "auth_error", последние до 500 строк журнала).

    ros-ro сам подставляет пароль через свой askpass; профили бота —
    в profiles_ini (env ROS_RO_PROFILES).
    """
    env = dict(os.environ, ROS_RO_PROFILES=profiles_ini)
    try:
        proc = subprocess.run(
            [sys.executable, ros_ro, router.profile, "/log print"],
            env=env, timeout=TIMEOUT_S, capture_output=True, text=True)
    except (subprocess.TimeoutExpired, OSError):
        return "unreachable", []
    out = (proc.stdout or "") + (proc.stderr or "")
    if "Permission denied" in out:
        return "auth_error", []
    if proc.returncode != 0:
        return "unreachable", []
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    return "ok", lines[-MAX_LINES:]


class Runner:
    """Доступность роутеров по успеху опроса: 5 подряд не-ok → «down»."""

    def __init__(self, max_fails: int = 5):
        self.max_fails = max_fails
        self._state = {}

    def note(self, profile: str, status: str, now: float):
        """None, либо "down" один раз, либо "up:<секунд>" при восстановлении."""
        st = self._state.setdefault(profile, {"fails": 0, "down_since": None})
        if status == "ok":
            down_since = st["down_since"]
            st["fails"] = 0
            st["down_since"] = None
            if down_since is not None:
                return f"up:{int(now - down_since)}"
            return None
        if status == "auth_error":
            return None
        if st["down_since"] is not None:
            return None
        st["fails"] += 1
        if st["fails"] >= self.max_fails:
            st["down_since"] = now
            return "down"
        return None
