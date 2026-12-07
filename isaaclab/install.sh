#!/usr/bin/env bash
# ==============================================================================
# Isaac Lab 一键安装脚本（无需 sudo）
#
#   组件：Isaac Sim 6.2.0.0 + Isaac Lab 3.0.0 + Python 3.12
#   平台：Ubuntu 22.04 x86_64，NVIDIA 驱动 >= 580（RTX 50 系需较新驱动）
#
# 用法：
#   chmod +x install.sh && ./install.sh
#
# 说明：本机没有 sudo 权限，因此不使用 apt / conda。
#       Python 3.12 与所有依赖用 uv 安装在本目录内（不污染系统）。
# ==============================================================================
set -euo pipefail

WORKSPACE="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
ISAACLAB="$WORKSPACE/isaaclab"
REPO_TAG="v3.0.0"
REPO_URL="https://github.com/isaac-sim/IsaacLab.git"
PY_VER="3.12"

# ---- uv / 缓存目录都放在工作区内 ----
export PATH="$HOME/.local/bin:$PATH"
export UV_CACHE_DIR="$WORKSPACE/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$WORKSPACE/.python"
export TMPDIR="$WORKSPACE/.tmp"
mkdir -p "$UV_CACHE_DIR" "$TMPDIR" "$WORKSPACE/logs"

step() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }

# ------------------------------------------------------------------ 0. 前置检查
step "检查前置条件"
if ! command -v nvidia-smi >/dev/null 2>&1; then
    echo "[错误] 找不到 nvidia-smi，请先安装 NVIDIA 驱动。" >&2
    exit 1
fi
if nvidia-smi >/dev/null 2>&1; then
    nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
else
    echo "[警告] nvidia-smi 执行失败：当前 shell 可能运行在隔离的 /dev 命名空间中。"
    echo "       驱动本身若正常，请在普通终端中确认。"
fi

# ------------------------------------------------------------------ 1. 安装 uv
if ! command -v uv >/dev/null 2>&1; then
    step "安装 uv（用户级，无需 sudo）"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
else
    step "uv 已存在：$(uv --version)"
fi

# ------------------------------------------------------------------ 2. Python 3.12
step "安装 Python $PY_VER（uv 托管，装在工作区内）"
uv python install "$PY_VER"

# ------------------------------------------------------------------ 3. 克隆仓库
if [ -d "$ISAACLAB/.git" ]; then
    step "Isaac Lab 仓库已存在，跳过克隆（$ISAACLAB）"
else
    step "克隆 Isaac Lab $REPO_TAG"
    git clone --depth 1 --branch "$REPO_TAG" --recurse-submodules \
        --shallow-submodules "$REPO_URL" "$ISAACLAB"
fi

# ------------------------------------------------------------------ 4. 安装依赖
# isaacsim  : Isaac Sim 6.2 运行时（约 20+ GB）
# rsl-rl    : Isaac Lab 默认 RL 框架（绝大多数官方任务用它）
# sb3/skrl  : 另外两套常用 RL 框架（不需要可去掉）
step "安装 Isaac Sim 6.2 + Isaac Lab 依赖（下载量很大，请耐心等待）"
cd "$ISAACLAB"
uv sync --locked \
    --extra isaacsim \
    --extra rsl-rl \
    --extra sb3 \
    --extra skrl 2>&1 | tee "$WORKSPACE/logs/uv-sync.log"

# ------------------------------------------------------------------ 5. 收尾
step "安装完成"
echo "  Python : $("$ISAACLAB/.venv/bin/python" -V 2>&1)"
echo
echo "下一步："
echo "  source \"$WORKSPACE/activate.sh\""
echo "  python \"$WORKSPACE/scripts/test_sim.py\""
