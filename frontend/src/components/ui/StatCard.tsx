"use client";

interface StatCardProps {
  label: string;
  value: string | number;
  unit?: string;
  color: string;
  goal?: string;
  progress?: number;
}

export default function StatCard({ label, value, unit, color, goal, progress }: StatCardProps) {
  return (
    <div
      className="rounded-2xl p-4 flex flex-col gap-1.5"
      style={{
        background: "var(--bg-card)",
        boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)",
      }}
    >
      <span className="text-[12px] font-medium tracking-tight" style={{ color: "var(--text-secondary)" }}>
        {label}
      </span>

      <div className="flex items-baseline gap-0.5">
        <span className="text-[28px] font-semibold tracking-tight" style={{ color: "var(--text-primary)" }}>
          {typeof value === "number" ? value.toLocaleString() : value}
        </span>
        {unit && (
          <span className="text-[13px] font-medium" style={{ color: "var(--text-tertiary)" }}>{unit}</span>
        )}
      </div>

      {goal && progress !== undefined && (
        <div className="mt-0.5">
          <div className="flex justify-between mb-0.5">
            <span className="text-[10px]" style={{ color: "var(--text-tertiary)" }}>{goal}</span>
          </div>
          <div className="h-[3px] rounded-full" style={{ background: "rgba(0,0,0,0.06)" }}>
            <div
              className="h-[3px] rounded-full transition-all duration-500"
              style={{ width: `${Math.min(100, progress)}%`, background: color }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
