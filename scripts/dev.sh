#!/bin/bash
# ===========================================
# SyncBody 开发模式启动脚本
# 同时运行前后端
# ===========================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "🔥 启动 SyncBody 开发环境..."
echo "================================"

# 清理函数
cleanup() {
    echo ""
    echo "🛑 正在关闭服务..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM

# 启动后端
echo "🔧 启动 FastAPI 后端 (port 8000)..."
cd "$PROJECT_DIR/backend"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# 启动前端
echo "🎨 启动 Next.js 前端 (port 3000)..."
cd "$PROJECT_DIR/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "================================"
echo "✅ 服务已启动："
echo "   📡 后端 API: http://localhost:8000"
echo "   📡 API 文档: http://localhost:8000/docs"
echo "   🖥️  前端页面: http://localhost:3000"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo "================================"

wait
