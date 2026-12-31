"""檢查 data/latest.json 能不能上線，供 update.yml 使用。

gate：ISM 以外的拆項綠燈太少（例如金鑰過期）就擋下，保留上一版。
ism ：ISM 連續抓不到達 ISM_MAX_DAYS 天才回報失敗（資料已照常上線）。

PR Newswire 會不定期用 403 擋 GitHub 的 IP，ISM 22 項整批沿用前值。
單一來源被擋不該讓其他指標一起停更，所以 ISM 分開判斷。
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
MIN_GREEN = 28      # 原門檻「全部 50 項」扣掉 ISM 22 項，敏感度不變
ISM_MAX_DAYS = 3
ISM_GROUPS = ("ism_mfg", "ism_svc")


def other_green(d: dict) -> int:
    return sum(i["status"] == "green" for gid, g in d["indicators"].items()
               if gid not in ISM_GROUPS for i in g["items"].values())


def ism_blocked_days(d: dict) -> int:
    since = d.get("ism_blocked_since")
    if not since:
        return 0
    return (date.fromisoformat(d["build_time"][:10]) - date.fromisoformat(since)).days


def main(mode: str) -> int:
    d = json.loads((DATA / "latest.json").read_text(encoding="utf-8"))
    if mode == "gate":
        n = other_green(d)
        print(f"{d['summary']}；ISM 以外綠燈 {n} 項")
        if n < MIN_GREEN:
            print(f"::error::ISM 以外綠燈少於 {MIN_GREEN} 項，判定抓取異常，保留上一版資料")
            return 1
        if d.get("ism_blocked_since"):
            print(f"::warning::ISM 自 {d['ism_blocked_since']} 起未取得，沿用前值，其他指標照常更新")
        return 0
    days = ism_blocked_days(d)
    if days >= ISM_MAX_DAYS:
        print(f"::error::ISM 已連續 {days} 天抓不到（自 {d['ism_blocked_since']}），不像暫時被擋，請檢查")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
