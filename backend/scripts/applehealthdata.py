#!/usr/bin/env python3
"""
Apple Health Export XML Parser
================================
解析 iPhone "健康" App 导出的 export.xml 文件，输出结构化 CSV/JSON。

原始出处: https://github.com/markwk/qs_ledger
优化版本: 使用 iterparse 流式解析，支持 GB 级别大文件。

用法:
    python applehealthdata.py export.xml -o health_data.csv
    python applehealthdata.py export.xml -o health_data.json -f json
"""

import xml.etree.ElementTree as ET
import csv
import json
import argparse
import sys
import os
from datetime import datetime
from collections import defaultdict
from typing import Dict, List, Optional, Iterator, Any


# Apple Health 数据类型映射
RECORD_TYPE_MAP: Dict[str, str] = {
    # 身体指标
    "HKQuantityTypeIdentifierBodyMass": "体重",
    "HKQuantityTypeIdentifierBodyMassIndex": "BMI",
    "HKQuantityTypeIdentifierBodyFatPercentage": "体脂率",
    "HKQuantityTypeIdentifierHeight": "身高",
    "HKQuantityTypeIdentifierLeanBodyMass": "瘦体重",
    "HKQuantityTypeIdentifierWaistCircumference": "腰围",

    # 心率相关
    "HKQuantityTypeIdentifierHeartRate": "心率",
    "HKQuantityTypeIdentifierRestingHeartRate": "静息心率",
    "HKQuantityTypeIdentifierWalkingHeartRateAverage": "步行平均心率",
    "HKQuantityTypeIdentifierHeartRateVariabilitySDNN": "心率变异性",
    "HKQuantityTypeIdentifierVO2Max": "最大摄氧量",

    # 能量消耗
    "HKQuantityTypeIdentifierActiveEnergyBurned": "活动能量",
    "HKQuantityTypeIdentifierBasalEnergyBurned": "基础能量消耗",
    "HKQuantityTypeIdentifierDietaryEnergyConsumed": "膳食能量摄入",

    # 运动相关
    "HKQuantityTypeIdentifierStepCount": "步数",
    "HKQuantityTypeIdentifierDistanceWalkingRunning": "步行跑步距离",
    "HKQuantityTypeIdentifierDistanceCycling": "骑行距离",
    "HKQuantityTypeIdentifierDistanceSwimming": "游泳距离",
    "HKQuantityTypeIdentifierFlightsClimbed": "爬楼层数",
    "HKQuantityTypeIdentifierExerciseTime": "锻炼时长",
    "HKQuantityTypeIdentifierAppleExerciseTime": "Apple运动时长",
    "HKQuantityTypeIdentifierAppleMoveTime": "Apple Move 时长",
    "HKQuantityTypeIdentifierAppleStandTime": "站立时长",

    # 睡眠
    "HKCategoryTypeIdentifierSleepAnalysis": "睡眠分析",

    # 营养
    "HKQuantityTypeIdentifierDietaryCarbohydrates": "碳水化合物",
    "HKQuantityTypeIdentifierDietaryProtein": "蛋白质",
    "HKQuantityTypeIdentifierDietaryFatTotal": "脂肪总量",
    "HKQuantityTypeIdentifierDietaryFiber": "膳食纤维",
    "HKQuantityTypeIdentifierDietarySugar": "糖分",
    "HKQuantityTypeIdentifierDietarySodium": "钠",
    "HKQuantityTypeIdentifierDietaryWater": "饮水",

    # 生命体征
    "HKQuantityTypeIdentifierBloodPressureSystolic": "收缩压",
    "HKQuantityTypeIdentifierBloodPressureDiastolic": "舒张压",
    "HKQuantityTypeIdentifierBloodGlucose": "血糖",
    "HKQuantityTypeIdentifierOxygenSaturation": "血氧饱和度",
    "HKQuantityTypeIdentifierRespiratoryRate": "呼吸频率",
    "HKQuantityTypeIdentifierBodyTemperature": "体温",

    # 环境
    "HKQuantityTypeIdentifierEnvironmentalAudioExposure": "环境噪音暴露",
    "HKQuantityTypeIdentifierHeadphoneAudioExposure": "耳机音量暴露",
}

