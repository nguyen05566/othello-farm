# othello-farm

Bot farm Othello (gamevh.net) qua bridge game8:
- **Bot chủ** chạy trên 1 máy (VM/Cloud Shell): tạo bàn cược 6.000 xu, `--recreate` sau mỗi ván.
- **Bot con** chạy trên GitHub Actions (workflow `guest-farm`): farm 300 xu -> 6.000 xu ->
  vào bàn chủ -> gửi `SURRENDER` ngay khi ván bắt đầu -> chủ +5.760 xu/lượt.

> Không có credential nào trong repo. Mật khẩu chủ lấy từ env `GAMEVH_USER/GAMEVH_PASS`;
> trạng thái đăng nhập game8 lấy từ GitHub secret `GAME8_STATE_JSON`.

## Cách hoạt động

1. Bot chủ tạo bàn mới sau mỗi ván và ghi log `tạo bàn id=... entrance=6000`.
2. `bot/owner_share.py` (chạy cạnh bot chủ) đẩy id bàn mới nhất lên **GitHub Gist công khai**.
3. `bot/gh_guest.py` (trên runner) theo dõi gist, ghi `/tmp/othello.log`, chạy `guest_fleet.py`:
   - slot farm 300 xu tới 6.000 xu (edax),
   - transfer: vào bàn chủ qua gist, `SURRENDER` (lệnh 534) -> thua 6.000 ngay lập tức,
   - hết xu / bàn trắng -> bridge game8 tạo nick mới (2.000 xu) và lặp lại.

## Setup

### 1. Secret cho GitHub Actions
- `GAME8_STATE_JSON`: nội dung `game8_state.json` — xuất từ profile Chromium đã đăng nhập game8:
  ```bash
  python3 setup/dump_state.py /tmp/game8_state.json
  ```
- `GIST_RAW_URL`: URL raw của gist bảng (xem mục 2).

### 2. Gist bảng chủ
Tạo 1 gist công khai có file `table.txt` (nội dung bất kỳ), lấy raw URL dạng:
`https://gist.githubusercontent.com/<user>/<gist_id>/raw/table.txt`

Chạy cạnh bot chủ (cùng máy, cần token GitHub có scope `gist`):
```bash
OWNER_LOG=/tmp/othello.log GIST_ID=<gist_id> GITHUB_TOKEN=<token> \
  python3 bot/owner_share.py
```

### 3. Bot chủ (máy thường)
```bash
sudo apt install -y build-essential python3-pip
pip3 install --break-system-packages -r requirements.txt
python3 -m playwright install --with-deps chromium
ARCH=armv8-a bash setup/build_edax.sh     # hoặc ARCH=x86-64
GAMEVH_USER=<user> GAMEVH_PASS=<pass> \
  python3 bot/othello_bot.py --bet 7 --recreate > /tmp/othello.log 2>&1
```

### 4. Bot con trên GitHub
Actions -> `guest-farm` -> Run workflow (chọn số shard/slot/phút).
Mỗi shard là 1 job 4 vCPU/16GB; 5 shard x 4 slot = 20 bot con/lần chạy.

## Lưu ý
- GitHub Actions chỉ dành cho CI/CD; chạy farm 24/7 có thể vi phạm TOS và bị khóa account.
- `bot/edax/data/eval.dat` là dữ liệu Edax (GPL) lấy từ release v4.6.
- `setup/build_edax.sh` clone Edax v4.6 và patch thêm lệnh GTP `setboard`.
