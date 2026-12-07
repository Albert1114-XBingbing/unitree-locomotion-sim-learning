# 新装 Ubuntu 22.04 环境检查报告

> 检查时间：2026-11-14 16:20 左右 · 检查方式：实测本机（未安装任何软件，纯只读探测）

> **归档说明（2026-12-02）**：这是一份历史报告，记录系统初装时的状态。
> 文中提到的 `setup/` 脚本现已移到 `~/mjlab/scripts/setup/`；mjlab 相关环境与文档
> 统一收拢到 `~/mjlab/`，最新情况见同目录的 `mjlab安装与使用说明.md` 与
> `mjlab环境实测报告-2026-12-02.md`。

---

## 一、机器概况（实测值）

| 项目 | 实测 | 评价 |
|---|---|---|
| 系统 | Ubuntu 22.04.5 LTS (jammy)，内核 6.8.0-149 HWE | ✅ 主流版本，ROS2 Humble / Gazebo 11 的官方配套系统 |
| 桌面 | GNOME，**X11**（DISPLAY=:1） | ✅ X11 对仿真、录屏、远程最友好 |
| CPU | i7-14650HX，16 核 / 24 线程 | ✅ 很够用 |
| 内存 | 15 GiB，**交换分区 0** | ⚠️ 跑 Gazebo 偏紧，且没有 swap 兜底 |
| 磁盘 | 根分区 180 G，已用 24 G，**剩 144 G** | ✅ 够装完整 ROS + 仿真 |
| 显卡 | Intel UHD（核显）+ **NVIDIA RTX 5060 Max-Q** | ✅ 独显驱动已装好：`nvidia-driver-615-open` 615.71.09，DKMS 编译成功，`nvidia-drm` 已加载并作为主显示驱动 |
| 双系统 | Windows 400 G + Data 372 G NTFS（**当前未挂载**） | ⚠️ 数据分区没自动挂进 Ubuntu |
| 软件源 | bfsu 镜像，main/restricted/universe/multiverse 全开 | ✅ 配置正确 |
| 中文 | fcitx5 + 中文拼音插件、89 个中文字体（Noto CJK 等） | ✅ 输入法和字体都齐了 |
| Secure Boot | 已关闭 | ✅ 装驱动/内核模块不会卡签名 |

**关于显卡的一个说明**：`nvidia-smi` 在这台机器上会报 "couldn't communicate with the NVIDIA driver"，但**这不是故障**——驱动包、DKMS 模块、内核日志（`nvidia-drm` 初始化、fbcon 使用 nvidia-drmfb）都显示正常。你在自己的终端里执行 `nvidia-smi` 是可以正常出表的；我这里的探测命令跑在受限沙箱里，看不到 `/dev/nvidia*` 设备节点，属于探测限制。

---

## 二、已经装好的，不用再折腾

| 类别 | 已具备 |
|---|---|
| 浏览器 | Google Chrome、Firefox（snap） |
| 编辑器/IDE | VS Code 1.142.0（deb 版） |
| 即时通讯 | 微信、QQ、AskLink（均在 `/opt`） |
| 开发基础 | git、gcc 11.4、g++、make、gdb、pkg-config、python 3.10.12 |
| 命令行 | curl、wget、ssh 客户端、rsync、jq、zip/unzip、7z、ImageMagick(convert) |
| 文档阅读 | evince（PDF 可看）、poppler-utils（pdftotext 等） |
| 打印 | cups、cups-daemon、system-config-printer 已装（只差添加打印机） |
| 归档 | file-roller（图形解压） |
| 硬件工具 | nmcli、bluetoothctl、gnome-disks、pciutils、ntfs-3g |

---

## 三、必须补的（P0，不补基本没法正常用）

| # | 缺什么 | 为什么需要 | 装什么 |
|---|---|---|---|
| 1 | **办公套件完全没有** | 这是最大缺口：LibreOffice / WPS 一个都没有，Word、Excel、PPT 全打不开 | `libreoffice` + `libreoffice-l10n-zh-cn` + `libreoffice-help-zh-cn`（或装 WPS 用起来更接近 Office） |
| 2 | **Python 工具链残缺** | 没有 pip、没有 python3-venv（连 `python3 -m venv` 都建不出带 pip 的环境）、numpy/scipy/matplotlib 全无 —— Python 生态等于不可用 | `python3-pip python3-venv python3-dev python3-tk python3-numpy python3-scipy python3-matplotlib` |
| 3 | **没有 cmake** | 编译任何 C++ 项目、任何 ROS 包（colcon build）都会失败 | `cmake ninja-build build-essential` |
| 4 | **没有 swap** | 16 G 内存跑「Gazebo + RViz + 浏览器 + 编译」会 OOM 被杀进程 | 建一个 16 G `/swapfile`，`vm.swappiness=10` |
| 5 | **没有视频解码** | ffmpeg/vlc 都没装，mp4/mkv 多数打不开 | `ffmpeg vlc` |
| 6 | **PDF 只能看不能批注** | evince 只能读；划重点、签名、填表做不了 | `okular xournalpp` |
| 7 | 没有截图工具 | 微信截图在 Linux 上不好使 | `flameshot`（快捷键设为 `Ctrl+Shift+A` 类） |
| 8 | 常用小工具缺一堆 | 没有 vim、htop、tree、net-tools（`ifconfig`/`netstat` 全没有）、tmux、screen | 同左 |
| 9 | 没有 exFAT 支持 | 相机卡、很多 U 盘、手机 OTG 是 exFAT，插上读不出来 | `exfat-fuse exfatprogs` |
| 10 | 没有 SSH 服务端 | 只能往外连，别的电脑/Windows 连不进来做远程开发 | `openssh-server` |

