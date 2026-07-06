"use client";

import { useState, useRef, useEffect, KeyboardEvent } from "react";

interface ChatInputProps {
  onSend: (msg: string) => void;
  disabled?: boolean;
  placeholder?: string;
}

export default function ChatInput({ onSend, disabled, placeholder = "Message..." }: ChatInputProps) {
  const [input, setInput] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 100) + "px";
  }, [input]);

  const send = () => {
    const t = input.trim();
    if (!t || disabled) return;
    onSend(t);
    setInput("");
  };

  const key = (e: KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
  };

  return (
    <div className="flex items-end gap-2 px-2 py-2 rounded-[22px]" style={{
      background: "var(--bg-card)",
      boxShadow: "0 1px 4px rgba(0,0,0,0.04), 0 0 0 0.5px var(--separator)",
    }}>
      <textarea
        ref={ref}
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={key}
        disabled={disabled}
        rows={1}
        placeholder={placeholder}
        className="flex-1 resize-none bg-transparent text-[15px] outline-none px-2 py-1.5 placeholder:text-[#aeaeb2]"
        style={{ color: "var(--text-primary)", maxHeight: 100 }}
      />
      <button
        onClick={send}
        disabled={disabled || !input.trim()}
        className="flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center transition-opacity"
        style={{
          background: input.trim() ? "var(--fill-blue)" : "var(--separator)",
          opacity: input.trim() ? 1 : 0.4,
        }}
      >
        <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
          <path d="M1 6h8M6 2l4 4-4 4" stroke="#fff" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
        </svg>
      </button>
    </div>
  );
}
