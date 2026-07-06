"use client";

import ReactECharts from "echarts-for-react";
import type { ChartData } from "@/lib/api";

const BASE = {
  grid: { top: 8, right: 12, bottom: 20, left: 40 },
  animationDuration: 600,
  tooltip: {
    trigger: "axis" as const,
    backgroundColor: "rgba(28,28,30,0.92)",
    borderWidth: 0,
    borderRadius: 8,
    padding: [8, 12],
    textStyle: { color: "#f5f5f7", fontSize: 12, fontFamily: '-apple-system, "Helvetica Neue", sans-serif' },
  },
};


export function StepsChart({ data }: { data?: ChartData }) {
  if (!data) return <Empty />;
  const opt = {
    ...BASE,
    xAxis: { type: "category" as const, data: data.labels, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    yAxis: { type: "value" as const, splitLine: { lineStyle: { color: "rgba(0,0,0,0.04)" } }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    series: [{
      type: "bar" as const, data: data.datasets[0]?.data || [],
      itemStyle: { color: "#007aff", borderRadius: [4, 4, 0, 0] },
      barWidth: 22,
      markLine: { silent: true, symbol: "none", lineStyle: { color: "#34c759", type: "dashed" as const, width: 1 }, label: { fontSize: 10, color: "#34c759" }, data: [{ yAxis: 10000, name: "目标" }] },
    }],
  };
  return <ReactECharts option={opt} style={{ height: 200 }} />;
}


export function HeartRateChart({ data }: { data?: ChartData }) {
  if (!data) return <Empty />;
  const opt = {
    ...BASE,
    xAxis: { type: "category" as const, data: data.labels, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    yAxis: { type: "value" as const, splitLine: { lineStyle: { color: "rgba(0,0,0,0.04)" } }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    series: [{
      type: "line" as const, data: data.datasets[0]?.data || [],
      lineStyle: { color: "#ff2d55", width: 2 },
      itemStyle: { color: "#ff2d55" },
      symbol: "circle", symbolSize: 4,
      areaStyle: { color: { type: "linear" as const, x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: "rgba(255,45,85,0.12)" }, { offset: 1, color: "rgba(255,45,85,0)" }] } },
      smooth: true,
    }],
  };
  return <ReactECharts option={opt} style={{ height: 200 }} />;
}


export function CaloriesChart({ data }: { data: ChartData }) {
  if (!data.labels?.length) return <Empty />;
  const opt = {
    ...BASE,
    xAxis: { type: "category" as const, data: data.labels, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    yAxis: { type: "value" as const, splitLine: { lineStyle: { color: "rgba(0,0,0,0.04)" } }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    series: data.datasets.map((ds) => ({
      name: ds.label, type: "bar" as const, data: ds.data,
      itemStyle: { color: ds.label === "消耗" ? "#ff3b30" : "#007aff", borderRadius: [3, 3, 0, 0] },
      barWidth: 16, barGap: "30%",
    })),
  };
  return <ReactECharts option={opt} style={{ height: 200 }} />;
}


export function WeightTrendChart({ data }: { data: { date: string; weight_kg: number }[] }) {
  if (!data?.length) return <Empty label="暂无体重数据" />;
  const opt = {
    ...BASE,
    xAxis: { type: "category" as const, data: data.map(d => d.date.slice(5)), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    yAxis: { type: "value" as const, name: "kg", nameTextStyle: { color: "#aeaeb2", fontSize: 10 }, splitLine: { lineStyle: { color: "rgba(0,0,0,0.04)" } }, axisLabel: { color: "#aeaeb2", fontSize: 10 } },
    series: [{
      type: "line" as const, data: data.map(d => d.weight_kg),
      lineStyle: { color: "#ff9500", width: 2.5 },
      itemStyle: { color: "#ff9500" },
      symbol: "circle", symbolSize: 6,
      areaStyle: { color: { type: "linear" as const, x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: "rgba(255,149,0,0.1)" }, { offset: 1, color: "rgba(255,149,0,0)" }] } },
      smooth: true,
    }],
  };
  return <ReactECharts option={opt} style={{ height: 200 }} />;
}


function Empty({ label = "No data" }: { label?: string }) {
  return <div className="flex items-center justify-center h-[200px] text-[13px]" style={{ color: "var(--text-tertiary)" }}>{label}</div>;
}
