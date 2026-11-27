"""
LangChain Agent 工具集（多用户支持）
定义了 AI 助手可调用的所有工具函数
"""
from datetime import date, timedelta
from typing import Optional
from langchain_core.tools import tool
from app.services.health_service import HealthService
from app.db import fetch_all, fetch_one

# 当前会话的 user_id 和城市设置
_current_user_id: str = "default"
_current_city: str = ""


def set_current_city(city: str):
    global _current_city
    _current_city = city


def set_current_user(user_id: str):
    """设置当前会话的用户ID"""
    global _current_user_id
    _current_user_id = user_id


def get_current_user() -> str:
    return _current_user_id


svc = HealthService()


# ========== 数据查询工具 ==========

@tool
def get_today_stats() -> str:
    """
    获取今天的健康统计摘要，包括步数、消耗热量、摄入热量、净热量、睡眠时长、体重等。
    当用户问"我今天怎么样了"、"今天的数据"时调用。
    """
    uid = get_current_user()
    stats = svc.get_daily_stats(uid)
    plan = svc.get_active_plan(uid)

    lines = [
        f"📅 {stats.date} 健康日报",
        f"━━━━━━━━━━━━━━━━",
        f"🚶 步数: {stats.steps:,} 步",
        f"🔥 活动消耗: {stats.active_calories:.0f} kcal",
        f"🔥 总消耗: {stats.total_calories_burned:.0f} kcal",
        f"🍽️  摄入: {stats.diet_calories:.0f} kcal",
        f"⚖️  净热量: {stats.net_calories:+.0f} kcal",
        f"😴 睡眠: {stats.sleep_hours:.1f} 小时",
    ]
    if stats.weight_kg:
        lines.append(f"⚖️  体重: {stats.weight_kg:.1f} kg")

    if plan:
        lines.append(f"\n📋 减肥计划进度: {plan.progress_percent or 0:.1f}%")
        lines.append(f"   目标热量: {plan.daily_calorie_target:.0f} kcal/天")
        if plan.days_remaining:
            lines.append(f"   剩余天数: {plan.days_remaining} 天")

    return "\n".join(lines)


@tool
def get_week_summary() -> str:
    """获取最近7天的健康趋势摘要。当用户问"这周怎么样"、"最近一周"时调用。"""
    uid = get_current_user()
    stats_list = svc.get_week_summary(uid)

    if not stats_list:
        return "暂无本周数据"

    total_steps = sum(s.steps for s in stats_list)
    total_burned = sum(s.total_calories_burned for s in stats_list)
    total_diet = sum(s.diet_calories for s in stats_list)
    avg_sleep = sum(s.sleep_hours for s in stats_list) / max(1, len([s for s in stats_list if s.sleep_hours > 0]))
    avg_net = sum(s.net_calories for s in stats_list) / len(stats_list) if stats_list else 0

    lines = [
        f"📊 最近 7 天 ({stats_list[0].date} ~ {stats_list[-1].date})",
        f"━━━━━━━━━━━━━━━━",
        f"🚶 总步数: {total_steps:,} | 日均: {total_steps//7:,}",
        f"🔥 总消耗: {total_burned:.0f} kcal | 日均: {total_burned/7:.0f}",
        f"🍽️  总摄入: {total_diet:.0f} kcal | 日均: {total_diet/7:.0f}" if total_diet > 0 else "🍽️  尚未记录饮食",
        f"⚖️  日均净热量: {avg_net:+.0f} kcal",
        f"😴 日均睡眠: {avg_sleep:.1f} 小时",
    ]

    plan = svc.get_active_plan(uid)
    if plan and total_diet > 0:
        lines.append(f"\n📋 与计划对比:")
        cal_ok = total_diet / 7 <= plan.daily_calorie_target
        lines.append(f"   热量: {'✅ 达标' if cal_ok else '⚠️ 超出'} (目标 {plan.daily_calorie_target:.0f} kcal)")

    return "\n".join(lines)


