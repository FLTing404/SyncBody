#!/bin/bash
# ===========================================
# SyncBody 一键初始化脚本
# ===========================================
set -e

echo "🚀 SyncBody 初始化开始..."
echo "================================"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# 1. 创建 .env 文件
if [ ! -f backend/.env ]; then
    echo "📝 创建 backend/.env 配置文件..."
    cp backend/.env.example backend/.env
    echo "   ⚠️  请编辑 backend/.env 填入你的 ANTHROPIC_API_KEY"
fi

# 2. 安装后端依赖
echo ""
echo "📦 安装 Python 后端依赖..."
cd backend
if command -v uv &> /dev/null; then
    uv pip install -r requirements.txt
elif command -v pip3 &> /dev/null; then
    pip3 install -r requirements.txt
else
    pip install -r requirements.txt
fi
cd "$PROJECT_DIR"

# 3. 初始化数据库
echo ""
echo "🗄️  初始化 SQLite 数据库..."
cd backend
python scripts/init_db.py --init
cd "$PROJECT_DIR"

# 4. 安装前端依赖
echo ""
echo "📦 安装前端依赖..."
cd frontend
npm install
cd "$PROJECT_DIR"

# 5. 完成
echo ""
echo "================================"
echo "✅ SyncBody 初始化完成！"
echo ""
echo "📋 下一步操作："
echo ""
echo "  1️⃣  导入 Apple Health 数据:"
echo "     将 iPhone 导出的 export.xml 放到 backend/data/raw/"
echo "     cd backend"
echo "     python scripts/applehealthdata.py data/raw/export.xml -o data/processed/health.csv"
echo "     python scripts/init_db.py --import-csv data/processed/health.csv --refresh"
echo ""
echo "  2️⃣  配置 API Key:"
echo "     编辑 backend/.env，填入 ANTHROPIC_API_KEY"
echo ""
echo "  3️⃣  启动开发服务器:"
echo "     bash scripts/dev.sh"
echo ""
echo "  4️⃣  打开浏览器访问 http://localhost:3000"
echo "================================"
