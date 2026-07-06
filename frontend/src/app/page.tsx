"use client";

import { useState, useCallback, useEffect } from "react";
import ChatPanel from "@/components/chat/ChatPanel";
import DashboardPanel from "@/components/dashboard/DashboardPanel";
import { useT, type Lang } from "@/lib/i18n";

type Tab = "chat" | "dashboard";

interface UserInfo {
  user_id: string;
  display_name: string;
}

function TabBar({ tab, onChange, t }: { tab: Tab; onChange: (t: Tab) => void; t: { chat: string; data: string } }) {
  const items: { key: Tab; label: string }[] = [
    { key: "chat", label: t.chat },
    { key: "dashboard", label: t.data },
  ];
  return (
    <div className="flex gap-0 bg-black/[0.04] dark:bg-white/[0.08] rounded-[10px] p-[2px]">
      {items.map(({ key, label }) => (
        <button
          key={key}
          onClick={() => onChange(key)}
          className="px-5 py-1.5 text-[13px] font-medium rounded-[8px] transition-colors duration-150"
          style={{
            background: tab === key ? "var(--bg-card)" : "transparent",
            color: tab === key ? "var(--text-primary)" : "var(--text-secondary)",
            boxShadow: tab === key ? "0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)" : "none",
          }}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

export default function Home() {
  const { lang, setLang, t } = useT();
  const [tab, setTab] = useState<Tab>("chat");
  const [sessionId] = useState(() => `s_${Date.now()}`);
  const [sessionKey, setSessionKey] = useState(0);
  const [currentUser, setCurrentUser] = useState("flt");
  const [users, setUsers] = useState<UserInfo[]>([]);
  const [city, setCity] = useState("");

  useEffect(() => {
    fetch("/api/health/users")
      .then((r) => r.json())
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) {
          setUsers(data);
          if (!data.find((u: UserInfo) => u.user_id === currentUser)) {
            setCurrentUser(data[0].user_id);
          }
        }
      })
      .catch(() => {});
  }, []);

  const handleUserChange = (id: string) => {
    setCurrentUser(id);
    setSessionKey((k) => k + 1);
  };

  return (
    <div className="h-screen flex flex-col" style={{ background: "var(--bg-root)" }}>
      {/* Header */}
      <header
        className="flex-shrink-0 sticky top-0 z-10 px-5 py-3 flex items-center justify-between"
        style={{
          background: "var(--bg-glass)",
          backdropFilter: "blur(20px) saturate(180%)",
          WebkitBackdropFilter: "blur(20px) saturate(180%)",
          borderBottom: "0.5px solid var(--separator)",
        }}
      >
        <div className="flex items-center gap-4">
          <span className="text-[17px] font-semibold tracking-tight">{t.appName}</span>

          {users.length > 1 && (
            <select
              value={currentUser}
              onChange={(e) => handleUserChange(e.target.value)}
              className="text-[12px] bg-transparent border-0 outline-none cursor-pointer"
              style={{ color: "var(--fill-blue)" }}
            >
              {users.map((u) => (
                <option key={u.user_id} value={u.user_id}>{u.display_name || u.user_id}</option>
              ))}
            </select>
          )}
        </div>

        <div className="flex items-center gap-3">
          {/* Language switch */}
          <div className="flex rounded-[6px] overflow-hidden" style={{ background: "rgba(0,0,0,0.04)" }}>
            {(["en", "zh"] as Lang[]).map((l) => (
              <button
                key={l}
                onClick={() => setLang(l)}
                className="text-[11px] font-medium px-2 py-1 transition-colors"
                style={{
                  background: lang === l ? "var(--bg-card)" : "transparent",
                  color: lang === l ? "var(--text-primary)" : "var(--text-tertiary)",
                }}
              >
                {l === "en" ? "EN" : "中"}
              </button>
            ))}
          </div>

          {/* City */}
          <input
            type="text"
            placeholder={t.city}
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="w-[96px] text-[12px] bg-black/[0.03] dark:bg-white/[0.06] rounded-md px-2 py-1 outline-none transition-colors focus:bg-black/[0.06] dark:focus:bg-white/[0.10]"
            style={{ color: "var(--text-primary)", caretColor: "var(--fill-blue)" }}
          />

          <TabBar tab={tab} onChange={setTab} t={t} />
        </div>
      </header>

      {/* Content */}
      <main className="flex-1 overflow-hidden">
        {tab === "chat" ? (
          <ChatPanel
            key={`${sessionKey}-${currentUser}`}
            sessionId={`${currentUser}_${sessionId}`}
            userId={currentUser}
            city={city}
            onSessionClear={() => setSessionKey((k) => k + 1)}
          />
        ) : (
          <DashboardPanel userId={currentUser} />
        )}
      </main>
    </div>
  );
}
