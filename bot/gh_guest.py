#!/usr/bin/env python3
"""gh_guest.py — chạy N slot guest trên GitHub Actions.

- Nạp storage_state game8 (secret GAME8_STATE_JSON) cho từng slot profile.
- Theo dõi gist công khai (GIST_RAW_URL) -> ghi /tmp/othello.log cho guest_fleet.py.
- Chạy guest_fleet.py với FLEET_BASE riêng của shard, tối đa --minutes phút.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path


def sync_gist(url, out, stop):
    last = None
    while not stop.is_set():
        try:
            txt = urllib.request.urlopen(url, timeout=15).read().decode().strip()
            m = re.search(r"id=(\d+)(?:\s+entrance=(\d+))?", txt)
            if m:
                line = f"tạo bàn id={m.group(1)} entrance={m.group(2) or 6000}\n"
                if line != last:
                    with open(out, "a") as f:
                        f.write(line)
                    last = line
                    print("[gist]", line.strip(), flush=True)
        except Exception as e:
            print("[gist] err:", e, flush=True)
        time.sleep(5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slots", type=int, default=4)
    ap.add_argument("--shard", type=int, default=1)
    ap.add_argument("--minutes", type=int, default=330)
    ap.add_argument("--gist-raw", default=os.environ.get("GIST_RAW_URL", ""))
    ap.add_argument("--state", default="/tmp/game8_state.json")
    a = ap.parse_args()

    if not a.gist_raw:
        sys.exit("thiếu GIST_RAW_URL")
    state_json = os.environ.get("GAME8_STATE_JSON", "")
    if state_json and not os.path.exists(a.state):
        open(a.state, "w").write(state_json)
    state_file = ""
    if os.path.exists(a.state):
        st = json.load(open(a.state))
        hosts = " ".join(sorted({o.get("origin", "") for o in st.get("origins", [])}))
        print(f"[state] cookies={len(st.get('cookies', []))} origins={hosts}", flush=True)
        state_file = a.state
    else:
        print("[state] không có state — dùng profile mới (bridge tự lấy JWT)", flush=True)

    base = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / f"fleet_s{a.shard}"
    base.mkdir(parents=True, exist_ok=True)

    owner_log = "/tmp/othello.log"
    open(owner_log, "w").close()
    stop = threading.Event()
    threading.Thread(target=sync_gist, args=(a.gist_raw, owner_log, stop), daemon=True).start()

    env = dict(os.environ)
    if state_file:
        env["GVH_STATE_JSON"] = state_file
    env.update(
        FLEET_BASE=str(base),
        SLOTS=str(a.slots),
        OWNER_LOG=owner_log,
        PYTHONUNBUFFERED="1",
    )
    print(f"[gh_guest] shard={a.shard} slots={a.slots} minutes={a.minutes} base={base}", flush=True)
    p = subprocess.Popen([sys.executable, "-u", "guest_fleet.py"],
                         cwd=str(Path(__file__).resolve().parent), env=env)
    deadline = time.time() + a.minutes * 60
    while time.time() < deadline and p.poll() is None:
        time.sleep(10)
    stop.set()
    p.terminate()
    try:
        p.wait(20)
    except Exception:
        p.kill()
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
