"""
Pydantic data models
"""
from __future__ import annotations
from datetime import date as _date, datetime
from typing import Optional
from pydantic import BaseModel, Field


# ========== 聊天 ==========

class ChatRequest(BaseModel):
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(None, description="Session ID")
    user_id: str = Field(default="default", description="User identifier")
    city: Optional[str] = Field(None, description="User's city for weather")
    language: Optional[str] = Field(default="en", description="Response language: en / zh")


class ChatResponse(BaseModel):
    reply: str = Field(..., description="AI 助手的回复")
    session_id: str = Field(..., description="会话ID")
    metadata: Optional[dict] = Field(default=None, description="附加元数据（如图表数据等）")


# ========== 饮食 ==========

class DietEntry(BaseModel):
    log_date: _date = Field(default_factory=_date.today, description="日期")
    meal_type: str = Field(default="snack", description="餐次类型: breakfast/lunch/dinner/snack")
    food_name: str = Field(..., description="食物名称")
    portion: Optional[str] = Field(None, description="分量描述")
    calories_kcal: float = Field(default=0, description="热量(千卡)")
    protein_g: Optional[float] = Field(default=0, description="蛋白质(克)")
    carbs_g: Optional[float] = Field(default=0, description="碳水(克)")
    fat_g: Optional[float] = Field(default=0, description="脂肪(克)")
    notes: Optional[str] = Field(None, description="备注")


class DietQuery(BaseModel):
    date_from: Optional[_date] = None
    date_to: Optional[_date] = None


# ========== 健康摘要 ==========

class HealthSummary(BaseModel):
    date: _date
    step_count: int = 0
    active_energy_kcal: float = 0
    basal_energy_kcal: float = 0
    total_energy_burned: float = 0
    diet_calories: float = 0
    diet_protein: float = 0
    net_calories: float = 0
    sleep_hours: float = 0
    resting_heart_rate: Optional[float] = None
    avg_heart_rate: Optional[float] = None
    spo2_avg: Optional[float] = None
    weight_kg: Optional[float] = None
    workout_minutes: float = 0


class DailyStats(BaseModel):
    date: _date
    steps: int = 0
    active_calories: float = 0
    total_calories_burned: float = 0
    diet_calories: float = 0
    net_calories: float = 0
    sleep_hours: float = 0
    weight_kg: Optional[float] = None


# ========== 减肥计划 ==========

class WeightPlan(BaseModel):
    start_date: _date = Field(default_factory=_date.today)
    target_date: Optional[_date] = None
    start_weight_kg: float = Field(..., description="起始体重")
    target_weight_kg: float = Field(..., description="目标体重")
    daily_calorie_target: float = Field(..., description="每日目标热量")
    daily_protein_target: Optional[float] = Field(default=60, description="每日蛋白质目标(克)")
    weekly_exercise_target_min: Optional[float] = Field(default=150, description="每周运动目标(分钟)")
    notes: Optional[str] = None


class WeightPlanResponse(WeightPlan):
    id: int
    status: str = "active"
    created_at: datetime
    # 计算字段
    days_remaining: Optional[int] = None
    progress_percent: Optional[float] = None


# ========== 图表数据 ==========

class ChartData(BaseModel):
    chart_type: str = Field(..., description="图表类型: line/bar/pie/radar")
    title: str = ""
    labels: list[str] = Field(default_factory=list)
    datasets: list[dict] = Field(default_factory=list)
    options: Optional[dict] = None


class DashboardData(BaseModel):
    today: DailyStats
    week_summary: list[DailyStats]
    weight_trend: list[dict]
    calorie_balance: dict
    charts: list[ChartData] = Field(default_factory=list)
