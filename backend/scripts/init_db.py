"""
SyncBody 数据库初始化脚本
创建 SQLite 表结构并导入 Apple Health 数据

支持多用户：每个人的数据存放在独立目录 data/raw/<user_id>/
"""
import sqlite3
import csv
import os
import sys
import re
from datetime import datetime, date
from pathlib import Path
from typing import Optional


# 项目根目录
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SQLITE_DIR = DATA_DIR / "sqlite"
DB_PATH = SQLITE_DIR / "syncbody.db"

SQLITE_DIR.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def create_tables():
    """创建所有表结构（含多用户支持）"""
    conn = get_connection()
    cursor = conn.cursor()

    # ============ 用户画像表 ============
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            display_name TEXT,
            date_of_birth DATE,
            biological_sex TEXT,
            blood_type TEXT,
            skin_type TEXT,
            height_cm REAL,
            export_date TEXT,
            export_version TEXT,
            raw_dir TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ============ 健康监测数据（全部含 user_id）============

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            date DATE NOT NULL,
            step_count INTEGER NOT NULL DEFAULT 0,
            distance_km REAL DEFAULT 0,
            flights_climbed INTEGER DEFAULT 0,
            source TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, date),
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS heart_rate (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            timestamp TIMESTAMP NOT NULL,
            date DATE GENERATED ALWAYS AS (date(timestamp)) STORED,
            heart_rate REAL NOT NULL,
            heart_rate_type TEXT DEFAULT 'resting',
            source TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS energy_burned (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            date DATE NOT NULL,
            active_energy_kcal REAL DEFAULT 0,
            basal_energy_kcal REAL DEFAULT 0,
            total_energy_kcal REAL GENERATED ALWAYS AS
                (active_energy_kcal + basal_energy_kcal) STORED,
            source TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, date),
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sleep_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            date DATE NOT NULL,
            start_time TIMESTAMP NOT NULL,
            end_time TIMESTAMP NOT NULL,
            duration_min REAL NOT NULL,
            sleep_quality TEXT DEFAULT 'unknown',
            source TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS oxygen_saturation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            timestamp TIMESTAMP NOT NULL,
            date DATE GENERATED ALWAYS AS (date(timestamp)) STORED,
            spo2_percent REAL NOT NULL,
            source TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS body_weight (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            date DATE NOT NULL,
            weight_kg REAL NOT NULL,
            bmi REAL,
            body_fat_percent REAL,
            source TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, date),
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    # ============ 用户输入数据 ============

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS diet_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL DEFAULT 'default',
            date DATE NOT NULL,
            meal_type TEXT NOT NULL DEFAULT 'snack',
            food_name TEXT NOT NULL,
            portion TEXT,
            calories_kcal REAL NOT NULL DEFAULT 0,
            protein_g REAL DEFAULT 0,
            carbs_g REAL DEFAULT 0,
            fat_g REAL DEFAULT 0,
            notes TEXT,
            recorded_via TEXT DEFAULT 'chat',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    # 视图需要为每个 user_id 独立聚合
    # 注意：SQLite 不支持视图中的变量，改为在查询时加上 WHERE user_id=?
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS daily_diet_summary AS
        SELECT
            user_id,
            date,
            COUNT(*) AS meal_count,
            SUM(calories_kcal) AS total_calories,
            SUM(protein_g) AS total_protein,
            SUM(carbs_g) AS total_carbs,
            SUM(fat_g) AS total_fat
        FROM diet_log
        GROUP BY user_id, date
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL DEFAULT 'default',
            date DATE NOT NULL,
            workout_type TEXT NOT NULL,
            duration_min REAL NOT NULL,
            distance_km REAL DEFAULT 0,
            calories_burned REAL DEFAULT 0,
            avg_heart_rate REAL,
            source TEXT DEFAULT '',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    # ============ AI 辅助数据 ============

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS weight_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL DEFAULT 'default',
            start_date DATE NOT NULL,
            target_date DATE,
            start_weight_kg REAL NOT NULL,
            target_weight_kg REAL NOT NULL,
            daily_calorie_target REAL NOT NULL,
            daily_protein_target REAL,
            weekly_exercise_target_min REAL DEFAULT 150,
            status TEXT DEFAULT 'active',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_health_summary (
            user_id TEXT NOT NULL DEFAULT 'default',
            date DATE NOT NULL,
            step_count INTEGER DEFAULT 0,
            active_energy_kcal REAL DEFAULT 0,
            basal_energy_kcal REAL DEFAULT 0,
            total_energy_burned REAL DEFAULT 0,
            diet_calories REAL DEFAULT 0,
            diet_protein REAL DEFAULT 0,
            net_calories REAL GENERATED ALWAYS AS
                (diet_calories - total_energy_burned) STORED,
            sleep_hours REAL DEFAULT 0,
            resting_heart_rate REAL,
            avg_heart_rate REAL,
            spo2_avg REAL,
            weight_kg REAL,
            workout_minutes REAL DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(user_id, date),
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)

    # 索引
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_steps_user_date ON daily_steps(user_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_hr_user_ts ON heart_rate(user_id, timestamp)",
        "CREATE INDEX IF NOT EXISTS idx_hr_user_date ON heart_rate(user_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_energy_user_date ON energy_burned(user_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_sleep_user_date ON sleep_analysis(user_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_oxygen_user_ts ON oxygen_saturation(user_id, timestamp)",
        "CREATE INDEX IF NOT EXISTS idx_weight_user_date ON body_weight(user_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_diet_user_date ON diet_log(user_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_workouts_user_date ON workouts(user_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_summary_user_date ON daily_health_summary(user_id, date)",
    ]
    for idx_sql in indexes:
        cursor.execute(idx_sql)

    conn.commit()
    conn.close()
    print(f"✅ 数据库表创建完成: {DB_PATH}")


# ========== 用户管理 ==========

def register_user(user_id: str, xml_path: Optional[str] = None) -> dict:
    """
    注册用户：从 export.xml 的 <Me> 元素提取个人信息。
    如果 xml_path 是目录，自动找目录下的 export.xml。
    """
    if xml_path is None:
        xml_path = str(RAW_DIR / user_id / "export.xml")

    xml_path = Path(xml_path)
    if xml_path.is_dir():
        xml_path = xml_path / "export.xml"

    if not xml_path.exists():
        print(f"❌ 找不到 export.xml: {xml_path}")
        print("   请确保文件位于 data/raw/<user_id>/export.xml")
        sys.exit(1)

    # 提取 <Me> 元素信息
    profile = extract_me_from_xml(str(xml_path))

    # 从文件名推断导出日期
    export_date = datetime.fromtimestamp(xml_path.stat().st_mtime).strftime("%Y-%m-%d")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT OR REPLACE INTO users
           (user_id, display_name, date_of_birth, biological_sex, blood_type,
            skin_type, height_cm, export_date, export_version, raw_dir)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            user_id,
            profile.get("display_name", user_id),
            profile.get("date_of_birth"),
            profile.get("biological_sex"),
            profile.get("blood_type"),
            profile.get("skin_type"),
            profile.get("height_cm"),
            export_date,
            profile.get("export_version", ""),
            str(xml_path.parent),
        )
    )
    conn.commit()
    conn.close()

    print(f"✅ 用户已注册: {user_id}")
    for k, v in profile.items():
        print(f"   {k}: {v}")
    return profile


