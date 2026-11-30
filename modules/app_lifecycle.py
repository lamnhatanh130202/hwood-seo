# -*- coding: utf-8 -*-
"""
Quản lý vòng đời tiến trình của HWOOD SEO Assistant:
- Theo dõi PID của Streamlit Server (.streamlit_server.pid) và Bot Farm (.bot_farm.pid)
- Dừng triệt để cả cây tiến trình (process tree) trên Windows bằng taskkill /F /T
- Đóng sạch bot Chromium (bot_profiles) và cửa sổ app (.app_profile) khi tắt app
"""
import json
import os
import subprocess
import sys
import time

DEFAULT_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREATE_NO_WINDOW = 0x08000000 if sys.platform.startswith("win") else 0


def _pid_file(base_dir: str, name: str) -> str:
    return os.path.join(base_dir, name)


def write_pid(base_dir: str, filename: str, pid: int) -> None:
    try:
        with open(_pid_file(base_dir, filename), "w", encoding="utf-8") as f:
            f.write(str(int(pid)))
    except Exception:
        pass


def read_pid(base_dir: str, filename: str):
    path = _pid_file(base_dir, filename)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read().strip()
        return int(raw) if raw.isdigit() else None
    except Exception:
        return None


def remove_file_safe(path: str) -> None:
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def is_pid_alive(pid: int) -> bool:
    if not pid or pid <= 0:
        return False
    if sys.platform.startswith("win"):
        try:
            res = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                capture_output=True,
                text=True,
                creationflags=CREATE_NO_WINDOW,
                timeout=5,
            )
            return str(pid) in (res.stdout or "")
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def kill_pid_tree(pid: int) -> bool:
    """Dừng tiến trình và toàn bộ tiến trình con của nó."""
    if not pid or pid <= 0:
        return False
    if sys.platform.startswith("win"):
        try:
            res = subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True,
                text=True,
                creationflags=CREATE_NO_WINDOW,
                timeout=8,
            )
            return res.returncode == 0
        except Exception:
            return False
    try:
        import signal
        os.kill(pid, signal.SIGTERM)
        return True
    except Exception:
        return False


def find_pids_by_cmdline(keywords: list, process_names: list = None) -> list:
    """Tìm PID theo chuỗi CommandLine trên Windows bằng Get-CimInstance Win32_Process."""
    if not sys.platform.startswith("win") or not keywords:
        return []
    conds = " -and ".join(
        f"$_.CommandLine -like '*{kw.replace(chr(39), chr(39)*2)}*'" for kw in keywords
    )
    if process_names:
        names_arr = ",".join(f"'{n}'" for n in process_names)
        name_filter = f"($_.Name -in @({names_arr})) -and "
    else:
        name_filter = ""
    ps_cmd = (
        f"Get-CimInstance Win32_Process | "
        f"Where-Object {{ {name_filter}$_.CommandLine -and ({conds}) }} | "
        f"Select-Object -ExpandProperty ProcessId"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            creationflags=CREATE_NO_WINDOW,
            timeout=10,
        )
        pids = []
        for line in (res.stdout or "").splitlines():
            line = line.strip()
            if line.isdigit():
                pids.append(int(line))
        return pids
    except Exception:
        return []


def is_app_browser_running(base_dir: str = DEFAULT_BASE_DIR) -> bool:
    """Kiểm tra cửa sổ Chrome/Edge App Mode (.app_profile) còn mở hay không."""
    pids = find_pids_by_cmdline([".app_profile"], ["chrome.exe", "msedge.exe"])
    return len(pids) > 0


def _mark_progress_stopped(base_dir: str) -> None:
    prog_path = os.path.join(base_dir, "bot_farm_progress.json")
    if not os.path.exists(prog_path):
        return
    try:
        with open(prog_path, "r", encoding="utf-8") as f:
            prog = json.load(f)
        if isinstance(prog, dict):
            prog.setdefault("_summary", {})["status"] = "stopped"
            for k, v in prog.items():
                if k != "_summary" and isinstance(v, dict) and v.get("status") in [
                    "running", "starting", "dwelling", "resting", "waiting_captcha"
                ]:
                    v["status"] = "done"
                    v["detail"] = "Đã dừng bởi người dùng"
            with open(prog_path, "w", encoding="utf-8") as f:
                json.dump(prog, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def stop_bot_farm(base_dir: str = DEFAULT_BASE_DIR) -> None:
    """Dừng toàn bộ hệ thống 5 bot và các cửa sổ Chromium con của bot."""
    # 1. Tạo file cờ dừng để các luồng bot đang chạy tự thoát nếu kịp kiểm tra
    flag_path = _pid_file(base_dir, ".bot_stop.flag")
    try:
        with open(flag_path, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
    except Exception:
        pass

    # 2. Kill theo PID đã lưu
    bot_pid = read_pid(base_dir, ".bot_farm.pid")
    if bot_pid and bot_pid != os.getpid():
        kill_pid_tree(bot_pid)
    remove_file_safe(_pid_file(base_dir, ".bot_farm.pid"))

    # 3. Quét & kill các tiến trình run_bot_farm.py hoặc Chromium bot_profiles còn sót
    for pid in find_pids_by_cmdline(["run_bot_farm.py"], ["python.exe", "pythonw.exe"]):
        if pid != os.getpid():
            kill_pid_tree(pid)
    for pid in find_pids_by_cmdline(["bot_profiles"], ["chrome.exe", "chromium.exe", "msedge.exe"]):
        kill_pid_tree(pid)

    _mark_progress_stopped(base_dir)


def stop_entire_app(base_dir: str = DEFAULT_BASE_DIR, close_browser: bool = True) -> None:
    """Dừng toàn bộ Bot Farm, Streamlit Server và cửa sổ App."""
    current_pid = os.getpid()

    # 1. Dừng 5 bot trước
    stop_bot_farm(base_dir)

    # 2. Đóng cửa sổ trình duyệt App Mode (.app_profile) nếu được yêu cầu
    if close_browser:
        for pid in find_pids_by_cmdline([".app_profile"], ["chrome.exe", "msedge.exe"]):
            if pid != current_pid:
                kill_pid_tree(pid)

    # 3. Dừng Streamlit Server (theo PID lưu và theo CommandLine)
    st_pid = read_pid(base_dir, ".streamlit_server.pid")
    if st_pid and st_pid != current_pid:
        kill_pid_tree(st_pid)
    remove_file_safe(_pid_file(base_dir, ".streamlit_server.pid"))

    for pid in find_pids_by_cmdline(["streamlit", "app.py"], ["python.exe", "pythonw.exe"]):
        if pid != current_pid:
            kill_pid_tree(pid)

    # 4. Dọn launcher watchdog nếu có
    l_pid = read_pid(base_dir, ".launcher_watchdog.pid")
    if l_pid and l_pid != current_pid:
        kill_pid_tree(l_pid)
    remove_file_safe(_pid_file(base_dir, ".launcher_watchdog.pid"))
