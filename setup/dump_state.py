#!/usr/bin/env python3
"""dump_state.py — xuất storage_state (cookies + localStorage) từ profile game8.

Chạy 1 lần trên máy đang có profile game8 đã đăng nhập (vd Cloud Shell):
    python3 setup/dump_state.py /tmp/game8_state.json
Rồi dán nội dung file làm GitHub secret GAME8_STATE_JSON.
"""
import fcntl
import json
import os
import sys

from playwright.sync_api import sync_playwright


def main():
    prof = os.environ.get("GVH_PROFILE", os.path.expanduser("~/.cache/gvh_profile_game8"))
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/game8_state.json"
    lock = open(os.environ.get("BRIDGE_LOCK", "/tmp/bridge.lock"), "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(prof, headless=True)
        st = ctx.storage_state()
        ctx.close()
    open(out, "w").write(json.dumps(st))
    hosts = sorted({o.get("origin", "") for o in st.get("origins", [])})
    print("saved", out)
    print("cookies:", len(st.get("cookies", [])), "origins:", hosts)


if __name__ == "__main__":
    main()
