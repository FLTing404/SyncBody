"""
SyncBody Backend — FastAPI 主入口
健康 AI 助手后端服务
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.chat import router as chat_router
from app.api.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} 启动中...")
    print(f"   LLM 模型: {settings.LLM_MODEL}")
    print(f"   数据库: {settings.SQLITE_PATH}")
    print(f"   向量库: {settings.CHROMA_DIR}")

    # 确保数据目录存在
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings.SQLITE_DIR.mkdir(parents=True, exist_ok=True)
    settings.CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    yield

    # 关闭时
    print("👋 SyncBody 关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于 Apple Watch 数据的个人健康 AI 助手",
    lifespan=lifespan,
)

# CORS 跨域配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(chat_router)
app.include_router(health_router)


@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/healthz")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy"}