UNIT_MAP: Dict[str, str] = {
    "kg": "千克", "lb": "磅", "g": "克",
    "cm": "厘米", "m": "米", "km": "公里", "mi": "英里",
    "kcal": "千卡", "cal": "卡", "kJ": "千焦",
    "count": "次", "count/min": "次/分",
    "bpm": "次/分", "ms": "毫秒",
    "mmHg": "毫米汞柱", "mg/dL": "毫克/分升",
    "%": "百分比", "mL/kg·min": "毫升/千克·分钟",
    "min": "分钟", "hr": "小时",
    "dBASPL": "分贝", "dBA": "分贝",
}


def safe_str(value: Any) -> str:
    """安全转换为字符串"""
    if value is None:
        return ""
    return str(value)


def format_datetime(dt_str: str) -> str:
    """格式化 ISO 日期时间为可读格式"""
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, AttributeError):
        return dt_str[:19] if len(dt_str) >= 19 else dt_str


def parse_export_xml_iterparse(
    filepath: str,
    progress_callback=None,
) -> Iterator[Dict[str, Any]]:
    """
    使用 iterparse 流式解析 export.xml，适用于大文件。

    Yields:
        dict: 包含 type, value, unit, startDate, endDate, sourceName 等字段
    """
    file_size = os.path.getsize(filepath)
    parsed_bytes = 0

    known_tags = {"Record", "Workout", "Correlation", "ActivitySummary"}

    for event, elem in ET.iterparse(filepath, events=("end",)):
        if elem.tag not in known_tags:
            if elem.tag not in known_tags:
                elem.clear()
                continue

        parsed_bytes += len(ET.tostring(elem, encoding="unicode"))

        if progress_callback and parsed_bytes % (1024 * 1024 * 10) == 0:
            progress_callback(parsed_bytes, file_size)

        record: Dict[str, Any] = {
            "type": elem.get("type", elem.get("workoutActivityType", "")),
            "value": "",
            "unit": "",
            "startDate": format_datetime(elem.get("startDate", "")),
            "endDate": format_datetime(elem.get("endDate", "")),
            "sourceName": elem.get("sourceName", ""),
            "sourceVersion": elem.get("sourceVersion", ""),
            "device": elem.get("device", ""),
            "creationDate": format_datetime(elem.get("creationDate", "")),
        }

        # 处理 Record 类型
        if elem.tag == "Record":
            record["value"] = elem.get("value", "")
            record["unit"] = elem.get("unit", "")
            # 翻译类型名称
            record["type_cn"] = RECORD_TYPE_MAP.get(record["type"], record["type"])

        # 处理 Workout 类型
        elif elem.tag == "Workout":
            record["duration"] = elem.get("duration", "")
            record["durationUnit"] = elem.get("durationUnit", "min")
            record["totalDistance"] = elem.get("totalDistance", "")
            record["totalDistanceUnit"] = elem.get("totalDistanceUnit", "km")
            record["totalEnergyBurned"] = elem.get("totalEnergyBurned", "")
            record["totalEnergyBurnedUnit"] = elem.get("totalEnergyBurnedUnit", "kcal")
            record["workoutActivityType"] = elem.get("workoutActivityType", "")

        # 处理 ActivitySummary
        elif elem.tag == "ActivitySummary":
            record["activeEnergyBurned"] = elem.get("activeEnergyBurned", "")
            record["activeEnergyBurnedGoal"] = elem.get("activeEnergyBurnedGoal", "")
            record["appleExerciseTime"] = elem.get("appleExerciseTime", "")
            record["appleExerciseTimeGoal"] = elem.get("appleExerciseTimeGoal", "")
            record["appleStandHours"] = elem.get("appleStandHours", "")
            record["appleStandHoursGoal"] = elem.get("appleStandHoursGoal", "")

        yield record
        elem.clear()

    if progress_callback:
        progress_callback(file_size, file_size)


def parse_export_xml(filepath: str) -> List[Dict[str, Any]]:
    """一次性解析（适用于较小文件），返回全部记录列表"""
    return list(parse_export_xml_iterparse(filepath))


