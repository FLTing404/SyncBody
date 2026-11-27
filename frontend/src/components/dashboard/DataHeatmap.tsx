"use client";

import { useState, useEffect, useMemo } from "react";
import { getHeatmap } from "@/lib/api";
import type { HeatmapEntry } from "@/lib/api";

const COLORS = [
  "rgba(0,0,0,0.04)",
  "rgba(52,199,89,0.18)",
  "rgba(52,199,89,0.35)",
  "rgba(52,199,89,0.55)",
  "rgba(52,199,89,0.72)",
  "rgba(52,199,89,0.88)",
  "rgba(48,179,80,1)",
];

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

interface Props { userId?: string }

export default function DataHeatmap({ userId = "default" }: Props) {
  const [data, setData] = useState<HeatmapEntry[]>([]);
  const [maxScore, setMaxScore] = useState(6);
  const [days, setDays] = useState(365);
  const [tooltip, setTooltip] = useState<{ x: number; y: number; entry: HeatmapEntry } | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setTooltip(null);
    getHeatmap(userId, days, controller.signal).then((r) => {
      if (!controller.signal.aborted) {
        setData(r.data);
        setMaxScore(r.max_score);
      }
    }).catch(() => {});
    return () => controller.abort();
  }, [userId, days]);

  // Build a 2D array: rows[dayOfWeek][weekIndex] = HeatmapEntry | null
  // 0 = Monday, 6 = Sunday
  const { rows, monthLabels, colCount } = useMemo(() => {
    if (!data.length) return { rows: [] as (HeatmapEntry | null)[][], monthLabels: [] as { idx: number; label: string }[], colCount: 0 };

    const firstDate = new Date(data[0].date);
    // Determine which weekday the first entry is (0=Mon, 6=Sun)
    const jsDay = firstDate.getUTCDay(); // 0=Sun
    const monBased = jsDay === 0 ? 6 : jsDay - 1; // 0=Mon

    // Build all cells start-aligned to Monday of first week
    const cells: (HeatmapEntry | null)[] = [];
    // pad beginning of first week
    for (let i = 0; i < monBased; i++) cells.push(null);
    for (const e of data) cells.push(e);
    // pad end of last week
    while (cells.length % 7 !== 0) cells.push(null);

    const cols = cells.length / 7;

    // Transpose: rows[0..6] each with `cols` entries
    const rows: (HeatmapEntry | null)[][] = [];
    for (let dow = 0; dow < 7; dow++) {
      const row: (HeatmapEntry | null)[] = [];
      for (let w = 0; w < cols; w++) {
        row.push(cells[w * 7 + dow]);
      }
      rows.push(row);
    }

    // Month labels: find which week a new month starts
    const labels: { idx: number; label: string }[] = [];
    let lastMonth = -1;
    rows[0].forEach((_, weekIdx) => {
      // Find first non-null entry in this week column
      for (let dow = 0; dow < 7; dow++) {
        const e = rows[dow][weekIdx];
        if (e) {
          const m = new Date(e.date).getUTCMonth();
          if (m !== lastMonth) {
            labels.push({ idx: weekIdx, label: MONTHS[m] });
            lastMonth = m;
          }
          break;
        }
      }
    });

    return { rows, monthLabels: labels, colCount: cols };
  }, [data]);

  if (!data.length) return null;

  const CELL = 13; // px
  const GAP = 2;

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>Data Coverage</span>
        <div className="flex gap-0.5">
          {[90, 180, 365].map((n) => (
            <button
              key={n}
              onClick={() => setDays(n)}
              className="text-[10px] px-1.5 py-0.5 rounded"
              style={{
                background: days === n ? "var(--fill-blue)" : "transparent",
                color: days === n ? "#fff" : "var(--text-tertiary)",
              }}
            >{n}d</button>
          ))}
        </div>
      </div>

      {/* Calendar */}
      <div className="overflow-x-auto">
        <div style={{ minWidth: colCount * (CELL + GAP) + 32 }} className="relative">
          {/* Month labels */}
          <div className="flex mb-1" style={{ paddingLeft: 30 }}>
            {monthLabels.map(({ idx, label }) => (
              <div
                key={`${label}-${idx}`}
                className="text-[9px]"
                style={{
                  position: "absolute",
                  left: 30 + idx * (CELL + GAP),
                  top: 0,
                  color: "var(--text-tertiary)",
                }}
              >
                {label}
              </div>
            ))}
            <div style={{ height: 12 }} />
          </div>

          {/* Rows */}
          {rows.map((row, dow) => (
            <div key={dow} className="flex items-center" style={{ height: CELL, marginBottom: dow < 6 ? GAP : 0 }}>
              {/* Day label */}
              <div className="text-[9px] flex-shrink-0" style={{ width: 28, color: "var(--text-tertiary)", textAlign: "right", paddingRight: 4 }}>
                {dow % 2 === 0 ? ["Mon", "", "Wed", "", "Fri", "", "Sun"][dow] : ""}
              </div>
              {/* Cells for this row */}
              {row.map((entry, w) => (
                <div
                  key={w}
                  className="rounded-[2px] cursor-pointer flex-shrink-0 transition-colors"
                  style={{
                    width: CELL,
                    height: CELL,
                    marginLeft: w > 0 ? GAP : 0,
                    background: entry ? COLORS[Math.min(entry.score, maxScore)] : "transparent",
                    border: entry ? "none" : "1px solid rgba(0,0,0,0.04)",
                  }}
                  onMouseEnter={(e) => {
                    if (!entry) return;
                    const rect = (e.target as HTMLElement).getBoundingClientRect();
                    setTooltip({ x: rect.left + rect.width / 2, y: rect.top - 8, entry });
                  }}
                  onMouseLeave={() => setTooltip(null)}
                />
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* Tooltip */}
      {tooltip && (
        <div
          className="fixed z-50 px-2.5 py-1.5 rounded-lg text-[11px] pointer-events-none"
          style={{
            background: "rgba(28,28,30,0.94)",
            color: "#f5f5f7",
            left: tooltip.x,
            top: tooltip.y,
            transform: "translate(-50%, -100%)",
            whiteSpace: "nowrap",
          }}
        >
          <div className="font-medium">
            {new Date(tooltip.entry.date).toLocaleDateString("en", { weekday: "short", month: "short", day: "numeric", year: "numeric", timeZone: "UTC" })}
          </div>
          <div style={{ color: "#aeaeb2" }}>
            Score {tooltip.entry.score}/{maxScore}
            {' · '}
            {[
              tooltip.entry.steps && "Steps",
              tooltip.entry.heart_rate && "HR",
              tooltip.entry.sleep && "Sleep",
              tooltip.entry.energy && "Energy",
              tooltip.entry.spo2 && "SpO₂",
              tooltip.entry.workouts && "Workout",
            ].filter(Boolean).join(", ") || "No data"}
          </div>
        </div>
      )}

      {/* Legend */}
      <div className="flex items-center justify-end gap-1 mt-2">
        <span className="text-[9px]" style={{ color: "var(--text-tertiary)" }}>Less</span>
        {COLORS.map((c, i) => (
          <div key={i} className="rounded-[2px] flex-shrink-0" style={{ width: 10, height: 10, background: c }} />
        ))}
        <span className="text-[9px]" style={{ color: "var(--text-tertiary)" }}>More</span>
      </div>
    </div>
  );
}