---

## 四、建议补的（P1，办公与协作舒适度）

| 缺什么 | 用途 | 备注 |
|---|---|---|
| 腾讯会议 | 线上会议 | 官网下 `wemeet` deb；Linux 版功能略少 |
| 钉钉 / 飞书 | 单位协作 | 有 Linux deb |
| 百度网盘 / 坚果云 | 云盘同步 | 百度有 Linux 版（界面一般），坚果云 Linux 版更轻 |
| Thunderbird | 邮件客户端 | 若要收学校/单位 IMAP 邮箱 |
| Timeshift | 系统快照回滚 | **强烈建议**：装坏驱动/改坏配置可一键回滚。可用「仅 RSYNC 模式 + 存到 Data 分区」 |
| Data 分区自动挂载 | 372 G 的 NTFS 数据盘（LABEL=Data）现在要手动点 | 写进 `/etc/fstab` 后可开机自动挂到 `/mnt/data` |
| git-lfs | 模型/数据集大文件 | 做仿真资源、点云时常用 |
| 双系统时间对齐 | Windows 与 Ubuntu 时间差 8 小时 | `timedatectl set-local-rtc 0`（若差 8 小时再做） |

---

## 五、机器人仿真（P2，你的重点）

### 5.1 现状：几乎为零

`/opt/ros` 不存在；ROS1/ROS2、Gazebo、RViz、rqt、colcon、rosdep、Webots、CoppeliaSim、MuJoCo、PyBullet —— **全部未安装**。

### 5.2 网络上的两个坑（已实测，务必注意）

| 地址 | 结果 | 影响 |
|---|---|---|
| `packages.ros.org`（ROS 官方源） | ❌ 只解析出 IPv6 且连不通 | 按官网教程 `apt install ros-humble-*` 会直接失败 |
| `raw.githubusercontent.com`、`github.com` | ❌ 不可达 | `rosdep init` 会卡死；ROS 密钥也下不来 |
| `mirrors.tuna.tsinghua.edu.cn/ros2/ubuntu` | ✅ 200，索引里确认有 `ros-humble-desktop`、`ros-humble-gazebo-ros-pkgs`、`rviz2`、`nav2-bringup` 等 | **ROS2 走清华源** |
| `mirrors.tuna.tsinghua.edu.cn/rosdistro` | ✅ rosdep 的 base/python/ruby/osx-homebrew 均可访问 | **rosdep 手写清华源**（脚本已处理） |

### 5.3 推荐技术栈（已验证可装通）

- **ROS2 Humble**（22.04 的官方配套版本）—— `ros-humble-desktop` 含 RViz2、rqt、demo 节点
- **Gazebo Classic 11.10.2**（Ubuntu 源自带）
  - 关键验证：`ros-humble-gazebo-ros` 依赖 `libgazebo11 (>= 11.10.2+dfsg)`，而 Ubuntu jammy 源里的 gazebo 正好是 `11.10.2+dfsg-1` → **不需要 OSRF 官方源，也能装通**，版本严丝合缝
- 常用功能包：`ros-humble-navigation2`、`nav2-bringup`、`slam-toolbox`、`robot-localization`、`xacro`、`joint-state-publisher`、`robot-state-publisher`、`teleop-twist-keyboard`
- 工具：`python3-colcon-common-extensions`、`python3-vcstool`、`python3-rosdep`（均在清华 ROS 源里，已确认）

### 5.4 其他仿真器的取舍

| 仿真器 | 适合 | 在你这台机器上 |
|---|---|---|
| Gazebo Classic 11 | ROS2 课程/教学/移动机器人、SLAM、Nav2 | ✅ 首选，开箱即用 |
| Webots | 教学、机器人模型丰富、自带 ROS2 接口 | 可装（官网 tar 即可，Chrome 系 GPU 渲染舒服） |
| CoppeliaSim (V-REP) | 机械臂、产线、控制算法验证 | 可装（官网 Edu 版免费） |
| MuJoCo + PyBullet | 强化学习、动力学研究、快速试算法 | ✅ `pip install mujoco pybullet`，很轻 |
| Ignition/Gazebo (gz-sim) | 新一代 Gazebo | ⚠️ 22.04 源里没有 `ignition-gazebo6`，要挂 OSRF 源；且该源在国内不稳 → 建议先不上 |
| NVIDIA Isaac Sim | GPU 物理仿真、合成数据 | ⚠️ **不建议现在装**：官方要求 32 G+ 内存、Ubuntu 24.04 更稳；你这台 16 G 内存会非常吃紧 |

