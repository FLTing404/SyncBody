"""
记忆管理器 — 短期对话历史 + ChromaDB 长期向量记忆 (RAG)
"""
import json
import os
from datetime import datetime
from collections import defaultdict
from typing import Optional
from threading import Lock

from app.core.config import settings


class MemoryManager:
    """
    两层记忆架构:
    1. 短期记忆: 内存中的最近 N 轮对话
    2. 长期记忆: ChromaDB 向量存储 (RAG)
    """

    def __init__(self):
        self._short_term: dict[str, list[dict]] = defaultdict(list)
        self._lock = Lock()
        self._max_short_term = settings.AGENT_MEMORY_K * 2  # 用户+AI消息

        # 延迟初始化 ChromaDB
        self._chroma = None
        self._chroma_ready = False

    def _ensure_chroma(self):
        """延迟加载 ChromaDB（避免启动时无网络/无依赖crash）"""
        if self._chroma_ready:
            return

        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            chroma_dir = settings.CHROMA_DIR
            os.makedirs(chroma_dir, exist_ok=True)

            self._chroma = chromadb.PersistentClient(
                path=str(chroma_dir),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self._collection = self._chroma.get_or_create_collection(
                name="syncbody_memories",
                metadata={"hnsw:space": "cosine"},
            )
            self._chroma_ready = True
        except ImportError:
            print("⚠️ ChromaDB 未安装，长期记忆功能暂不可用。pip install chromadb")
        except Exception as e:
            print(f"⚠️ ChromaDB 初始化失败: {e}")

    # ========== 短期记忆 ==========

    def get_chat_history(self, session_id: str) -> list[dict]:
        """获取会话的最近对话历史"""
        with self._lock:
            messages = self._short_term.get(session_id, [])
            return messages[-self._max_short_term:]

    def save_message(self, session_id: str, user_id: str, role: str, content: str):
        """保存一条消息到短期记忆"""
        with self._lock:
            self._short_term[session_id].append({
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat(),
                "user_id": user_id,
            })
            # 限制长度
            if len(self._short_term[session_id]) > self._max_short_term * 2:
                self._short_term[session_id] = self._short_term[session_id][-self._max_short_term:]

    # ========== 长期记忆 (ChromaDB RAG) ==========

    def search_memories(self, query: str, session_id: str, top_k: int = None) -> list[str]:
        """
        在长期记忆中检索与查询相关的内容
        用于 RAG：把过去的减肥计划、健康目标等信息注入当前对话
        """
        if top_k is None:
            top_k = settings.RAG_TOP_K

        self._ensure_chroma()
        if not self._chroma_ready:
            return []

        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=top_k,
                where={"session_id": session_id},
            )
            # results["documents"][0] 是文档列表
            documents = results.get("documents", [[]])[0]
            return documents
        except Exception as e:
            print(f"⚠️ RAG 检索失败: {e}")
            return []

    def extract_and_store_memory(self, session_id: str, user_msg: str, ai_reply: str):
        """
        将重要信息存入长期记忆。
        提取减肥目标、健康指标等关键信息，存入 ChromaDB。
        """
        self._ensure_chroma()
        if not self._chroma_ready:
            return

        # 简单的关键词触发记忆存储
        important_keywords = [
            "目标", "计划", "体重", "减肥", "减重", "饮食",
            "运动", "过敏", "疾病", "习惯", "目标体重",
            "睡眠", "心率", "血压", "健康",
        ]

        user_text = user_msg + " " + ai_reply

        if any(kw in user_text for kw in important_keywords):
            try:
                # 以天为粒度去重
                today = datetime.now().strftime("%Y-%m-%d")
                entry_id = f"{session_id}_{today}_{hash(user_msg) % 10000}"

                self._collection.upsert(
                    ids=[entry_id],
                    documents=[f"用户: {user_msg}\nAI: {ai_reply[:200]}"],
                    metadatas=[{
                        "session_id": session_id,
                        "date": today,
                        "type": "health_memory",
                    }],
                )
            except Exception as e:
                print(f"⚠️ 长期记忆存储失败: {e}")

    def get_all_memories(self, session_id: str) -> list[dict]:
        """获取某个会话的所有长期记忆"""
        self._ensure_chroma()
        if not self._chroma_ready:
            return []

        try:
            results = self._collection.get(
                where={"session_id": session_id},
            )
            items = []
            if results["ids"]:
                for i, doc_id in enumerate(results["ids"]):
                    items.append({
                        "id": doc_id,
                        "content": results["documents"][i] if results["documents"] else "",
                        "metadata": results["metadatas"][i] if results["metadatas"] else {},
                    })
            return items
        except Exception as e:
            print(f"⚠️ 获取记忆失败: {e}")
            return []

    def clear_session_memories(self, session_id: str):
        """清除某个会话的长期记忆"""
        self._ensure_chroma()
        if not self._chroma_ready:
            return
        try:
            self._collection.delete(where={"session_id": session_id})
        except Exception:
            pass