def extract_me_from_xml(xml_path: str) -> dict:
    """
    从 export.xml 中快速提取 <Me> 元素。
    使用流式读取，只解析文件头，不会加载整个文件。
    """
    profile: dict = {}
    sex_map = {
        "HKBiologicalSexMale": "male",
        "HKBiologicalSexFemale": "female",
        "HKBiologicalSexNotSet": "unknown",
    }

    with open(xml_path, "r", encoding="utf-8") as f:
        # 读取前几行找版本号
        head = ""
        for _ in range(10):
            head += f.readline()

    version_match = re.search(r'Export Version:\s*(\d+)', head)
    if version_match:
        profile["export_version"] = version_match.group(1)

    # 使用 iterparse 只获取前两个元素
    import xml.etree.ElementTree as ET
    count = 0
    for event, elem in ET.iterparse(xml_path, events=("end",)):
        if elem.tag == "Me":
            profile["date_of_birth"] = elem.get("HKCharacteristicTypeIdentifierDateOfBirth", "")
            profile["biological_sex"] = sex_map.get(
                elem.get("HKCharacteristicTypeIdentifierBiologicalSex", ""), "unknown"
            )
            profile["blood_type"] = elem.get("HKCharacteristicTypeIdentifierBloodType", "")
            profile["skin_type"] = elem.get("HKCharacteristicTypeIdentifierFitzpatrickSkinType", "")
            elem.clear()
            break

        if elem.tag == "ExportDate":
            profile["export_date_attr"] = elem.get("value", "")
            elem.clear()

        if elem.tag == "HealthData":
            profile["locale"] = elem.get("locale", "")

        count += 1
        if count > 10:
            elem.clear()
            break
        elem.clear()

    # 尝试从目录名或文件名推断 display_name
    raw_dir = Path(xml_path).parent
    profile["display_name"] = raw_dir.name

    return profile


