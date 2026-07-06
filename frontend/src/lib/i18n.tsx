"use client";

import { createContext, useContext, useState, useCallback, type ReactNode } from "react";

export type Lang = "en" | "zh";

const t = {
  en: {
    appName: "SyncBody",
    chat: "Chat",
    data: "Data",
    city: "City",
    placeholder: "Message...",
    welcome: `I'm your health assistant. I can check your Apple Watch data, log meals, create weight plans, look up weather, and search medical literature.

Try asking:
- How many steps today?
- How's my sleep this week?
- Help me reach 55 kg
- Weather in London
- Studies on HIIT and fat loss`,
    send: "Send",
    suggestions: ["Today's stats", "This week", "Log a meal", "Weather"],
    stats: "Stats",
    steps: "Steps",
    activeEnergy: "Active Energy",
    dietIntake: "Diet",
    netCalories: "Net",
    sleep: "Sleep",
    weight: "Weight",
    goal: "Goal",
    stepsGoal: "10,000 steps",
    energyGoal: "500 kcal",
    dietGoal: "2,000 kcal",
    sleepGoal: "8 hr",
    loading: "Loading...",
    loadError: "Failed to load",
    retry: "Retry",
    noData: "No data",
    noWeightData: "No weight data yet",
  },
  zh: {
    appName: "SyncBody",
    chat: "对话",
    data: "数据",
    city: "城市",
    placeholder: "发消息...",
    welcome: `我是你的健康助手，可以帮你查 Apple Watch 数据、记录饮食、制定减重计划，也可以查天气和医学文献。

试试问：
- 今天走了多少步
- 这周睡眠怎么样
- 帮我减到55公斤
- 北京天气
- HIIT 减脂有没有文献`,
    send: "发送",
    suggestions: ["今天的数据", "这周怎么样", "记录饮食", "天气"],
    stats: "数据",
    steps: "步数",
    activeEnergy: "活动消耗",
    dietIntake: "饮食摄入",
    netCalories: "净热量",
    sleep: "睡眠",
    weight: "体重",
    goal: "目标",
    stepsGoal: "10,000步",
    energyGoal: "500 kcal",
    dietGoal: "2,000 kcal",
    sleepGoal: "8小时",
    loading: "加载中...",
    loadError: "加载失败",
    retry: "重试",
    noData: "暂无数据",
    noWeightData: "暂无体重数据",
  },
};

type T = typeof t.en;
type Translations = Record<Lang, T>;

const translations: Translations = t;

interface I18nContextValue {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: T;
}

const I18nContext = createContext<I18nContextValue>({
  lang: "en",
  setLang: () => {},
  t: translations.en,
});

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>("en");
  return (
    <I18nContext.Provider value={{ lang, setLang, t: translations[lang] }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useT() {
  return useContext(I18nContext);
}
