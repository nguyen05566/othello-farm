#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guest_fleet.py — 15 bot guest con:
  farm 300 xu -> 15.000 xu -> xa het xu vao ban 15k cua chu (idle)
  het xu / cho doi thu >120s -> xoa profile, bridge nick moi, lap lai.
Transfer duoc serialize bang flock /tmp/transfer.lock (ban chu chi 1 cho).
"""
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = Path(os.environ.get("FLEET_BASE", os.path.expanduser("~/fleet")))
OWNER_LOG = os.environ.get("OWNER_LOG", "/tmp/othello.log")
SLOTS = int(os.environ.get("SLOTS", "15"))
PY = sys.executable
FARM_TARGET = int(os.environ.get("FARM_TARGET", "16000"))
STOP_BELOW = int(os.environ.get("STOP_BELOW", "5000"))


def log(i, msg):
    print(time.strftime("[%H:%M:%S]"), f"[g{i}]", msg, flush=True)


def run(cmd):
    return subprocess.run(cmd, cwd=str(ROOT)).returncode


def try_caro_transfer(i, profile, session):
    """Cuu slot het bot: caro 400 -> 6000 roi transfer vao ban chu.
    0 = transfer xong (doi nick), 1 = loi/het xu (doi nick),
    2 = transfer loi (farm tiep), 3 = ket, con xu (farm tiep giu nick)."""
    if not session.exists():
        return 1
    log(i, "thu caro 400 cuu slot ...")
    rc = run([PY, "-u", "caro_farm.py", "--session", str(session),
              "--bet-id", "4", "--target", "6000",
              "--no-opp", "180", "--runtime", "1500",
              "--stop-below", "400"])
    log(i, f"caro exit={rc}")
    if rc != 0:
        return 1
    log(i, "transfer (sau caro, cho lock) ...")
    rc2 = run(["flock", "-w", "7200", "/tmp/transfer.lock",
               PY, "run_othello_game8.py",
               "--profile", str(profile), "--session", str(session),
               "--join-log", OWNER_LOG, "--idle",
               "--owner-name", os.environ.get("OWNER_NAME", "Mai Đình Huy"),
               "--transfer-min", "6000",
               "--stop-below", str(STOP_BELOW),
               "--time", "300", "--ethreads", "1"])
    log(i, f"transfer exit={rc2}")
    return 0 if rc2 == 0 else 2


def worker(i):
    slot = BASE / f"g{i}"
    slot.mkdir(parents=True, exist_ok=True)
    profile = slot / "profile"
    login_prof = Path(str(profile) + "_login")
    session = slot / "session.json"
    caro_on = os.environ.get("CARO", "0") == "1"
    refresh_fail = 0
    while True:
        if not session.exists():
            shutil.rmtree(profile, ignore_errors=True)
            shutil.rmtree(login_prof, ignore_errors=True)
        log(i, "farm ...")
        rc = run([PY, "-u", "run_othello_game8.py",
                  "--profile", str(profile), "--session", str(session),
                  "--bet", "3", "--time", "300", "--ethreads", "1",
                  "--target", str(FARM_TARGET), "--no-opp", "120",
                  "--transfer-min", "6000"])
        log(i, f"farm exit={rc}")
        if rc == 0:
            log(i, "transfer (cho lock) ...")
            rc2 = run(["flock", "-w", "7200", "/tmp/transfer.lock",
                       PY, "run_othello_game8.py",
                       "--profile", str(profile), "--session", str(session),
                       "--join-log", OWNER_LOG, "--idle",
                       "--owner-name", os.environ.get("OWNER_NAME", "Mai Đình Huy"),
                       "--transfer-min", "6000",
                       "--stop-below", str(STOP_BELOW),
                       "--time", "300", "--ethreads", "1"])
            log(i, f"transfer exit={rc2}")
            if rc2 != 0:
                if caro_on:
                    log(i, "transfer loi — thu caro/transfer lai")
                else:
                    log(i, "transfer loi — farm tiep (giu nick)")
                    time.sleep(30)
                    continue
        elif rc == 5:
            log(i, "het bot o ban nay — lam moi ban (giu nick)")
            refresh_fail = 0
            time.sleep(2)
            continue
        elif rc == 3:
            refresh_fail += 1
            if refresh_fail <= 2:
                log(i, f"ban moi khong co bot — lam moi lan {refresh_fail} (giu nick)")
                time.sleep(2)
                continue
            log(i, "lam moi 2 lan van khong co bot — doi nick")
        if caro_on:
            res = try_caro_transfer(i, profile, session)
            if res in (2, 3):
                log(i, "transfer/caro khong xong — farm tiep (giu nick)")
                time.sleep(10)
                continue
        log(i, "doi nick moi")
        refresh_fail = 0
        shutil.rmtree(profile, ignore_errors=True)
        shutil.rmtree(login_prof, ignore_errors=True)
        try:
            session.unlink()
        except FileNotFoundError:
            pass
        time.sleep(3)


def main():
    BASE.mkdir(exist_ok=True)
    g1 = BASE / "g1"
    g1.mkdir(exist_ok=True)
    src_sess = ROOT / "gamevh_session_g8.json"
    src_prof = Path(os.path.expanduser("~/.cache/gvh_profile_game8"))
    if src_sess.exists() and not (g1 / "session.json").exists():
        try:
            shutil.copytree(src_prof, g1 / "profile", dirs_exist_ok=True)
            shutil.copy(src_sess, g1 / "session.json")
            log(1, "seed tu nick dang farm (hester_king)")
        except Exception as e:
            log(1, f"seed loi: {e}")
    for i in range(1, SLOTS + 1):
        threading.Thread(target=worker, args=(i,), daemon=True).start()
        time.sleep(3)
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
