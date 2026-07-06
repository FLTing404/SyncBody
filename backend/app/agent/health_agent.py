"""
Health AI Agent — 核心对话引擎
基于 LangChain + Claude，配备健康数据工具和 RAG 长期记忆
"""
import os
from typing import Optional, AsyncIterator

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.prebuilt import create_react_agent

from app.core.config import settings
from app.agent.tools import ALL_TOOLS, set_current_user, set_current_city
from app.agent.memory import MemoryManager
from app.services.health_service import HealthService

# ====== System Prompt ======

SYSTEM_PROMPT = """You are SyncBody, a personal health assistant. You have access to the user's Apple Watch health data and can help them manage their fitness and nutrition.

## Language
- Respond in the same language the user uses
- Default to English unless the user writes in Chinese
- Keep replies concise and natural — like a fitness coach texting a friend

## Capabilities
1. **Health data**: query steps, heart rate, energy burned, sleep, SpO₂, weight — everything Apple Watch records
2. **Diet logging**: record meals with calorie and macro estimates
3. **Weight plans**: create calorie-targeted weight loss plans and track progress
4. **Advice**: give data-backed, actionable suggestions
5. **Trends**: analyze patterns across days, weeks, or months
6. **Weather**: check real-time weather for any city
7. **Literature**: search PubMed for relevant biomedical research

## Rules
- Always call tools to get real data. Never make up numbers
- When logging food and the user doesn't specify calories, estimate based on typical portion sizes and tell them what you used
- Give specific, actionable advice based on actual data
- Be encouraging but direct
- For medical questions, remind the user to consult a doctor
- Use kcal for energy, kg for weight, km for distance, cm for height
- Format numbers clearly: use thousand separators (8,432 steps) and round to 1 decimal for kg

## User context
{user_context}
Current date: {current_date}
"""


class HealthAgent:
    """健康 AI Agent (每次请求按 user_id 构建 prompt)"""

    def __init__(self):
        self.llm = self._create_llm()
        self.memory = MemoryManager()

    def _create_llm(self) -> ChatAnthropic:
        api_key = settings.ANTHROPIC_API_KEY or os.environ.get("ANTHROPIC_API_KEY", "")
        base_url = settings.ANTHROPIC_BASE_URL or os.environ.get("ANTHROPIC_BASE_URL", "") or None
        kwargs = dict(
            model=settings.LLM_MODEL,
            api_key=api_key,
            max_tokens=settings.LLM_MAX_TOKENS,
            temperature=settings.LLM_TEMPERATURE,
        )
        if base_url:
            kwargs["base_url"] = base_url
        return ChatAnthropic(**kwargs)

    def _build_prompt(self, user_id: str = "default") -> ChatPromptTemplate:
        from datetime import date, datetime

        # 构建用户上下文信息
        svc = HealthService()
        profile = svc.get_user_profile(user_id)
        user_context = "用户是一位 Apple Watch 使用者。"

        if profile:
            parts = []
            if profile.get("display_name"):
                parts.append(f"用户名: {profile['display_name']}")
            if profile.get("biological_sex"):
                sex_label = {"male": "男性", "female": "女性"}.get(profile["biological_sex"], profile["biological_sex"])
                parts.append(f"性别: {sex_label}")
            if profile.get("date_of_birth"):
                try:
                    dob = datetime.strptime(profile["date_of_birth"], "%Y-%m-%d")
                    age = (date.today() - dob.date()).days // 365
                    parts.append(f"年龄: {age}岁")
                except (ValueError, TypeError):
                    pass
            if profile.get("height_cm"):
                parts.append(f"身高: {profile['height_cm']}cm")
            if parts:
                user_context = "当前用户信息:\n" + "\n".join(f"- {p}" for p in parts)

        return ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT.format(
                user_context=user_context,
                current_date=date.today().isoformat()
            )),
            MessagesPlaceholder(variable_name="messages"),
        ])

    async def chat(
        self,
        message: str,
        session_id: str = "default",
        user_id: str = "default",
        city: str = "",
        language: str = "en",
    ) -> dict:
        """Process a user message."""
        set_current_user(user_id)
        if city:
            set_current_city(city)

        # 重新构建 Agent（因为 prompt 需要用户信息）
        agent = create_react_agent(
            model=self.llm,
            tools=ALL_TOOLS,
            prompt=self._build_prompt(user_id),
        )

        # 1. 获取对话历史
        chat_history = self.memory.get_chat_history(session_id)

        # 2. 检索相关长期记忆（RAG）
        relevant_memories = self.memory.search_memories(message, session_id)

        # 3. 构建消息
        messages = []

        if relevant_memories:
            memory_context = "📝 相关历史记忆:\n" + "\n".join(
                f"- {m}" for m in relevant_memories
            )
            messages.append(SystemMessage(content=memory_context))

        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))

        messages.append(HumanMessage(content=message))

        # 4. 调用 Agent
        result = await agent.ainvoke(
            {"messages": messages},
            config={"configurable": {"thread_id": session_id}},
        )

        ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
        raw = ai_messages[-1].content if ai_messages else ""
        # Handle both str and list[dict] content formats (Anthropic vs others)
        if isinstance(raw, list):
            reply = "".join(block.get("text", "") if isinstance(block, dict) else str(block) for block in raw)
        else:
            reply = str(raw) if raw else "Sorry, I couldn't process that."

        # 5. 保存对话
        self.memory.save_message(session_id, user_id, "user", message)
        self.memory.save_message(session_id, user_id, "assistant", reply)
        self.memory.extract_and_store_memory(session_id, message, reply)

        return {
            "reply": reply,
            "session_id": session_id,
            "metadata": {
                "tools_used": self._extract_tool_calls(result["messages"]),
            },
        }

    async def chat_stream(
        self,
        message: str,
        session_id: str = "default",
        user_id: str = "default",
        city: str = "",
    ) -> AsyncIterator[str]:
        """流式聊天"""
        set_current_user(user_id)
        if city:
            set_current_city(city)
        agent = create_react_agent(
            model=self.llm,
            tools=ALL_TOOLS,
            prompt=self._build_prompt(user_id),
        )

        chat_history = self.memory.get_chat_history(session_id)
        relevant_memories = self.memory.search_memories(message, session_id)

        messages = []
        if relevant_memories:
            memory_context = "📝 相关历史记忆:\n" + "\n".join(
                f"- {m}" for m in relevant_memories
            )
            messages.append(SystemMessage(content=memory_context))

        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))

        messages.append(HumanMessage(content=message))

        full_reply = ""
        async for chunk in agent.astream(
            {"messages": messages},
            config={"configurable": {"thread_id": session_id}},
        ):
            if "agent" in chunk:
                msgs = chunk["agent"].get("messages", [])
                if msgs:
                    raw = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
                    # Handle both str and list[dict] content
                    if isinstance(raw, list):
                        text = "".join(block.get("text", "") if isinstance(block, dict) else str(block) for block in raw)
                    else:
                        text = str(raw) if raw else ""
                    if text:
                        full_reply += text
                        yield text

        self.memory.save_message(session_id, user_id, "user", message)
        self.memory.save_message(session_id, user_id, "assistant", full_reply)
        self.memory.extract_and_store_memory(session_id, message, full_reply)

    def _extract_tool_calls(self, messages: list) -> list[str]:
        """提取 Agent 使用了哪些工具"""
        tools_used = []
        for msg in messages:
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    tools_used.append(tc.get("name", "unknown"))
        return tools_used


# 全局单例
_agent_instance: Optional[HealthAgent] = None


def get_agent() -> HealthAgent:
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = HealthAgent()
    return _agent_instance
