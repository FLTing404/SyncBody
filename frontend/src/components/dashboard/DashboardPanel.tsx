"use client";

import { useState, useEffect, useCallback } from "react";
import { RefreshCw } from "lucide-react";
import StatCard from "@/components/ui/StatCard";
import { StepsChart, HeartRateChart, CaloriesChart, WeightTrendChart } from "@/components/dashboard/HealthCharts";
import DataHeatmap from "@/components/dashboard/DataHeatmap";
import { getDashboard } from "@/lib/api";
import { useT } from "@/lib/i18n";
import type { DashboardData } from "@/lib/api";

const COLORS = {
  steps: "#007aff",
  calories: "#ff3b30",
  diet: "#34c759",
  sleep: "#af52de",
  weight: "#ff9500",
  hr: "#ff2d55",
};

interface Props { userId?: string }

export default function DashboardPanel({ userId = "default" }: Props) {
  const { t } = useT();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    setLoading(true);
    setErr(null);
    try { setData(await getDashboard(userId)); }
    catch (e: any) { setErr(e.message); }
    finally { setLoading(false); }
  }, [userId]);

  useEffect(() => { fetch(); }, [fetch]);

  if (loading && !data) {
    return <div className="flex items-center justify-center h-full"><RefreshCw size={18} className="animate-spin" style={{ color: "var(--text-tertiary)" }} /></div>;
  }
  if (err) {
    return <div className="flex flex-col items-center justify-center h-full gap-2"><p className="text-sm" style={{ color: "var(--fill-red)" }}>{t.loadError}</p><button onClick={fetch} className="text-[13px] px-3 py-1 rounded-full" style={{ color: "var(--fill-blue)", background: "var(--bg-card)" }}>{t.retry}</button></div>;
  }
  if (!data) return null;

  const { today, weight_trend, calorie_balance } = data;

  const cards = [
    { label: t.steps, value: today.steps, unit: t.steps === "Steps" ? "steps" : "步", color: COLORS.steps, goal: t.stepsGoal, progress: (today.steps / 10000) * 100 },
    { label: t.activeEnergy, value: today.active_calories, unit: "kcal", color: COLORS.calories, goal: t.energyGoal, progress: (today.active_calories / 500) * 100 },
    { label: t.dietIntake, value: today.diet_calories, unit: "kcal", color: COLORS.diet, goal: t.dietGoal, progress: today.diet_calories > 0 ? (today.diet_calories / 2000) * 100 : 0 },
    { label: t.netCalories, value: `${today.net_calories > 0 ? "+" : ""}${today.net_calories}`, unit: "kcal", color: today.net_calories > 0 ? COLORS.calories : COLORS.diet },
    { label: t.sleep, value: today.sleep_hours, unit: t.sleep === "Sleep" ? "hr" : "小时", color: COLORS.sleep, goal: t.sleepGoal, progress: (today.sleep_hours / 8) * 100 },
    { label: t.weight, value: today.weight_kg ?? "--", unit: today.weight_kg ? "kg" : "", color: COLORS.weight },
  ];

  return (
    <div className="h-full overflow-y-auto">
      <div className="max-w-2xl mx-auto px-4 py-4 space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <h2 className="text-[20px] font-semibold tracking-tight">{t.stats}</h2>
          <button onClick={fetch} className="p-1.5 rounded-full transition-opacity" style={{ color: "var(--text-secondary)" }}>
            <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
          </button>
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-3 gap-2.5">
          {cards.map((c) => <StatCard key={c.label} {...c} />)}
        </div>

        {/* Heatmap */}
        <div className="rounded-2xl p-4" style={{ background: "var(--bg-card)", boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)" }}>
          <DataHeatmap key={userId} userId={userId} />
        </div>

        {/* Charts */}
        <div className="space-y-3">
          <div className="rounded-2xl p-4" style={{ background: "var(--bg-card)", boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)" }}>
            <StepsChart data={data.charts.find(c => c.title.includes("步数"))} />
          </div>
          <div className="rounded-2xl p-4" style={{ background: "var(--bg-card)", boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)" }}>
            <HeartRateChart data={data.charts.find(c => c.chart_type === "line" && c.title.includes("心率"))} />
          </div>
          <div className="rounded-2xl p-4" style={{ background: "var(--bg-card)", boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)" }}>
            <CaloriesChart data={{
              chart_type: "bar", title: "热量平衡",
              labels: calorie_balance.labels,
              datasets: [
                { label: "消耗", data: calorie_balance.burned },
                { label: "摄入", data: calorie_balance.consumed },
              ],
            }} />
          </div>
          <div className="rounded-2xl p-4" style={{ background: "var(--bg-card)", boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)" }}>
            <WeightTrendChart data={weight_trend} />
          </div>
        </div>
      </div>
    </div>
  );
}
