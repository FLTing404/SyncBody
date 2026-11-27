"""
健康数据 API — 多用户支持
"""
from datetime import date
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import (
    DietEntry, WeightPlan, WeightPlanResponse,
    HealthSummary, DailyStats, DashboardData,
)
from app.services.health_service import HealthService

router = APIRouter(prefix="/api/health", tags=["health"])
svc = HealthService()


# ========== 用户 ==========

@router.get("/users")
async def list_users():
    """列出所有已注册用户"""
    return svc.list_users()


@router.get("/users/current")
async def get_user(user_id: str = Query("default")):
    """获取用户画像"""
    profile = svc.get_user_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"用户不存在: {user_id}")
    return profile


# ========== 看板数据 ==========

@router.get("/dashboard", response_model=DashboardData)
async def get_dashboard(user_id: str = Query("default")):
    """获取完整看板数据"""
    try:
        return svc.build_dashboard(user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/daily", response_model=DailyStats)
async def get_daily(
    user_id: str = Query("default"),
    date_str: Optional[str] = Query(None, alias="date"),
):
    """获取指定日期的统计"""
    target = date.fromisoformat(date_str) if date_str else date.today()
    return svc.get_daily_stats(user_id, target)


@router.get("/week", response_model=list[DailyStats])
async def get_week(user_id: str = Query("default")):
    """获取最近7天统计"""
    return svc.get_week_summary(user_id)


# ========== 饮食 ==========

@router.post("/diet")
async def add_diet(entry: DietEntry, user_id: str = Query("default")):
    """添加饮食记录"""
    try:
        return svc.add_diet_entry(user_id, entry)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/diet")
async def get_diet(
    user_id: str = Query("default"),
    date_str: Optional[str] = Query(None, alias="date"),
):
    """获取某日饮食"""
    target = date.fromisoformat(date_str) if date_str else date.today()
    return {"date": target.isoformat(), "meals": svc.get_daily_diet(user_id, target)}


@router.get("/diet/summary")
async def get_diet_summary(user_id: str = Query("default"), days: int = Query(7, ge=1, le=90)):
    """获取近期饮食汇总"""
    return svc.get_diet_summary(user_id, days)


# ========== 体重 ==========

@router.get("/weight")
async def get_weight_trend(user_id: str = Query("default"), days: int = Query(30, ge=1, le=365)):
    """获取体重趋势"""
    return svc.get_weight_trend(user_id, days)


@router.post("/weight")
async def record_weight(
    weight_kg: float = Query(...),
    user_id: str = Query("default"),
    date_str: Optional[str] = Query(None, alias="date"),
):
    """记录体重"""
    target = date.fromisoformat(date_str) if date_str else date.today()
    return svc.record_weight(user_id, target, weight_kg)


# ========== 减肥计划 ==========

@router.post("/plan", response_model=WeightPlanResponse)
async def create_plan(plan: WeightPlan, user_id: str = Query("default")):
    """创建减肥计划"""
    try:
        svc.create_weight_plan(user_id, plan)
        active = svc.get_active_plan(user_id)
        if active:
            return active
        raise HTTPException(status_code=500, detail="计划创建失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plan")
async def get_plan(user_id: str = Query("default")):
    """获取当前活跃的减肥计划"""
    plan = svc.get_active_plan(user_id)
    if not plan:
        raise HTTPException(status_code=404, detail="暂无进行中的减肥计划")
    return plan


# ========== 图表 ==========

@router.get("/charts/steps")
async def get_steps_chart(user_id: str = Query("default"), days: int = Query(7, ge=1, le=90)):
    return svc.get_steps_chart(user_id, days)


@router.get("/charts/heart-rate")
async def get_heart_rate_chart(user_id: str = Query("default"), days: int = Query(7, ge=1, le=90)):
    return svc.get_heart_rate_chart(user_id, days)


@router.get("/charts/calories")
async def get_calorie_chart(user_id: str = Query("default"), days: int = Query(7, ge=1, le=90)):
    return svc.get_calorie_balance(user_id, days)


@router.get("/heatmap")
async def get_heatmap(user_id: str = Query("default"), days: int = Query(365, ge=7, le=730)):
    """Daily data-coverage scores for the contribution-style heatmap"""
    return svc.get_heatmap_data(user_id, days)
