"""
健康数据服务层（多用户支持）
封装所有健康数据的 CRUD 和统计分析逻辑
"""
from datetime import date, datetime, timedelta
from typing import Optional
from app.db import fetch_all, fetch_one, execute
from app.models.schemas import (
    HealthSummary, DailyStats, DietEntry, WeightPlan,
    WeightPlanResponse, ChartData, DashboardData,
)


class HealthService:
    """健康数据服务 — 所有方法均支持 user_id 隔离"""

    # ========== 用户 ==========

    @staticmethod
    def get_user_profile(user_id: str) -> Optional[dict]:
        return fetch_one("SELECT * FROM users WHERE user_id = ?", (user_id,))

    @staticmethod
    def list_users() -> list[dict]:
        return fetch_all("SELECT * FROM users ORDER BY created_at DESC")

    @staticmethod
    def get_latest_weight(user_id: str) -> Optional[float]:
        row = fetch_one(
            "SELECT weight_kg FROM body_weight WHERE user_id = ? ORDER BY date DESC LIMIT 1",
            (user_id,)
        )
        return row["weight_kg"] if row else None

    @staticmethod
    def get_latest_height(user_id: str) -> Optional[float]:
        profile = HealthService.get_user_profile(user_id)
        return profile.get("height_cm") if profile else None

    # ========== 每日统计 ==========

    @staticmethod
    def get_daily_stats(user_id: str = "default", target_date: Optional[date] = None) -> DailyStats:
        if target_date is None:
            target_date = date.today()

        row = fetch_one(
            "SELECT * FROM daily_health_summary WHERE user_id = ? AND date = ?",
            (user_id, target_date.isoformat())
        )
        if not row:
            return DailyStats(date=target_date)

        return DailyStats(
            date=target_date,
            steps=row.get("step_count", 0),
            active_calories=row.get("active_energy_kcal", 0),
            total_calories_burned=row.get("total_energy_burned", 0),
            diet_calories=row.get("diet_calories", 0),
            net_calories=row.get("net_calories", 0),
            sleep_hours=row.get("sleep_hours", 0) or 0,
            weight_kg=row.get("weight_kg"),
        )

    @staticmethod
    def get_week_summary(user_id: str = "default", end_date: Optional[date] = None) -> list[DailyStats]:
        if end_date is None:
            end_date = date.today()
        start_date = end_date - timedelta(days=6)

        rows = fetch_all(
            """SELECT * FROM daily_health_summary
               WHERE user_id = ? AND date BETWEEN ? AND ?
               ORDER BY date""",
            (user_id, start_date.isoformat(), end_date.isoformat())
        )

        results = []
        current = start_date
        row_map = {r["date"]: r for r in rows}

        while current <= end_date:
            r = row_map.get(current.isoformat())
            if r:
                results.append(DailyStats(
                    date=current,
                    steps=r.get("step_count", 0),
                    active_calories=r.get("active_energy_kcal", 0),
                    total_calories_burned=r.get("total_energy_burned", 0),
                    diet_calories=r.get("diet_calories", 0),
                    net_calories=r.get("net_calories", 0),
                    sleep_hours=r.get("sleep_hours", 0) or 0,
                    weight_kg=r.get("weight_kg"),
                ))
            else:
                results.append(DailyStats(date=current))
            current += timedelta(days=1)

        return results

    # ========== 饮食记录 ==========

    @staticmethod
    def add_diet_entry(user_id: str, entry: DietEntry) -> dict:
        row_id = execute(
            """INSERT INTO diet_log
               (user_id, date, meal_type, food_name, portion, calories_kcal,
                protein_g, carbs_g, fat_g, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                entry.log_date.isoformat(),
                entry.meal_type,
                entry.food_name,
                entry.portion or "",
                entry.calories_kcal,
                entry.protein_g or 0,
                entry.carbs_g or 0,
                entry.fat_g or 0,
                entry.notes or "",
            )
        )
        return {"id": row_id, "status": "recorded", "user_id": user_id}

    @staticmethod
    def get_daily_diet(user_id: str = "default", target_date: Optional[date] = None) -> list[dict]:
        if target_date is None:
            target_date = date.today()
        return fetch_all(
            """SELECT * FROM diet_log
               WHERE user_id = ? AND date = ? ORDER BY created_at""",
            (user_id, target_date.isoformat())
        )

    @staticmethod
    def get_diet_summary(user_id: str = "default", days: int = 7) -> list[dict]:
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        return fetch_all(
            """SELECT * FROM daily_diet_summary
               WHERE user_id = ? AND date >= ? ORDER BY date DESC""",
            (user_id, start)
        )

    # ========== 体重管理 ==========

    @staticmethod
    def get_weight_trend(user_id: str = "default", days: int = 30) -> list[dict]:
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        return fetch_all(
            """SELECT date, weight_kg FROM body_weight
               WHERE user_id = ? AND date >= ? ORDER BY date""",
            (user_id, start)
        )

    @staticmethod
    def record_weight(user_id: str, weight_date: date, weight_kg: float) -> dict:
        execute(
            """INSERT OR REPLACE INTO body_weight (user_id, date, weight_kg)
               VALUES (?, ?, ?)""",
            (user_id, weight_date.isoformat(), weight_kg)
        )
        return {"date": weight_date.isoformat(), "weight_kg": weight_kg}

    # ========== 减肥计划 ==========

    @staticmethod
    def create_weight_plan(user_id: str, plan: WeightPlan) -> int:
        return execute(
            """INSERT INTO weight_plans
               (user_id, start_date, target_date, start_weight_kg, target_weight_kg,
                daily_calorie_target, daily_protein_target, weekly_exercise_target_min, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                plan.start_date.isoformat(),
                plan.target_date.isoformat() if plan.target_date else None,
                plan.start_weight_kg,
                plan.target_weight_kg,
                plan.daily_calorie_target,
                plan.daily_protein_target or 60,
                plan.weekly_exercise_target_min or 150,
                plan.notes or "",
            )
        )

    @staticmethod
    def get_active_plan(user_id: str = "default") -> Optional[WeightPlanResponse]:
        row = fetch_one(
            "SELECT * FROM weight_plans WHERE user_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1",
            (user_id,)
        )
        if not row:
            return None

        target_date_val = row.get("target_date")
        days_remaining = None
        progress_percent = None

        if target_date_val:
            tgt = datetime.strptime(target_date_val, "%Y-%m-%d").date()
            days_remaining = (tgt - date.today()).days

        start_w = row["start_weight_kg"]
        target_w = row["target_weight_kg"]
        if start_w and target_w and start_w != target_w:
            latest = fetch_one(
                "SELECT weight_kg FROM body_weight WHERE user_id = ? ORDER BY date DESC LIMIT 1",
                (user_id,)
            )
            if latest:
                current_w = latest["weight_kg"]
                total_to_lose = start_w - target_w
                lost = start_w - current_w
                progress_percent = min(100, max(0, round(lost / total_to_lose * 100, 1)))

        return WeightPlanResponse(
            id=row["id"],
            start_date=row["start_date"],
            target_date=target_date_val,
            start_weight_kg=row["start_weight_kg"],
            target_weight_kg=row["target_weight_kg"],
            daily_calorie_target=row["daily_calorie_target"],
            daily_protein_target=row.get("daily_protein_target"),
            weekly_exercise_target_min=row.get("weekly_exercise_target_min"),
            status=row["status"],
            notes=row.get("notes"),
            created_at=row["created_at"],
            days_remaining=days_remaining,
            progress_percent=progress_percent,
        )

    # ========== 报表数据 ==========

    @staticmethod
    def get_calorie_balance(user_id: str = "default", days: int = 7) -> dict:
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        rows = fetch_all(
            """SELECT date, total_energy_burned, diet_calories, net_calories
               FROM daily_health_summary WHERE user_id = ? AND date >= ? ORDER BY date""",
            (user_id, start)
        )
        return {
            "labels": [r["date"][5:] for r in rows],
            "burned": [r["total_energy_burned"] for r in rows],
            "consumed": [r["diet_calories"] for r in rows],
            "net": [r["net_calories"] for r in rows],
        }

    @staticmethod
    def get_steps_chart(user_id: str = "default", days: int = 7) -> ChartData:
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        rows = fetch_all(
            "SELECT date, step_count FROM daily_steps WHERE user_id = ? AND date >= ? ORDER BY date",
            (user_id, start)
        )
        return ChartData(
            chart_type="bar",
            title="每日步数",
            labels=[r["date"][5:] for r in rows],
            datasets=[{
                "label": "步数",
                "data": [r["step_count"] for r in rows],
                "backgroundColor": "#3B82F6",
                "borderRadius": 4,
            }],
        )

    @staticmethod
    def get_heart_rate_chart(user_id: str = "default", days: int = 7) -> ChartData:
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        resting_rows = fetch_all(
            """SELECT date, AVG(heart_rate) as avg_hr
               FROM heart_rate WHERE heart_rate_type = 'resting'
               AND user_id = ? AND date >= ? GROUP BY date ORDER BY date""",
            (user_id, start)
        )
        return ChartData(
            chart_type="line",
            title="静息心率趋势",
            labels=[r["date"][5:] for r in resting_rows],
            datasets=[{
                "label": "静息心率",
                "data": [round(r["avg_hr"], 1) for r in resting_rows],
                "borderColor": "#EF4444",
                "backgroundColor": "rgba(239,68,68,0.1)",
                "fill": True,
                "tension": 0.4,
            }],
        )

    @staticmethod
    def build_dashboard(user_id: str = "default") -> DashboardData:
        today_stats = HealthService.get_daily_stats(user_id)
        week_stats = HealthService.get_week_summary(user_id)
        weight_trend = HealthService.get_weight_trend(user_id, 30)
        calorie_balance = HealthService.get_calorie_balance(user_id, 7)

        charts = [
            HealthService.get_steps_chart(user_id, 7),
            HealthService.get_heart_rate_chart(user_id, 7),
            ChartData(
                chart_type="bar",
                title="热量平衡",
                labels=calorie_balance["labels"],
                datasets=[
                    {"label": "消耗", "data": calorie_balance["burned"],
                     "backgroundColor": "#EF4444"},
                    {"label": "摄入", "data": calorie_balance["consumed"],
                     "backgroundColor": "#3B82F6"},
                ],
            ),
        ]

        return DashboardData(
            today=today_stats,
            week_summary=week_stats,
            weight_trend=weight_trend,
            calorie_balance=calorie_balance,
            charts=charts,
        )

    # ========== Heatmap ==========

    @staticmethod
    def get_heatmap_data(user_id: str = "default", days: int = 365) -> dict:
        """Return daily data-coverage scores for the heatmap."""
        end = date.today()
        start = end - timedelta(days=days - 1)

        # Query each table for dates with >=1 record
        def has_data(table: str, date_col: str = "date") -> set[str]:
            rows = fetch_all(
                f"SELECT DISTINCT {date_col} as d FROM {table} WHERE user_id = ? AND {date_col} >= ?",
                (user_id, start.isoformat()),
            )
            return {r["d"] for r in rows}

        steps_dates = has_data("daily_steps")
        hr_dates = has_data("heart_rate")
        sleep_dates = has_data("sleep_analysis")
        energy_dates = has_data("energy_burned")
        spo2_dates = has_data("oxygen_saturation")
        workouts_dates = has_data("workouts")

        data = []
        current = start
        while current <= end:
            d = current.isoformat()
            detail = {
                "steps": d in steps_dates,
                "heart_rate": d in hr_dates,
                "sleep": d in sleep_dates,
                "energy": d in energy_dates,
                "spo2": d in spo2_dates,
                "workouts": d in workouts_dates,
            }
            score = sum(1 for v in detail.values() if v)
            data.append({"date": d, "score": score, **detail})
            current += timedelta(days=1)

        return {"data": data, "max_score": 6}