def find_user_dirs() -> list[str]:
    """扫描 data/raw/ 下所有包含 export.xml 的用户目录"""
    users = []
    if not RAW_DIR.exists():
        return users

    for item in RAW_DIR.iterdir():
        if item.is_dir():
            xml_file = item / "export.xml"
            if xml_file.exists():
                users.append(item.name)
        elif item.suffix == ".xml" and item.stem == "export":
            # 直接在 raw/ 下的 export.xml，使用默认用户
            users.append("default")
            break

    return users


# ========== 数据导入 ==========

def import_health_data(csv_path: str, user_id: str = "default"):
    """
    从 applehealthdata.py 解析后的 CSV 导入到 SQLite。
    """
    if not os.path.exists(csv_path):
        print(f"❌ CSV 文件不存在: {csv_path}")
        return

    conn = get_connection()
    cursor = conn.cursor()

    # 确保用户存在
    user_row = cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if not user_row:
        print(f"⚠️  用户 '{user_id}' 未注册，自动注册...")
        conn.close()
        # 尝试从 raw 目录注册
        register_user(user_id)
        conn = get_connection()
        cursor = conn.cursor()

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        records = list(reader)

    print(f"📂 共 {len(records):,} 条记录待导入 (用户: {user_id})")

    step_count = heart_count = energy_count = sleep_count = weight_count = oxygen_count = 0

    daily_steps: dict = {}
    daily_energy: dict = {}
    daily_sleep: dict = {}

    batch_size = 5000
    heart_buffer: list = []
    oxygen_buffer: list = []
    weight_buffer: list = []

    for i, rec in enumerate(records):
        rec_type = rec.get("type", "")
        start_date = rec.get("startDate", "")[:10]
        if not start_date:
            continue

        try:
            val = float(rec.get("value", "0"))
        except (ValueError, TypeError):
            val = 0

        src = rec.get("sourceName", "")

        # 步数
        if rec_type == "HKQuantityTypeIdentifierStepCount":
            key = (user_id, start_date)
            daily_steps[key] = daily_steps.get(key, 0) + int(val)

        # 心率（批量写入）
        elif rec_type in ("HKQuantityTypeIdentifierHeartRate", "HKQuantityTypeIdentifierRestingHeartRate"):
            ts = rec.get("startDate", "")
            hr_type = "resting" if "Resting" in rec_type else "measured"
            heart_buffer.append((user_id, ts, val, hr_type, src))
            heart_count += 1
            if len(heart_buffer) >= batch_size:
                cursor.executemany(
                    "INSERT INTO heart_rate (user_id, timestamp, heart_rate, heart_rate_type, source) VALUES (?,?,?,?,?)",
                    heart_buffer,
                )
                heart_buffer = []

        # 能量
        elif rec_type == "HKQuantityTypeIdentifierActiveEnergyBurned":
            key = (user_id, start_date)
            daily_energy.setdefault(key, {"active": 0, "basal": 0})
            daily_energy[key]["active"] += val

        elif rec_type == "HKQuantityTypeIdentifierBasalEnergyBurned":
            key = (user_id, start_date)
            daily_energy.setdefault(key, {"active": 0, "basal": 0})
            daily_energy[key]["basal"] += val

        # 睡眠 — 从 startDate/endDate 计算时长
        elif rec_type == "HKCategoryTypeIdentifierSleepAnalysis":
            ts_start = rec.get("startDate", "")
            ts_end = rec.get("endDate", "")
            if ts_start and ts_end:
                # 计算时间差（分钟），val可能是0或无效
                try:
                    from datetime import datetime as dt
                    start_dt = dt.strptime(ts_start[:19], "%Y-%m-%d %H:%M:%S")
                    end_dt = dt.strptime(ts_end[:19], "%Y-%m-%d %H:%M:%S")
                    duration = (end_dt - start_dt).total_seconds() / 60.0
                    if duration <= 0:
                        continue
                except (ValueError, TypeError):
                    duration = float(val) if val > 0 else 0
                    if duration <= 0:
                        continue
                daily_sleep.setdefault((user_id, start_date), []).append({
                    "start": ts_start, "end": ts_end, "duration": duration
                })

        # 体重
        elif rec_type == "HKQuantityTypeIdentifierBodyMass":
            weight_buffer.append((user_id, start_date, val, src))
            weight_count += 1

        # 血氧
        elif rec_type == "HKQuantityTypeIdentifierOxygenSaturation":
            ts = rec.get("startDate", "")
            oxygen_buffer.append((user_id, ts, val, src))
            oxygen_count += 1
            if len(oxygen_buffer) >= batch_size:
                cursor.executemany(
                    "INSERT INTO oxygen_saturation (user_id, timestamp, spo2_percent, source) VALUES (?,?,?,?)",
                    oxygen_buffer,
                )
                oxygen_buffer = []

        # 进度
        if i % 200000 == 0 and i > 0:
            print(f"   处理中... {i:,} / {len(records):,} ({i*100//len(records)}%)")

    # 写入剩余的缓冲数据
    if heart_buffer:
        cursor.executemany(
            "INSERT INTO heart_rate (user_id, timestamp, heart_rate, heart_rate_type, source) VALUES (?,?,?,?,?)",
            heart_buffer,
        )
    if oxygen_buffer:
        cursor.executemany(
            "INSERT INTO oxygen_saturation (user_id, timestamp, spo2_percent, source) VALUES (?,?,?,?)",
            oxygen_buffer,
        )
    if weight_buffer:
        for wb in weight_buffer:
            cursor.execute(
                "INSERT OR REPLACE INTO body_weight (user_id, date, weight_kg, source) VALUES (?,?,?,?)",
                wb,
            )

    # 批量写入每日步数
    for (uid, d), steps in daily_steps.items():
        cursor.execute(
            "INSERT OR REPLACE INTO daily_steps (user_id, date, step_count) VALUES (?,?,?)",
            (uid, d, steps),
        )
        step_count += 1

    # 批量写入每日能量
    for (uid, d), e in daily_energy.items():
        cursor.execute(
            "INSERT OR REPLACE INTO energy_burned (user_id, date, active_energy_kcal, basal_energy_kcal) VALUES (?,?,?,?)",
            (uid, d, e["active"], e["basal"]),
        )
        energy_count += 1

    # 写入睡眠数据
    for (uid, d), sessions in daily_sleep.items():
        for s in sessions:
            cursor.execute(
                "INSERT INTO sleep_analysis (user_id, date, start_time, end_time, duration_min, source) VALUES (?,?,?,?,?,?)",
                (uid, d, s["start"], s["end"], s["duration"], ""),
            )
            sleep_count += 1

    conn.commit()
    conn.close()

    print(f"""
✅ 数据导入完成 (用户: {user_id}):
   📊 步数记录: {step_count} 天
   ❤️  心率记录: {heart_count:,} 条
   🫁 血氧记录: {oxygen_count:,} 条
   🔥 能量记录: {energy_count} 天
   😴 睡眠记录: {sleep_count:,} 条
   ⚖️  体重记录: {weight_count} 条
   数据库位置: {DB_PATH}
""")