@tool
def get_weight_trend(days: int = 30) -> str:
    """获取体重变化趋势。参数 days: 查看最近多少天（默认30）"""
    uid = get_current_user()
    trend = svc.get_weight_trend(uid, days)
    if not trend:
        return "暂无体重记录数据"

    if len(trend) >= 2:
        first_w = trend[0]["weight_kg"]
        last_w = trend[-1]["weight_kg"]
        change = last_w - first_w
        direction = "📉 下降" if change < 0 else ("📈 上升" if change > 0 else "➡️ 持平")

        lines = [
            f"⚖️  体重趋势 ({trend[0]['date']} ~ {trend[-1]['date']})",
            f"   起始: {first_w:.1f} kg → 最新: {last_w:.1f} kg",
            f"   变化: {change:+.1f} kg {direction}",
            f"\n   最近记录:",
        ]
        for r in trend[-7:]:
            lines.append(f"   {r['date']}: {r['weight_kg']:.1f} kg")
    else:
        lines = [f"⚖️ 体重: {trend[0]['weight_kg']:.1f} kg ({trend[0]['date']})"]

    return "\n".join(lines)


@tool
def get_recent_heart_rate(days: int = 7) -> str:
    """获取最近的心率数据。参数 days: 查看最近多少天（默认7）"""
    uid = get_current_user()
    start = (date.today() - timedelta(days=days - 1)).isoformat()
    rows = fetch_all(
        """SELECT date, ROUND(AVG(heart_rate),1) as avg_hr,
                  MIN(heart_rate) as min_hr, MAX(heart_rate) as max_hr
           FROM heart_rate WHERE user_id = ? AND date >= ? GROUP BY date ORDER BY date""",
        (uid, start)
    )
    if not rows:
        return "暂无心率数据"

    lines = [f"❤️ 最近 {days} 天心率:"]
    for r in rows:
        lines.append(
            f"   {r['date']}: 平均 {r['avg_hr']} bpm "
            f"(最低 {r['min_hr']} ~ 最高 {r['max_hr']})"
        )
    return "\n".join(lines)


# ========== 饮食记录工具 ==========

@tool
def log_food(
    food_name: str,
    calories_kcal: float,
    meal_type: str = "snack",
    protein_g: float = 0,
    carbs_g: float = 0,
    fat_g: float = 0,
) -> str:
    """
    记录用户吃的东西。当用户说"我吃了XXX"、"记录饮食"时调用。
    参数:
        food_name: 食物名称
        calories_kcal: 热量（千卡）
        meal_type: 餐次类型，breakfast/lunch/dinner/snack
        protein_g: 蛋白质克数（可选）
        carbs_g: 碳水克数（可选）
        fat_g: 脂肪克数（可选）
    """
    from app.models.schemas import DietEntry

    uid = get_current_user()
    entry = DietEntry(
        log_date=date.today(),
        meal_type=meal_type,
        food_name=food_name,
        calories_kcal=calories_kcal,
        protein_g=protein_g,
        carbs_g=carbs_g,
        fat_g=fat_g,
    )
    svc.add_diet_entry(uid, entry)

    daily = svc.get_daily_diet(uid)
    total_cal = sum(d.get("calories_kcal", 0) for d in daily)

    plan = svc.get_active_plan(uid)
    target = plan.daily_calorie_target if plan else 2000
    remaining = target - total_cal

    return (
        f"✅ 已记录: {food_name} ({calories_kcal:.0f} kcal)\n"
        f"   今日累计摄入: {total_cal:.0f} / {target:.0f} kcal\n"
        f"   剩余可摄入: {remaining:.0f} kcal"
    )


@tool
def get_today_diet() -> str:
    """获取今天已经记录的所有饮食"""
    uid = get_current_user()
    daily = svc.get_daily_diet(uid)
    if not daily:
        return "今天还没有饮食记录"

    total = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
    lines = ["🍽️ 今日饮食记录:", "━━━━━━━━━━━━━━━━"]

    for d in daily:
        emoji = {"breakfast": "🌅", "lunch": "☀️", "dinner": "🌙", "snack": "🍪"}.get(
            d["meal_type"], "🍽️"
        )
        lines.append(
            f"{emoji} [{d['meal_type']}] {d['food_name']}: {d['calories_kcal']:.0f} kcal"
        )
        total["calories"] += d.get("calories_kcal", 0)
        total["protein"] += d.get("protein_g", 0) or 0
        total["carbs"] += d.get("carbs_g", 0) or 0
        total["fat"] += d.get("fat_g", 0) or 0

    lines.append("━━━━━━━━━━━━━━━━")
    lines.append(
        f"📊 合计: {total['calories']:.0f} kcal | "
        f"蛋白质 {total['protein']:.0f}g | "
        f"碳水 {total['carbs']:.0f}g | "
        f"脂肪 {total['fat']:.0f}g"
    )
    return "\n".join(lines)


