/**
 * 后端 API 客户端
 * 封装所有与 FastAPI 后端的通信
 */

const API_BASE = "/api";

// ========== 通用请求 ==========

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  if (!res.ok) {
    const errorText = await res.text();
    throw new Error(`API Error (${res.status}): ${errorText}`);
  }

  return res.json();
}

// ========== 聊天 API ==========

export interface ChatRequest {
  message: string;
  session_id?: string;
  user_id?: string;
  city?: string;
  language?: string;
}

export interface ChatResponse {
  reply: string;
  session_id: string;
  metadata?: {
    tools_used?: string[];
  };
}

export async function sendMessage(req: ChatRequest, userId?: string): Promise<ChatResponse> {
  return request<ChatResponse>("/chat/send", {
    method: "POST",
    body: JSON.stringify({ ...req, user_id: userId || "default" }),
  });
}

/**
 * SSE 流式聊天
 */
export function streamMessage(
  req: ChatRequest,
  onChunk: (text: string) => void,
  onDone: () => void,
  onError: (err: Error) => void,
): AbortController {
  const controller = new AbortController();

  fetch(`${API_BASE}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
    signal: controller.signal,
  })
    .then(async (response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const reader = response.body?.getReader();
      if (!reader) throw new Error("No response body");

      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = line.slice(6);
            if (data === "[DONE]") {
              onDone();
              return;
            }
            try {
              const parsed = JSON.parse(data);
              if (parsed.text) onChunk(parsed.text);
            } catch {
              // 忽略解析错误
            }
          }
        }
      }
      onDone();
    })
    .catch((err) => {
      if (err.name !== "AbortError") onError(err);
    });

  return controller;
}

// ========== 健康数据 API ==========

export interface DailyStats {
  date: string;
  steps: number;
  active_calories: number;
  total_calories_burned: number;
  diet_calories: number;
  net_calories: number;
  sleep_hours: number;
  weight_kg: number | null;
}

export interface DashboardData {
  today: DailyStats;
  week_summary: DailyStats[];
  weight_trend: Array<{ date: string; weight_kg: number }>;
  calorie_balance: {
    labels: string[];
    burned: number[];
    consumed: number[];
    net: number[];
  };
  charts: ChartData[];
}

export interface ChartData {
  chart_type: string;
  title: string;
  labels: string[];
  datasets: Array<{
    label: string;
    data: number[];
    backgroundColor?: string | string[];
    borderColor?: string;
    borderRadius?: number;
    fill?: boolean;
    tension?: number;
  }>;
  options?: Record<string, unknown>;
}

export async function getDashboard(userId: string = "default"): Promise<DashboardData> {
  return request<DashboardData>(`/health/dashboard?user_id=${userId}`);
}

export async function getDailyStats(userId: string = "default", date?: string): Promise<DailyStats> {
  const params = new URLSearchParams({ user_id: userId });
  if (date) params.append("date", date);
  return request<DailyStats>(`/health/daily?${params}`);
}

export async function getWeekSummary(userId: string = "default"): Promise<DailyStats[]> {
  return request<DailyStats[]>(`/health/week?user_id=${userId}`);
}

export async function getUsers(): Promise<Array<{ user_id: string; display_name: string }>> {
  return request("/health/users");
}

// ========== 饮食 API ==========

export interface DietEntry {
  date?: string;
  meal_type: "breakfast" | "lunch" | "dinner" | "snack";
  food_name: string;
  portion?: string;
  calories_kcal: number;
  protein_g?: number;
  carbs_g?: number;
  fat_g?: number;
}

export async function addDietEntry(entry: DietEntry) {
  return request("/health/diet", {
    method: "POST",
    body: JSON.stringify({ ...entry, date: entry.date || today() }),
  });
}

export async function getTodayDiet() {
  return request("/health/diet");
}

// ========== Heatmap ==========

export interface HeatmapEntry {
  date: string;
  score: number;
  steps: boolean;
  heart_rate: boolean;
  sleep: boolean;
  energy: boolean;
  spo2: boolean;
  workouts: boolean;
}

export interface HeatmapData {
  data: HeatmapEntry[];
  max_score: number;
}

export async function getHeatmap(userId: string = "default", days: number = 365, signal?: AbortSignal): Promise<HeatmapData> {
  const params = new URLSearchParams({ user_id: userId, days: String(days) });
  return request<HeatmapData>(`/health/heatmap?${params}`, { signal });
}

// ========== Helpers ==========

function today(): string {
  return new Date().toISOString().slice(0, 10);
}