def aggregate_by_date(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    """按日期聚合数据，方便后续分析"""
    daily: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))

    for rec in records:
        if rec["type"] in ("Record",) and rec["value"]:
            date_key = rec["startDate"][:10]
            try:
                val = float(rec["value"])
                daily[date_key][rec["type_cn"]].append(val)
            except (ValueError, TypeError):
                continue

    # 对每个日期的每种指标求和
    result: Dict[str, Dict[str, float]] = {}
    for date_key, metrics in daily.items():
        result[date_key] = {
            metric: sum(values) for metric, values in metrics.items()
        }

    return result


def save_to_csv(records: List[Dict[str, Any]], output_path: str):
    """保存为 CSV 文件（自动合并所有记录的字段名）"""
    if not records:
        print("⚠️ 没有记录可保存")
        return

    # 收集所有可能的字段名（因为 Record 和 Workout 字段不同）
    all_fieldnames: list[str] = []
    seen: set[str] = set()
    for rec in records:
        for key in rec:
            if key not in seen:
                all_fieldnames.append(key)
                seen.add(key)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=all_fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(records)

    print(f"✅ 已导出 {len(records)} 条记录到 {output_path}")


def save_to_json(records: List[Dict[str, Any]], output_path: str):
    """保存为 JSON 文件"""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"✅ 已导出 {len(records)} 条记录到 {output_path}")


def show_summary(records: List[Dict[str, Any]]):
    """打印数据摘要"""
    type_counts: Dict[str, int] = defaultdict(int)
    date_range = [None, None]

    for rec in records:
        rt = rec.get("type_cn", rec.get("type", "Unknown"))
        type_counts[rt] += 1
        sd = rec.get("startDate", "")
        if sd:
            if date_range[0] is None or sd < date_range[0]:
                date_range[0] = sd
            if date_range[1] is None or sd > date_range[1]:
                date_range[1] = sd

    print("\n" + "=" * 60)
    print("📊 Apple Health 数据摘要")
    print("=" * 60)
    print(f"总记录数: {len(records):,}")
    print(f"日期范围: {date_range[0]} ~ {date_range[1]}")
    print(f"数据类型: {len(type_counts)} 种")
    print("-" * 40)
    for rt, count in sorted(type_counts.items(), key=lambda x: -x[1]):
        bar = "█" * min(int(count / max(type_counts.values()) * 20), 20)
        print(f"  {rt:20s} {bar} {count:>8,}")
    print("=" * 60)


def extract_user_info(filepath: str) -> dict:
    """
    从 export.xml 中提取 <Me> 用户信息和导出元数据。
    流式解析，只读文件头部，速度快。
    """
    info: dict = {
        "date_of_birth": "",
        "biological_sex": "",
        "blood_type": "",
        "skin_type": "",
        "locale": "",
        "export_date": "",
        "export_version": "",
    }
    sex_map = {
        "HKBiologicalSexMale": "male",
        "HKBiologicalSexFemale": "female",
        "HKBiologicalSexNotSet": "unknown",
    }

    # 先读文件头获取版本号
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            head = "".join(f.readline() for _ in range(10))
    except UnicodeDecodeError:
        # 有些文件可能是 UTF-16 编码
        with open(filepath, "r", encoding="utf-16") as f:
            head = "".join(f.readline() for _ in range(10))

    import re
    ver_match = re.search(r'Export Version:\s*(\d+)', head)
    if ver_match:
        info["export_version"] = ver_match.group(1)

    # 用 iterparse 提取 Me 和 ExportDate 元素
    for event, elem in ET.iterparse(filepath, events=("end",)):
        if elem.tag == "Me":
            info["date_of_birth"] = elem.get("HKCharacteristicTypeIdentifierDateOfBirth", "")
            info["biological_sex"] = sex_map.get(
                elem.get("HKCharacteristicTypeIdentifierBiologicalSex", ""), "unknown"
            )
            info["blood_type"] = elem.get("HKCharacteristicTypeIdentifierBloodType", "")
            info["skin_type"] = elem.get("HKCharacteristicTypeIdentifierFitzpatrickSkinType", "")
            elem.clear()
            break
        elif elem.tag == "ExportDate":
            info["export_date"] = elem.get("value", "")
        elif elem.tag == "HealthData":
            info["locale"] = elem.get("locale", "")

        elem.clear()
        # 限制查找范围：只在前100个元素中查找
        if event == "end" and elem.tag not in ("Me", "ExportDate", "HealthData"):
            pass  # 继续，但只找前几个顶级元素

    return info