# ========== 计划管理工具 ==========

@tool
def create_weight_loss_plan(
    current_weight_kg: float,
    target_weight_kg: float,
    target_days: int = 90,
    daily_calorie_target: Optional[float] = None,
) -> str:
    """
    创建一个新的减肥计划。当用户说"帮我制定减肥计划"、"我想减肥"时调用。
    参数:
        current_weight_kg: 当前体重（公斤）
        target_weight_kg: 目标体重（公斤）
        target_days: 计划天数（默认90天）
        daily_calorie_target: 每日目标热量（可选，不提供则自动计算）
    """
    from app.models.schemas import WeightPlan

    uid = get_current_user()
    total_loss = current_weight_kg - target_weight_kg
    if total_loss <= 0:
        return "目标体重需要低于当前体重才能制定减肥计划"

    if daily_calorie_target is None:
        weekly_loss = total_loss / (target_days / 7)
        daily_deficit = (weekly_loss * 7700) / 7
        daily_calorie_target = max(1200, 1800 - daily_deficit * 0.5)

    plan = WeightPlan(
        target_date=date.today() + timedelta(days=target_days),
        start_weight_kg=current_weight_kg,
        target_weight_kg=target_weight_kg,
        daily_calorie_target=round(daily_calorie_target),
        daily_protein_target=round(target_weight_kg * 1.6, 1),
    )
    svc.create_weight_plan(uid, plan)

    weekly_loss = total_loss / (target_days / 7)

    return (
        f"🎯 减肥计划已创建！\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"起始体重: {current_weight_kg} kg\n"
        f"目标体重: {target_weight_kg} kg\n"
        f"需要减重: {total_loss:.1f} kg\n"
        f"计划周期: {target_days} 天\n"
        f"预计每周减重: {weekly_loss:.2f} kg\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"📋 每日目标:\n"
        f"   热量摄入: {daily_calorie_target:.0f} kcal\n"
        f"   蛋白质: {target_weight_kg * 1.6:.0f} g\n"
        f"   运动时长: ≥ 30 分钟\n"
        f"   步数目标: ≥ 10,000 步\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"💡 我会每天帮你追踪进展，加油！"
    )


@tool
def check_plan_progress() -> str:
    """检查当前减肥计划的执行进度"""
    uid = get_current_user()
    plan = svc.get_active_plan(uid)
    if not plan:
        return "当前没有进行中的减肥计划。你可以说'帮我制定一个减肥计划'来开始。"

    today_stats = svc.get_daily_stats(uid)

    return (
        f"📋 减肥计划进度\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"进度: {plan.progress_percent or 0:.1f}%\n"
        f"起始: {plan.start_weight_kg} kg → 目标: {plan.target_weight_kg} kg\n"
        f"剩余: {plan.days_remaining} 天\n"
        f"\n今日表现:\n"
        f"   热量: {today_stats.diet_calories:.0f}/{plan.daily_calorie_target:.0f} kcal "
        f"{'✅' if today_stats.diet_calories <= plan.daily_calorie_target else '⚠️'}\n"
        f"   步数: {today_stats.steps:,} 步 "
        f"{'✅' if today_stats.steps >= 10000 else '⚠️'}\n"
    )


# ========== 健康分析工具 ==========

