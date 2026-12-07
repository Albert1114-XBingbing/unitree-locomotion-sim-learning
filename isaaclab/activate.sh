#!/usr/bin/env bash
# ==============================================================================
# Isaac Lab 环境激活脚本  (Isaac Sim 6.2 + Isaac Lab 3.0, Python 3.12)
#
# 用法:
#   source activate.sh
#
# 激活后可用:
#   isaaclab --help              # Isaac Lab 官方 CLI (uv run isaaclab)
#   python scripts/...           # 直接用 venv 里的 Python
#   uv run <cmd>                 # 走 uv 管理
# ==============================================================================

# ---- 本文件所在目录（工作区根） ----
_WORKSPACE="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
export ISAACLAB_WORKSPACE="$_WORKSPACE"
export ISAACLAB_PATH="$_WORKSPACE/isaaclab"

# ---- uv（用户级安装，无需 sudo） ----
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
esac

# ---- 把 uv / pip / 临时目录都约束在工作区内，避免污染或写满 /tmp ----
# （uv 的 Python 和缓存当初就装在工区里，这里保持一致才能复用）
export UV_CACHE_DIR="$_WORKSPACE/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$_WORKSPACE/.python"
export TMPDIR="$_WORKSPACE/.tmp"
mkdir -p "$UV_CACHE_DIR" "$TMPDIR"

# ---- 激活虚拟环境 ----
if [ -f "$ISAACLAB_PATH/.venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source "$ISAACLAB_PATH/.venv/bin/activate"
else
    echo "[activate.sh] 未找到 $ISAACLAB_PATH/.venv ，请先运行 ./install.sh" >&2
fi

# ---- Isaac Sim 运行所需 ----
# 无界面（headless）运行时的 EULA 自动接受，避免卡在交互确认
export OMNI_KIT_ACCEPT_EULA="${OMNI_KIT_ACCEPT_EULA:-YES}"

# 本机是 Intel 核显 + RTX 5060 的混合显卡笔记本。
# 这两个变量强制 Isaac Sim 使用独显做 GL/Vulkan 渲染，避免绑到 Intel 核显。
export __NV_PRIME_RENDER_OFFLOAD="${__NV_PRIME_RENDER_OFFLOAD:-1}"
export __GLX_VENDOR_LIBRARY_NAME="${__GLX_VENDOR_LIBRARY_NAME:-nvidia}"
export __VK_LAYER_NV_optimus="${__VK_LAYER_NV_optimus:-NVIDIA_only}"

# ---- 便捷别名 ----
alias isaaclab='uv run --directory "$ISAACLAB_PATH" isaaclab'
alias isaaclab-python='python'

echo "[Isaac Lab] 已激活: $(python -V 2>&1) @ $ISAACLAB_PATH"
echo "[Isaac Lab] 试跑无界面仿真: python \"$ISAACLAB_WORKSPACE/scripts/test_sim.py\""
echo "[Isaac Lab] 开窗口可视化:  python \"$ISAACLAB_WORKSPACE/scripts/test_sim.py\" --visualizer kit"
