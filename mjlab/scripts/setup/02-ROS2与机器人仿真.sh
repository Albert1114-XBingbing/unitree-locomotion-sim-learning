#!/usr/bin/env bash
# ============================================================
# 02-ROS2与机器人仿真.sh
# 适用: Ubuntu 22.04 LTS (jammy)
# 内容: 清华 ROS2 源 -> ROS2 Humble Desktop -> Gazebo Classic 11
#       -> Nav2 / SLAM / xacro 等常用功能包 -> rosdep 清华源
#       -> .bashrc 环境变量 -> dialout 串口权限
# 用法:
#   ./02-ROS2与机器人仿真.sh                # 只装 ROS2 + Gazebo
#   ./02-ROS2与机器人仿真.sh --with-docker  # additionally Docker
#   ./02-ROS2与机器人仿真.sh --with-vscode  # additionally VS Code 扩展
# 备注: 本机实测 packages.ros.org 与 raw.githubusercontent.com 不可达，
#       因此全部走清华镜像，并用 [trusted=yes] 绕过无法下载官方 GPG 密钥
# ============================================================
set -uo pipefail

WITH_DOCKER=0
WITH_VSCODE=0
for arg in "$@"; do
  case "$arg" in
    --with-docker) WITH_DOCKER=1 ;;
    --with-vscode) WITH_VSCODE=1 ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "未知参数: $arg"; exit 1 ;;
  esac
done

SUDO=""
[ "$(id -u)" -ne 0 ] && SUDO="sudo"
RUNAS=""
if [ "$(id -u)" -eq 0 ] && [ -n "${SUDO_USER:-}" ]; then RUNAS="sudo -u $SUDO_USER -H"; fi

FAILED=()
log()  { printf "\n\033[1;36m==> %s\033[0m\n" "$*"; }
ok()   { printf "\033[1;32m[OK] %s\033[0m\n" "$*"; }
warn() { printf "\033[1;33m[跳过] %s\033[0m\n" "$*"; }

install() {
  local name="$1"; shift
  log "安装：$name"
  if $SUDO apt-get install -y "$@"; then ok "$name"
  else warn "$name 失败，已记录"; FAILED+=("$name"); fi
}

# ---------- 0. 预检 ----------
log "0/8 环境预检"
grep -q 'jammy' /etc/os-release || { echo "此脚本只针对 Ubuntu 22.04 jammy，已退出"; exit 1; }
FREE_G=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')
echo "根分区可用空间: ${FREE_G}G"
if [ "${FREE_G:-0}" -lt 8 ]; then echo "可用空间不足 8G，先清理再运行"; exit 1; fi

log "0/8 检查镜像可达性"
if ! curl -sf -o /dev/null --max-time 10 https://mirrors.tuna.tsinghua.edu.cn/ros2/ubuntu/dists/jammy/InRelease; then
  echo "清华 ROS2 镜像不可达，检查网络后重试"; exit 1
fi
ok "清华 ROS2 镜像可达"

$SUDO apt-get update || { echo "apt update 失败"; exit 1; }
install "基础依赖" curl gnupg lsb-release ca-certificates apt-transport-https

# ---------- 1. 添加清华 ROS2 源 ----------
log "1/8 添加清华 ROS2 软件源"
echo "deb [trusted=yes arch=amd64] https://mirrors.tuna.tsinghua.edu.cn/ros2/ubuntu jammy main" \
  | $SUDO tee /etc/apt/sources.list.d/ros2-tuna.list >/dev/null
$SUDO apt-get update || { echo "添加 ROS 源后 apt update 失败"; exit 1; }
ok "ros2-tuna.list 已写入"

# ---------- 2. Gazebo Classic 11（来自 Ubuntu 源） ----------
install "Gazebo Classic 11" gazebo

# ---------- 3. ROS2 Humble 桌面版 ----------
install "ROS2 Humble Desktop" ros-humble-desktop

# ---------- 4. 仿真/导航常用功能包 ----------
install "常用功能包" \
  ros-humble-gazebo-ros-pkgs \
  ros-humble-xacro ros-humble-urdf \
  ros-humble-joint-state-publisher ros-humble-robot-state-publisher \
  ros-humble-teleop-twist-keyboard \
  ros-humble-navigation2 ros-humble-nav2-bringup \
  ros-humble-slam-toolbox ros-humble-robot-localization

# ---------- 5. ROS 开发工具 ----------
install "ROS 开发工具" python3-colcon-common-extensions python3-vcstool python3-rosdep
install "机器人开发库" \
  libeigen3-dev libboost-all-dev libyaml-cpp-dev \
  libopencv-dev python3-opencv liburdfdom-tools
install "串口调试" minicom cutecom

# ---------- 6. rosdep 走清华源（避开 raw.githubusercontent） ----------
log "6/8 配置 rosdep 清华源"
$SUDO mkdir -p /etc/ros/rosdep/sources.list.d
$SUDO tee /etc/ros/rosdep/sources.list.d/20-default.list >/dev/null <<'EOF'
# os-specific listings first
yaml https://mirrors.tuna.tsinghua.edu.cn/rosdistro/rosdep/osx-homebrew.yaml osx