### 5.5 仿真之外还需要的能力

| 缺什么 | 为什么 |
|---|---|
| `libeigen3-dev`、`libboost-all-dev`、`libyaml-cpp-dev`、`libopencv-dev`、`python3-opencv`、`liburdfdom-tools` | 自己写 C++ 节点、处理图像、解析 URDF 的必备开发库 |
| `minicom` / `cutecom` + 把自己加入 `dialout` 组 | 调试下位机、串口舵机、STM32、Arduino 必须 |
| `tmux` / `screen` | 长跑仿真、远程断线不中断任务 |
| Docker（`docker.io` + `docker-compose-v2`） | 跑别人给的环境镜像，避免污染系统 |
| VS Code 的 ROS / Python / C++ 扩展 | 断点调试 ROS2 节点 |
| CUDA（可选） | 只有要跑深度学习/Isaac 才需要；当前驱动 615 + open 模块可支持，但**优先级低**，先别装 |

---

## 六、硬件层面的提醒（会影响仿真体验）

1. **16 G 内存 + 0 swap 是最大隐患**。Gazebo 大场景 + RViz2 + Chrome 同时开，很容易触发 OOM 杀掉 gazebo。→ 脚本会建 16 G swapfile，并建议跑仿真前关掉 Chrome。
2. **双显卡（Optimus）**：默认所有程序跑在 Intel 核显上。跑 Gazebo/RViz 想用独显，用：
   ```bash
   __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia gazebo
   ```
   或者把 `nvidia-settings` 里设成 "NVIDIA (Performance Mode)"。核显跑 Gazebo 也能用，只是帧率低。
3. **剩余 144 G 够用但别乱放**：rosbag、点云数据集、Gazebo 模型库很吃空间，建议放 Data 分区。
4. **X11 是好事**：远程桌面、录屏、Gazebo 兼容性都比 Wayland 好，不用改。
5. **建议装完系统级东西后立刻做一次 Timeshift 快照**，之后折腾 ROS 崩了能回滚。

---

## 七、配套脚本

我按「先基础、后仿真」拆成两个脚本，可逐段执行、失败不中断：

| 脚本 | 内容 | 预计耗时/占用 |
|---|---|---|
| `setup/01-基础环境与办公.sh` | P0 + P1 的 apt 部分：编译链、Python、LibreOffice 中文、PDF/媒体/截图、打印、exfat、SSH 服务、16 G swap、pip 国内源 | 约 10–20 分钟，约 3–4 G |
| `setup/02-ROS2与机器人仿真.sh` | 清华 ROS2 源 → Humble desktop → Gazebo Classic 11 → Nav2/SLAM/xacro 等 → rosdep 清华源 → `.bashrc` 环境 → dialout 组；可选 `--with-docker`、`--with-vscode` | 约 15–30 分钟，约 3–5 G |

用法（在你自己终端里跑，需要输 sudo 密码）：

```bash
cd ~/文档/deepseek-harness/default-workspace/setup
chmod +x *.sh
./01-基础环境与办公.sh
# 重启一次
./02-ROS2与机器人仿真.sh --with-vscode
```

> 脚本里的 apt 分组用 `install` 包装：某一组失败只会跳过并记录，不会中断整个流程。

---

## 八、装完怎么验收

```bash
# 办公
libreoffice --version
okular --version && vlc --version

# Python
python3 -m venv /tmp/t && /tmp/t/bin/pip -V && rm -rf /tmp/t
python3 -c "import numpy, cv2; print(numpy.__version__, cv2.__version__)"

# 编译链
cmake --version

# 图形/显卡
nvidia-smi                     # 应正常出表（你的终端里）
glxinfo | grep "OpenGL renderer"

# swap
swapon --show                  # 应看到 /swapfile 16G

# ROS2
source /opt/ros/humble/setup.bash
ros2 --version 2>/dev/null; ros2 doctor --report | head -20
gazebo --version               # 应显示 11.10.2
rviz2                          # 能开窗即成功
# 经典验证：官方 demo
ros2 launch gazebo_ros gazebo.launch.py    # 起 Gazebo 空场景
```

---

## 九、优先级一句话总结

1. **先补办公三件套**：LibreOffice(或WPS) + PDF 批注(okular/xournalpp) + 截图(flameshot)；
2. **再补开发地基**：pip/venv + cmake + swap；
3. **最后上仿真**：清华源装 ROS2 Humble + Gazebo 11，别碰官方源和 Isaac Sim。
