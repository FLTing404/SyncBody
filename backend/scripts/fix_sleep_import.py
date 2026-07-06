#!/usr/bin/env python3
"""修复睡眠数据导入 — 只处理 HKCategoryTypeIdentifierSleepAnalysis 记录"""
import csv, sqlite3, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = str(ROOT / "data" / "sqlite" / "syncbody.db")
CSV = str(ROOT / "data" / "processed" / "flt_health.csv")
UID = "flt"

print(f"📂 CSV: {CSV}")
print(f"🗄️  DB: {DB}")

conn = sqlite3.connect(DB)
conn.execute("DELETE FROM sleep_analysis WHERE user_id = ?", (UID,))
conn.commit()
print("🗑️  已清空旧睡眠数据")

count = 0
buffer = []
with open(CSV, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for rec in reader:
        if rec.get("type") != "HKCategoryTypeIdentifierSleepAnalysis":
            continue
        ts_start = rec.get("startDate", "")
        ts_end = rec.get("endDate", "")
        if not ts_start or not ts_end:
            continue
        try:
            sd = datetime.strptime(ts_start[:19], "%Y-%m-%d %H:%M:%S")
            ed = datetime.strptime(ts_end[:19], "%Y-%m-%d %H:%M:%S")
            dur = (ed - sd).total_seconds() / 60.0
            if dur <= 0 or dur > 1440:  # 跳过异常值
                continue
        except (ValueError, TypeError):
            continue
        date_str = ts_start[:10]
        src = rec.get("sourceName", "")
        buffer.append((UID, date_str, ts_start, ts_end, dur, src))
        count += 1
        if len(buffer) >= 5000:
            conn.executemany(
                "INSERT INTO sleep_analysis (user_id, date, start_time, end_time, duration_min, source) VALUES (?,?,?,?,?,?)",
                buffer,
            )
            buffer = []
            print(f"   已写入 {count} 条...", end="\r")
    if buffer:
        conn.executemany(
            "INSERT INTO sleep_analysis (user_id, date, start_time, end_time, duration_min, source) VALUES (?,?,?,?,?,?)",
            buffer,
        )

conn.commit()
days = conn.execute(
    "SELECT COUNT(DISTINCT date) FROM sleep_analysis WHERE user_id=?", (UID,)
).fetchone()[0]
conn.close()

print(f"\n✅ 睡眠数据修复完成: {count} 条记录, {days} 天")