def main():
    parser = argparse.ArgumentParser(
        description="Apple Health export.xml 解析工具 — 支持目录输入和多用户",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python applehealthdata.py export.xml -o health.csv
  python applehealthdata.py apple_health_export/ -o flt_health.csv   # 目录输入
  python applehealthdata.py export.xml --profile-only                 # 只看用户信息
  python applehealthdata.py export.xml --summary-only                 # 只看摘要
  python applehealthdata.py export.xml -o daily.csv --aggregate       # 按日聚合
        """,
    )
    parser.add_argument("input", help="export.xml 文件路径，或其所在目录")
    parser.add_argument("-o", "--output", help="输出文件路径（默认自动生成）")
    parser.add_argument("-f", "--format", choices=["csv", "json"], default="csv", help="输出格式")
    parser.add_argument("--summary-only", action="store_true", help="仅显示摘要，不输出文件")
    parser.add_argument("--profile-only", action="store_true", help="仅显示用户画像信息")
    parser.add_argument("--aggregate", action="store_true", help="按日聚合数据")
    parser.add_argument("--limit", type=int, default=0, help="限制解析记录数（0=全部）")

    args = parser.parse_args()

    # 处理目录输入：自动找到 export.xml
    input_path = args.input
    if os.path.isdir(input_path):
        xml_path = os.path.join(input_path, "export.xml")
        if not os.path.exists(xml_path):
            print(f"❌ 目录中未找到 export.xml: {input_path}")
            sys.exit(1)
        input_path = xml_path
        print(f"📁 从目录自动定位: {input_path}")

    if not os.path.exists(input_path):
        print(f"❌ 文件不存在: {input_path}")
        sys.exit(1)

    file_size_mb = os.path.getsize(input_path) / 1024 / 1024
    print(f"📂 正在解析: {input_path}")
    print(f"   文件大小: {file_size_mb:.1f} MB")

    # 提取用户画像
    print(f"🧑 提取用户信息...")
    profile = extract_user_info(input_path)
    print(f"   生日: {profile['date_of_birth']}")
    print(f"   性别: {profile['biological_sex']}")
    print(f"   导出日期: {profile['export_date']}")
    print(f"   版本: {profile['export_version']}")

    if args.profile_only:
        print("\n" + json.dumps(profile, ensure_ascii=False, indent=2))
        return

    records = []
    for i, rec in enumerate(parse_export_xml_iterparse(input_path)):
        records.append(rec)
        if i % 50000 == 0 and i > 0:
            print(f"   已解析 {i:,} 条记录...", end="\r")
        if args.limit and i >= args.limit:
            break

    print(f"\n   解析完成: {len(records):,} 条记录")

    show_summary(records)

    if args.summary_only:
        return

    if args.aggregate:
        daily = aggregate_by_date(records)
        if args.output:
            if args.format == "csv":
                with open(args.output, "w", newline="", encoding="utf-8") as f:
                    if daily:
                        all_metrics = sorted(set().union(*(
                            d.keys() for d in daily.values()
                        )))
                        writer = csv.writer(f)
                        writer.writerow(["日期"] + all_metrics)
                        for date_key in sorted(daily):
                            writer.writerow(
                                [date_key] + [daily[date_key].get(m, 0) for m in all_metrics]
                            )
                    print(f"✅ 日聚合数据已导出到 {args.output}")
            else:
                save_to_json(
                    [{"date": k, **v} for k, v in sorted(daily.items())],
                    args.output,
                )
    elif args.output:
        if args.format == "csv":
            save_to_csv(records, args.output)
        else:
            save_to_json(records, args.output)


if __name__ == "__main__":
    main()
