#!/usr/bin/env python3
"""owner_share.py — đẩy id bàn chủ mới nhất lên GitHub Gist công khai.

Bot chủ (máy khác) tạo bàn mới sau mỗi ván; script này theo dõi log chủ và
PATCH gist để bot con trên GitHub Actions đọc được id bàn hiện tại.

Env:
  OWNER_LOG     log của bot chủ (mặc định /tmp/othello.log)
  GIST_ID       id gist (bắt buộc)
  GITHUB_TOKEN  token có scope gist (bắt buộc)
  GIST_FILE     tên file trong gist (mặc định table.txt)
"""
import json
import os
import re
import time
import urllib.request

LOG = os.environ.get("OWNER_LOG", "/tmp/othello.log")
GIST_ID = os.environ.get("GIST_ID", "")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
GIST_FILE = os.environ.get("GIST_FILE", "table.txt")
INTERVAL = float(os.environ.get("SHARE_INTERVAL", "2"))


def main():
    if not GIST_ID or not TOKEN:
        raise SystemExit("thiếu GIST_ID/GITHUB_TOKEN")
    last = None
    print(f"[share] log={LOG} gist={GIST_ID} file={GIST_FILE}", flush=True)
    while True:
        try:
            txt = open(LOG, errors="ignore").read()
            m = re.findall(r"tạo bàn id=(\d+)(?: entrance=(\d+))?", txt)
            if m:
                cur = f"id={m[-1][0]} entrance={m[-1][1] or 6000}\n"
                if cur != last:
                    body = json.dumps({"files": {GIST_FILE: {"content": cur}}}).encode()
                    req = urllib.request.Request(
                        f"https://api.github.com/gists/{GIST_ID}",
                        data=body, method="PATCH",
                        headers={"Authorization": f"Bearer {TOKEN}",
                                 "Accept": "application/vnd.github+json",
                                 "User-Agent": "owner-share"})
                    urllib.request.urlopen(req, timeout=15).read()
                    last = cur
                    print(time.strftime("[%H:%M:%S]"), "gist <-", cur.strip(), flush=True)
        except Exception as e:
            print("[share] err:", e, flush=True)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