def refresh_daily_summary(user_id: Optional[str] = None):
    """刷新每日健康汇总表"""
    conn = get_connection()
    cursor = conn.cursor()

    if user_id:
        user_filter = "WHERE u.user_id = ?"
        params = (user_id,)
    else:
        # 刷新所有用户
        user_ids = [r["user_id"] for r in cursor.execute("SELECT user_id FROM users").fetchall()]
        for uid in user_ids:
            conn.close()
            refresh_daily_summary(uid)
            conn = get_connection()
            cursor = conn.cursor()
        return

    # 先删除旧数据
    cursor.execute("DELETE FROM daily_health_summary WHERE user_id = ?", params)

    cursor.execute(f"""
        INSERT OR REPLACE INTO daily_health_summary
            (user_id, date, step_count, active_energy_kcal, basal_energy_kcal,
             total_energy_burned, diet_calories, diet_protein,
             sleep_hours, resting_heart_rate, weight_kg, workout_minutes, updated_at)
        SELECT
            u.user_id,
            COALESCE(s.date, e.date, d.date, w.date, hr.date, bw.date, sl.date) AS date,
            COALESCE(s.step_count, 0),
            COALESCE(e.active_energy_kcal, 0),
            COALESCE(e.basal_energy_kcal, 0),
            COALESCE(e.active_energy_kcal, 0) + COALESCE(e.basal_energy_kcal, 0),
            COALESCE(d.total_calories, 0),
            COALESCE(d.total_protein, 0),
            COALESCE(sl.sleep_hours, 0),
            hr.heart_rate,
            bw.weight_kg,
            COALESCE(w.workout_min, 0),
            CURRENT_TIMESTAMP
        FROM (SELECT ? AS user_id) u
        LEFT JOIN daily_steps s ON s.user_id = u.user_id
        LEFT JOIN energy_burned e ON e.user_id = u.user_id AND e.date = s.date
        LEFT JOIN daily_diet_summary d ON d.user_id = u.user_id AND d.date = COALESCE(s.date, e.date)
        LEFT JOIN (
            SELECT user_id, date, SUM(duration_min) AS workout_min
            FROM workouts WHERE user_id = ?
            GROUP BY user_id, date
        ) w ON w.user_id = u.user_id AND w.date = COALESCE(s.date, e.date, d.date)
        LEFT JOIN (
            SELECT user_id, DATE(timestamp) as date, AVG(heart_rate) AS heart_rate
            FROM heart_rate
            WHERE heart_rate_type = 'resting' AND user_id = ?
            GROUP BY user_id, DATE(timestamp)
        ) hr ON hr.user_id = u.user_id AND hr.date = COALESCE(s.date, e.date, d.date, w.date)
        LEFT JOIN body_weight bw ON bw.user_id = u.user_id
            AND bw.date = COALESCE(s.date, e.date, d.date, w.date, hr.date)
        LEFT JOIN (
            SELECT user_id, date, ROUND(SUM(duration_min)/60.0, 1) AS sleep_hours
            FROM sleep_analysis WHERE user_id = ?
            GROUP BY user_id, date
        ) sl ON sl.user_id = u.user_id AND sl.date = COALESCE(s.date, e.date, d.date, w.date, hr.date, bw.date)
        WHERE COALESCE(s.date, e.date, d.date, w.date, hr.date, bw.date, sl.date) IS NOT NULL
    """, (user_id, user_id, user_id, user_id))

    conn.commit()
    row_count = cursor.execute(
        "SELECT COUNT(*) as cnt FROM daily_health_summary WHERE user_id = ?", params
    ).fetchone()["cnt"]

    conn.close()
    print(f"✅ 每日健康汇总已刷新 (用户: {user_id}, {row_count} 天)")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="SyncBody 数据库初始化（多用户支持）")
    ap.add_argument("--init", action="store_true", help="创建表结构")
    ap.add_argument("--register", type=str, help="注册新用户（自动从 XML 提取信息）")
    ap.add_argument("--xml-path", type=str, help="用户 XML/目录路径（配合 --register）")
    ap.add_argument("--import-csv", type=str, help="导入 CSV 数据")
    ap.add_argument("--user", type=str, default="default", help="目标用户ID（配合 --import-csv / --refresh）")
    ap.add_argument("--refresh", action="store_true", help="刷新每日汇总")
    ap.add_argument("--list-users", action="store_true", help="列出已注册用户")
    ap.add_argument("--all", action="store_true", help="执行全部操作（需要先 --register）")

    args = ap.parse_args()
    do_all = args.all

    if args.list_users:
        conn = get_connection()
        users = conn.execute("SELECT * FROM users").fetchall()
        conn.close()
        if users:
            print(f"\n📋 已注册用户 ({len(users)}):")
            for u in users:
                print(f"   🧑 {u['user_id']}: {u['display_name']} | "
                      f"生日 {u['date_of_birth']} | "
                      f"性别 {u['biological_sex']} | "
                      f"身高 {u['height_cm']}cm")
        else:
            print("暂无注册用户。使用 --register <user_id> 注册新用户")
        sys.exit(0)

    if args.register:
        register_user(args.register, args.xml_path)

    if args.init or do_all:
        create_tables()

    if args.import_csv or do_all:
        target_user = args.user
        csv_file = args.import_csv
        if csv_file is None:
            # 自动查找 processed 目录
            csv_files = sorted(PROCESSED_DIR.glob(f"*{target_user}*.csv"))
            if not csv_files:
                csv_files = sorted(PROCESSED_DIR.glob("*.csv"))
            if csv_files:
                csv_file = str(csv_files[-1])
                print(f"📂 自动选择: {csv_file}")
            else:
                print("❌ 未找到 CSV 文件，请先运行 applehealthdata.py")
                sys.exit(1)
        import_health_data(csv_file, target_user)

    if args.refresh or do_all:
        refresh_daily_summary(args.user if args.user != "default" else None)

    if not any([args.init, args.register, args.import_csv, args.refresh, args.list_users]):
        ap.print_help()
