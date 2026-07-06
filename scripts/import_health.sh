#!/bin/bash
# ===========================================
# Apple Health 数据导入脚本（多用户支持）
# 用法:
#   bash scripts/import_health.sh                          # 自动扫描并导入所有用户
#   bash scripts/import_health.sh flt                      # 导入指定用户
#   bash scripts/import_health.sh apple_health_export new_user  # 从目录导入并注册
# ===========================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_DIR/backend"
RAW_DIR="$BACKEND_DIR/data/raw"
PROCESSED_DIR="$BACKEND_DIR/data/processed"

mkdir -p "$RAW_DIR" "$PROCESSED_DIR"

cd "$BACKEND_DIR"

# ---- 情况1: 指定了目录路径 ----
if [ $# -ge 2 ] && [ -d "$1" ]; then
    SRC_DIR="$1"
    USER_ID="$2"

    echo "📥 从 $SRC_DIR 导入用户 $USER_ID"
    mkdir -p "$RAW_DIR/$USER_ID"

    # 复制或链接数据
    if [ "$(dirname "$SRC_DIR")" != "$RAW_DIR" ]; then
        echo "   复制数据到 $RAW_DIR/$USER_ID/ ..."
        cp -r "$SRC_DIR"/* "$RAW_DIR/$USER_ID/"
    fi

    # 注册用户
    python scripts/init_db.py --register "$USER_ID" --xml-path "$RAW_DIR/$USER_ID"

    # 解析 XML
    echo "📊 Step 1/3: 解析 XML ..."
    python scripts/applehealthdata.py "$RAW_DIR/$USER_ID" \
        -o "$PROCESSED_DIR/${USER_ID}_health.csv" -f csv

    # 导入数据库
    echo "🗄️  Step 2/3: 导入 SQLite ..."
    python scripts/init_db.py --import-csv "$PROCESSED_DIR/${USER_ID}_health.csv" --user "$USER_ID"

    # 刷新汇总
    echo "📈 Step 3/3: 刷新每日汇总 ..."
    python scripts/init_db.py --refresh --user "$USER_ID"

    echo "✅ 用户 $USER_ID 数据导入完成"

# ---- 情况2: 指定了已存在的用户ID ----
elif [ $# -eq 1 ] && [ -d "$RAW_DIR/$1" ]; then
    USER_ID="$1"

    echo "📥 导入已有用户: $USER_ID"

    # 注册用户（如果未注册）
    python scripts/init_db.py --register "$USER_ID" --xml-path "$RAW_DIR/$USER_ID" 2>/dev/null || true

    # 检查是否已有 CSV
    CSV_FILE="$PROCESSED_DIR/${USER_ID}_health.csv"
    if [ ! -f "$CSV_FILE" ]; then
        echo "📊 Step 1/3: 解析 XML ..."
        python scripts/applehealthdata.py "$RAW_DIR/$USER_ID" \
            -o "$CSV_FILE" -f csv
    else
        echo "📊 Step 1/3: 使用已有 CSV ($CSV_FILE)"
    fi

    echo "🗄️  Step 2/3: 导入 SQLite ..."
    python scripts/init_db.py --init
    python scripts/init_db.py --import-csv "$CSV_FILE" --user "$USER_ID"

    echo "📈 Step 3/3: 刷新每日汇总 ..."
    python scripts/init_db.py --refresh --user "$USER_ID"

    echo "✅ 用户 $USER_ID 数据导入完成"

# ---- 情况3: 自动扫描 data/raw 目录 ----
else
    echo "🔍 扫描 $RAW_DIR 下的用户数据目录..."

    # 查找所有包含 export.xml 的目录
    FOUND=0
    for DIR in "$RAW_DIR"/*/; do
        if [ -f "$DIR/export.xml" ]; then
            USER_ID="$(basename "$DIR")"
            echo "   发现: $USER_ID"

            # 注册用户
            python scripts/init_db.py --register "$USER_ID" --xml-path "$DIR" 2>/dev/null || true

            CSV_FILE="$PROCESSED_DIR/${USER_ID}_health.csv"
            if [ ! -f "$CSV_FILE" ]; then
                echo "📊 解析 $USER_ID 的 XML ..."
                python scripts/applehealthdata.py "$DIR" -o "$CSV_FILE" -f csv
            fi

            echo "🗄️  导入 $USER_ID 的数据 ..."
            python scripts/init_db.py --init
            python scripts/init_db.py --import-csv "$CSV_FILE" --user "$USER_ID"

            echo "📈 刷新 $USER_ID 的汇总 ..."
            python scripts/init_db.py --refresh --user "$USER_ID"

            FOUND=$((FOUND + 1))
        fi
    done

    if [ "$FOUND" -eq 0 ]; then
        echo ""
        echo "❌ 未在 $RAW_DIR 下找到任何用户数据。"
        echo ""
        echo "请按以下步骤操作："
        echo "  1. 在 iPhone 上打开「健康」App"
        echo "  2. 点击右上角头像 → 选择「导出所有健康数据」"
        echo "  3. 将导出的 zip 解压到 backend/data/raw/<你的用户名>/"
        echo "  4. 确保该目录下包含 export.xml"
        echo ""
        echo "或者手动指定："
        echo "  bash scripts/import_health.sh /path/to/apple_health_export flt"
        exit 1
    fi

    echo ""
    echo "✅ 全部 $FOUND 个用户数据导入完成"
fi

echo ""
echo "🗄️  数据库位置: $BACKEND_DIR/data/sqlite/syncbody.db"
python scripts/init_db.py --list-users
