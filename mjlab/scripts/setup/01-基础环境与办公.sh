#!/usr/bin/env bash
# ============================================================
# 01-基础环境与办公.sh
# 适用: Ubuntu 22.04 LTS (jammy)
# 作用: 补齐基础开发工具 / Python 工具链 / 办公套件 / PDF 与媒体
#       打印 / exfat / SSH 服务 / swap / pip 国内镜像
# 用法: chmod +x 01-基础环境与办公.sh && ./01-基础环境与办公.sh
# 说明: 任一分组安装失败只跳过并记录，不会中断整体流程
# ============================================================
set -uo pipefail

SUDO=""
if [ "$(id -u)" -ne 0 ]; then SUDO="sudo"; fi

FAILED=()
log()  { printf "\n\033[1;36m==> %s\033[0m\n" "$*"; }
ok()   { printf "\033[1;32m[OK] %s\033[0m\n" "$*"; }
warn() { printf "\033[1;33m[跳过] %s\033[0m\n" "$*"; }

# install <分组名> <包列表...>
install() {
  local name="$1"; shift
  log "安装：$name"
  if $SUDO apt-get install -y "$@"; then
    ok "$name"
  else
    warn "$name 安装失败，已记录，可稍后手动重试"
    FAILED+=("$name")
  fi
}

# ---------- 0. 预检 ----------
if ! grep -q 'jammy' /etc/os-release 2>/dev/null; then
  warn "当前不是 Ubuntu 22.04(jammy)，包名可能对不上，建议先确认再继续"
fi

log "更新软件源索引"
if ! $SUDO apt-get update; then
  echo "apt update 失败：先检查网络（软件源用的是 bfsu 镜像，理论可达）"
  exit 1
fi

# ---------- 1. 编译与开发基础 ----------
install "编译与开发基础" \
  build-essential cmake ninja-build pkg-config gdb valgrind git-lfs

# ---------- 2. 常用命令行工具 ----------
install "常用命令行工具" \
  vim htop tree tmux screen net-tools dnsutils \
  p7zip-full zip unzip unrar sshpass

# ---------- 3. Python 工具链 ----------
install "Python 工具链" \
  python3-pip python3-venv python3-dev python3-tk \
  python3-numpy python3-scipy python3-matplotlib python3-opencv

# ---------- 4. 图形 / 中文字体 ----------
install "图形与中文字体" \
  fonts-noto-cjk fonts-wqy-zenhei fonts-wqy-microhei \
  mesa-utils libglu1-mesa

# ---------- 5. 办公套件（中文完整版） ----------
install "LibreOffice 办公套件（中文）" \
  libreoffice libreoffice-l10n-zh-cn libreoffice-help-zh-cn

# ---------- 6. PDF / 媒体 / 图像 / 截图 ----------
install "PDF 阅读批注与媒体" \
  okular poppler-utils xournalpp simple-scan \
  ffmpeg vlc gimp flameshot

# ---------- 7. 打印与系统维护 ----------
install "打印与系统维护" \
  cups cups-bsd system-config-printer \
  timeshift gparted baobab

# ---------- 8. exFAT / NTFS 支持 ----------
install "exFAT/exFATprogs" exfat-fuse exfatprogs

# ---------- 9. SSH 服务端（方便从 Windows 远程开发） ----------
install "SSH 服务端" openssh-server
$SUDO systemctl enable --now ssh 2>/dev/null && ok "sshd 已启用" || warn "sshd 启用失败"

# ---------- 10. swap 交换文件 ----------
log "检查 swap"
if swapon --show | grep -q .; then
  ok "系统已有 swap，跳过创建"
else
  echo "当前无 swap，创建 16G /swapfile ..."
  if $SUDO fallocate -l 16G /swapfile \
     && $SUDO chmod 600 /swapfile \
     && $SUDO mkswap /swapfile \
     && $SUDO swapon /swapfile; then
    grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | $SUDO tee -a /etc/fstab >/dev/null
    $SUDO sysctl -w vm.swappiness=10 >/dev/null
    grep -q '^vm.swappiness' /etc/sysctl.conf || echo 'vm.swappiness=10' | $SUDO tee -a /etc/sysctl.conf >/dev/null
    ok "16G swap 已创建并写入 fstab"
  else
    warn "swap 创建失败（可能磁盘空间不足）"
    FAILED+=("swap")
  fi
fi

# ---------- 11. pip 国内镜像 ----------
log "配置 pip 清华镜像"
if python3 -m pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple >/dev/null 2>&1; then
  ok "pip 已指向清华源"
else
  warn "pip 配置失败，可手动执行: python3 -m pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple"
fi

# ---------- 12. 结果汇总 ----------
printf "\n\033[1;36m================ 汇总 ================\033[0m\n"
if [ ${#FAILED[@]} -eq 0 ]; then
  ok "全部安装成功"
else
  warn "以下分组失败，请单独重试：${FAILED[*]}"
fi

cat <<'EOF'

建议后续手动操作（都可事后补，不着急）：
  1) 截图快捷键：设置 → 键盘 → 自定义快捷键，名称 flameshot、命令 flameshot gui、按键 Ctrl+Alt+A
  2) 添加打印机：运行 system-config-printer（没有实体打印机可跳过）
  3) 系统快照：运行 timeshift，选 RSYNC 模式；注意目标必须是 Linux 文件系统(ext4)，
     NTFS 的 Data 分区不能当快照位置，选根分区即可，保留 3-5 个
  4) 把 371G 的 Data 分区写进 /etc/fstab 可开机自动挂载 /mnt/data（用 nofail 防开机失败）：
     UUID=2E562A72562A3ACB /mnt/data ntfs defaults,nofail,uid=1000,gid=1000,umask=022,windows_names 0 0
     注意先关掉 Windows 的"快速启动"，否则 NTFS 会是脏状态挂不上
  5) 时间：本机实测 RTC 已是本地时间(/etc/adjtime=LOCAL)，与 Windows 一致，
     不要执行 timedatectl set-local-rtc 0，那反而会差 8 小时。timedatectl 的告警可忽略
  6) 无需强制重启（没有新内核）；可直接运行 02-ROS2与机器人仿真.sh
EOF
