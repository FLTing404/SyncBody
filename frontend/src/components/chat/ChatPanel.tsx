"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { ChatBubble, TypingIndicator } from "@/components/ui/ChatBubble";
import ChatInput from "@/components/ui/ChatInput";
import { streamMessage } from "@/lib/api";
import { useT } from "@/lib/i18n";
import type { ChatRequest } from "@/lib/api";

interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
}

interface Props {
  sessionId: string;
  userId?: string;
  city?: string;
  onSessionClear?: () => void;
}

export default function ChatPanel({ sessionId, userId = "default", city = "", onSessionClear }: Props) {
  const { t, lang } = useT();
  const [msgs, setMsgs] = useState<Message[]>([{ id: "w", role: "assistant", content: t.welcome }]);
  const [loading, setLoading] = useState(false);
  const [stream, setStream] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  // Update welcome message when language changes
  useEffect(() => {
    setMsgs((prev) => {
      if (prev.length === 1 && prev[0].id === "w") {
        return [{ id: "w", role: "assistant", content: t.welcome }];
      }
      return prev;
    });
  }, [lang, t.welcome]);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, stream]);

  const add = (role: Message["role"], text: string) =>
    setMsgs((p) => [...p, { id: `${Date.now()}-${Math.random()}`, role, content: text }]);

  const send = useCallback((text: string) => {
    add("user", text);
    setLoading(true);
    setStream("");

    const req: ChatRequest = { message: text, session_id: sessionId, user_id: userId, city: city || "", language: lang };
    let full = "";

    const ctrl = streamMessage(
      req,
      (chunk) => { full += chunk; setStream(full); },
      () => {
        if (full) add("assistant", full);
        setStream("");
        setLoading(false);
      },
      (err) => {
        add("assistant", `Error: ${err.message}`);
        setStream("");
        setLoading(false);
      },
    );

    setTimeout(() => {
      ctrl.abort();
      if (full) add("assistant", full);
      setStream("");
      setLoading(false);
    }, 60000);
  }, [sessionId, userId, city, lang]);

  return (
    <div className="flex flex-col h-full max-w-2xl mx-auto">
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-0.5">
        {msgs.map((m) => <ChatBubble key={m.id} role={m.role} content={m.content} />)}
        {stream && <ChatBubble role="assistant" content={stream} />}
        {loading && !stream && <TypingIndicator />}
        <div ref={bottom} />
      </div>

      <div className="px-4 pb-1.5 flex gap-1.5 flex-wrap justify-center">
        {t.suggestions.map((s) => (
          <button
            key={s}
            onClick={() => send(s)}
            disabled={loading}
            className="text-[12px] px-3 py-1 rounded-full border-0 transition-colors disabled:opacity-30"
            style={{ background: "var(--bg-card)", color: "var(--fill-blue)", boxShadow: "0 1px 2px rgba(0,0,0,0.03)" }}
          >
            {s}
          </button>
        ))}
      </div>

      <div className="px-3 pb-3">
        <ChatInput onSend={send} disabled={loading} placeholder={t.placeholder} />
      </div>
    </div>
  );
}
