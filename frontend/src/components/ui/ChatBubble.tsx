"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface ChatBubbleProps {
  role: "user" | "assistant" | "system";
  content: string;
  timestamp?: string;
}

export function ChatBubble({ role, content, timestamp }: ChatBubbleProps) {
  if (role === "system") {
    return (
      <div className="flex justify-center my-3">
        <span className="text-[11px] px-3 py-0.5 rounded-full" style={{
          background: "rgba(0,0,0,0.04)", color: "var(--text-tertiary)"
        }}>
          {content}
        </span>
      </div>
    );
  }

  const isUser = role === "user";

  return (
    <div className={`flex gap-2 my-1.5 animate-fade-in ${isUser ? "flex-row-reverse" : ""}`}>
      {/* Bubble */}
      <div
        className={`max-w-[78%] px-3.5 py-2 text-[15px] leading-relaxed ${isUser ? "rounded-[18px] rounded-tr-[6px]" : "rounded-[18px] rounded-tl-[6px]"}`}
        style={isUser ? {
          background: "var(--fill-blue)",
          color: "#fff",
        } : {
          background: "var(--bg-card)",
          color: "var(--text-primary)",
          boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)",
        }}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{content}</p>
        ) : (
          <div className="chat-message prose-sm max-w-none">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  );
}

export function TypingIndicator() {
  return (
    <div className="flex gap-2 my-1.5">
      <div className="px-4 py-2.5 rounded-[18px] rounded-tl-[6px] flex items-center gap-1" style={{
        background: "var(--bg-card)", boxShadow: "0 0.5px 2px rgba(0,0,0,0.04)"
      }}>
        <span className="typing-dot" />
        <span className="typing-dot" />
        <span className="typing-dot" />
      </div>
    </div>
  );
}
