#!/usr/bin/env bash
# 在 ~/mjlab 下安装 Miniconda + Python 3.12 环境 + mjlab（全部走清华镜像）
set -uo pipefail
ROOT="$HOME/mjlab"
LOG="$ROOT/logs/setup_py312.log"
mkdir -p "$ROOT"/{envs,docs,data/motions,logs,scripts,tmp}
exec > >(tee -a "$LOG") 2>&1

echo "===== [1/5] 下载 Miniconda ($(date +%T)) ====="
cd "$ROOT/tmp" || exit 1
if [ ! -f Miniconda3-latest-Linux-x86_64.sh ]; then
  curl -fL --retry 3 -o Miniconda3-latest-Linux-x86_64.sh \
    https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-latest-Linux-x86_64.sh || exit 1
fi
ls -lh Miniconda3-latest-Linux-x86_64.sh

echo "===== [2/5] 安装 Miniconda 到 $ROOT/miniconda3 ====="
if [ ! -x "$ROOT/miniconda3/bin/conda" ]; then
  bash Miniconda3-latest-Linux-x86_64.sh -b -p "$ROOT/miniconda3" || exit 1
fi
cat > "$ROOT/miniconda3/.condarc" <<'EOF'
channels:
  - defaults
default_channels:
  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main
  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/r
channel_alias: https://mirrors.tuna.tsinghua.edu.cn/anaconda
show_channel_urls: true
default_threads: 8
EOF
"$ROOT/miniconda3/bin/conda" --version

echo "===== [3/5] 创建 Python 3.12 环境 ====="
if [ ! -x "$ROOT/envs/mjlab312/bin/python" ]; then
  "$ROOT/miniconda3/bin/conda" create -y -p "$ROOT/envs/mjlab312" python=3.12 || exit 1
fi
"$ROOT/envs/mjlab312/bin/python" -V

echo "===== [4/5] 升级 pip 并安装 mjlab ====="
PY="$ROOT/envs/mjlab312/bin/python"
"$PY" -m pip install -q --upgrade pip setuptools wheel \
  -i https://pypi.tuna.tsinghua.edu.cn/simple || exit 1
"$PY" -m pip install mjlab -i https://pypi.tuna.tsinghua.edu.cn/simple || exit 1

echo "===== [5/5] 校验 ====="
"$PY" - <<'PYEOF'
import importlib.metadata as md
for p in ["mjlab","mujoco","mujoco-warp","warp-lang","torch","rsl-rl-lib"]:
    try: print(f"{p:14s} {md.version(p)}")
    except Exception: print(f"{p:14s} MISSING")
import torch
print("python 3.12 env -> torch.cuda:", torch.cuda.is_available(),
      torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
print("arch_list:", torch.cuda.get_arch_list() if torch.cuda.is_available() else "n/a")
PYEOF
echo "===== DONE ($(date +%T)) ====="