@tool
def analyze_sleep_quality(days: int = 7) -> str:
    """
    Analyze sleep patterns. Call when the user asks about sleep quality, duration, or trends.
    """
    uid = get_current_user()
    end = date.today()
    start = end - timedelta(days=days - 1)
    rows = fetch_all(
        """SELECT date, SUM(duration_min) / 60.0 AS sleep_hours
           FROM sleep_analysis
           WHERE user_id = ? AND date BETWEEN ? AND ? AND duration_min > 0
           GROUP BY date ORDER BY date""",
        (uid, start.isoformat(), end.isoformat()),
    )
    if not rows:
        return "No sleep data found for this period. Make sure you wear your Apple Watch to bed with Sleep Tracking enabled."

    hours = [r["sleep_hours"] for r in rows]
    avg_hours = sum(hours) / len(hours)
    min_hours = min(hours)
    max_hours = max(hours)

    return (
        f"Sleep analysis (last {len(hours)} days with data)\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"Average recorded duration: {avg_hours:.1f} hours\n"
        f"Range: {min_hours:.1f} – {max_hours:.1f} hours\n"
        f"Days tracked: {len(hours)}/{days}"
    )


@tool
def get_health_advice() -> str:
    """基于当前数据生成综合健康建议。当用户问"给我一些建议"、"我需要注意什么"时调用。"""
    uid = get_current_user()
    today = svc.get_daily_stats(uid)
    week = svc.get_week_summary(uid)
    profile = svc.get_user_profile(uid)

    advices = []

    # 用户基本信息
    if profile:
        age = None
        if profile.get("date_of_birth"):
            try:
                dob = datetime.strptime(profile["date_of_birth"], "%Y-%m-%d")
                age = (date.today() - dob.date()).days // 365
            except (ValueError, TypeError):
                pass

    # 步数分析
    if today.steps < 5000:
        advices.append("🚶 步数偏少，建议每坐1小时起来走动5分钟，目标是每天10,000步")
    elif today.steps < 10000:
        advices.append("🚶 步数接近目标，再努力一点就能达到每日10,000步了")
    else:
        advices.append("🚶 步数达标，太棒了！")

    # 热量分析
    if today.diet_calories > today.total_energy_burned + 500:
        advices.append("⚖️ 今日热量摄入大于消耗，建议晚餐适当减量或多做有氧运动")
    elif today.diet_calories > 0 and today.net_calories < 0:
        advices.append("⚖️ 热量控制良好，保持热量缺口有助于减重")

    # 睡眠
    if 0 < today.sleep_hours < 7:
        advices.append("😴 睡眠不足，建议今晚早点休息，避免睡前使用手机")
    elif today.sleep_hours >= 7:
        advices.append("😴 睡眠时长良好")

    # 周趋势
    if len(week) >= 7:
        recent_steps = [s.steps for s in week[-3:]]
        earlier_steps = [s.steps for s in week[:4]]
        avg_recent = sum(recent_steps) / 3 if recent_steps else 0
        avg_earlier = sum(earlier_steps) / 4 if earlier_steps else 1
        if avg_recent < avg_earlier * 0.8:
            advices.append("📉 步数呈下降趋势，注意保持运动习惯")

    if not advices:
        advices.append("✅ 整体状态不错，继续保持！")

    return "\n".join([f"💡 健康建议:\n━━━━━━━━━━━━━━━━"] + advices)


# ========== 天气工具 ==========

@tool
def get_weather(city: str = "") -> str:
    """
    Get current weather for a city. Call when the user asks about weather.
    """
    from app.services.weather_service import get_weather_by_city

    target = city.strip() or _current_city
    if not target:
        return "Which city? Tell me the name or save a default city."

    return get_weather_by_city(target)


@tool
def set_default_city(city: str) -> str:
    """保存默认城市，后续查天气不用每次输入城市名。"""
    global _current_city
    _current_city = city.strip()
    return f"已保存默认城市: {_current_city}"


# ========== PubMed 工具 ==========

@tool
def search_pubmed(query: str) -> str:
    """
    Search PubMed for biomedical literature. Call when the user asks about research or studies.
    """
    from app.services.pubmed_service import search_pubmed_formatted
    return search_pubmed_formatted(query, max_results=5)


# ========== 汇总工具列表 ==========

ALL_TOOLS = [
    # 数据查询
    get_today_stats,
    get_week_summary,
    get_weight_trend,
    get_recent_heart_rate,
    # 饮食
    log_food,
    get_today_diet,
    # 计划
    create_weight_loss_plan,
    check_plan_progress,
    # 分析
    analyze_sleep_quality,
    get_health_advice,
    # 天气
    get_weather,
    set_default_city,
    # 文献
    search_pubmed,
]