# generic
yaml https://mirrors.tuna.tsinghua.edu.cn/rosdistro/rosdep/base.yaml
yaml https://mirrors.tuna.tsinghua.edu.cn/rosdistro/rosdep/python.yaml
yaml https://mirrors.tuna.tsinghua.edu.cn/rosdistro/rosdep/ruby.yaml
gbpdistro https://mirrors.tuna.tsinghua.edu.cn/rosdistro/releases/fuerte.yaml fuerte
EOF
ok "20-default.list 已写入（清华 rosdistro）"

export ROSDISTRO_INDEX_URL=https://mirrors.tuna.tsinghua.edu.cn/rosdistro/index-v4.yaml
if [ -f /opt/ros/humble/setup.bash ]; then
  # shellcheck disable=SC1091
  source /opt/ros/humble/setup.bash
  log "执行 rosdep update（走清华索引，可能需要 1-2 分钟）"
  if $RUNAS rosdep update --rosdistro humble; then ok "rosdep 初始化完成"
  else warn "rosdep update 失败，可稍后手动执行: export ROSDISTRO_INDEX_URL=https://mirrors.tuna.tsinghua.edu.cn/rosdistro/index-v4.yaml && rosdep update"
  fi
else
  warn "未找到 /opt/ros/humble/setup.bash，ROS2 可能没装成功，跳过 rosdep"
fi

# ---------- 7. 写入 ~/.bashrc ----------
log "7/8 配置 shell 环境"
BASHRC="$HOME/.bashrc"
if [ -f "$BASHRC" ] && grep -q 'ROS2 humble' "$BASHRC"; then
  ok ".bashrc 已包含 ROS2 配置，跳过"
else
  cat >> "$BASHRC" <<'EOF'

# >>> ROS2 humble (由 02 脚本添加) >>>
source /opt/ros/humble/setup.bash
export ROSDISTRO_INDEX_URL=https://mirrors.tuna.tsinghua.edu.cn/rosdistro/index-v4.yaml
# 用独显跑仿真: prime-gazebo 或 prime-rviz
alias prime-gazebo='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia gazebo'
alias prime-rviz='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia rviz2'
# <<< ROS2 humble <<<
EOF
  ok ".bashrc 已追加 ROS2 环境（含独显别名 prime-gazebo / prime-rviz）"
fi

# ---------- 8. 串口权限 ----------
log "8/8 串口权限"
TARGET_USER="${SUDO_USER:-$USER}"
if id -nG "$TARGET_USER" 2>/dev/null | grep -qw dialout; then
  ok "$TARGET_USER 已在 dialout 组"
else
  $SUDO usermod -aG dialout "$TARGET_USER" && ok "$TARGET_USER 已加入 dialout（需重新登录生效）"
fi

# ---------- 可选：Docker ----------
if [ "$WITH_DOCKER" -eq 1 ]; then
  install "Docker" docker.io docker-compose-v2
  $SUDO usermod -aG docker "$TARGET_USER" 2>/dev/null && ok "已加入 docker 组（重新登录生效）"
  warn "国内拉 docker 镜像需要配置 registry 镜像，见脚本末尾提示"
fi

# ---------- 可选：VS Code 扩展 ----------
if [ "$WITH_VSCODE" -eq 1 ]; then
  if command -v code >/dev/null 2>&1; then
    log "安装 VS Code 扩展"
    for ext in ms-python.python ms-vscode.cpptools ms-iot.vscode-ros twxs.cmake; do
      code --install-extension "$ext" --force >/dev/null 2>&1 && ok "$ext" || warn "$ext 安装失败"
    done
  else
    warn "未检测到 code 命令，跳过 VS Code 扩展"
  fi
fi

# ---------- 冒烟测试 ----------
log "冒烟测试"
if [ -f /opt/ros/humble/setup.bash ]; then
  # shellcheck disable=SC1091
  source /opt/ros/humble/setup.bash
  PKG_N=$(ros2 pkg list 2>/dev/null | wc -l)
  echo "ros2 pkg 数量: $PKG_N"
  [ "$PKG_N" -gt 50 ] && ok "ROS2 可正常使用" || warn "ROS2 包数量异常，检查安装"
  gazebo --version 2>/dev/null | head -1 || warn "gazebo 版本获取失败"
  command -v colcon >/dev/null && ok "colcon 可用"
fi

printf "\n\033[1;36m================ 汇总 ================\033[0m\n"
if [ ${#FAILED[@]} -eq 0 ]; then ok "全部安装成功"; else warn "失败分组：${FAILED[*]}"; fi

cat <<'EOF'

验证方法（新开一个终端）：
  source /opt/ros/humble/setup.bash
  ros2 pkg list | wc -l
  gazebo &                 # 能开 3D 窗口
  rviz2                    # 能开 RViz
  ros2 run demo_nodes_cpp talker
  ros2 run demo_nodes_py listener
  ros2 launch gazebo_ros gazebo.launch.py

建工作空间：
  mkdir -p ~/ros2_ws/src && cd ~/ros2_ws
  colcon build --symlink-install
  source install/setup.bash

国内 docker 镜像：
  拉不动镜像时，编辑 /etc/docker/daemon.json 加 registry-mirrors
  （镜像地址经常失效，建议用时再查可用的；或用阿里云个人加速器地址）
  改完 sudo systemctl restart docker

提示：
  - 用独显跑仿真：prime-gazebo / prime-rviz（已在 .bashrc 里定义别名）
  - 跑大场景前关掉 Chrome，16G 内存 + Gazebo 容易吃紧
EOF
