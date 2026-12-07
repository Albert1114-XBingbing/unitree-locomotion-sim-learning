# mjlab 安装与使用说明

> 当前版本：**2026-12-02（Python 3.12 迁移版）**
> 位置：`~/mjlab` · 环境：`~/mjlab/envs/mjlab312`
> 上一版（Python 3.10，`~/.venvs/mjlab`）已废弃并删除。

---

## 一、装了什么

| 组件 | 版本 | 说明 |
|---|---|---|
| Python | **3.12.16** | Miniconda 装的独立解释器，不动系统 3.10 |
| mjlab | **1.6.1** | PyPI 版，含 12 个内置任务 |
| torch | **2.15.0** | 自带 cuda-toolkit 13.2.2，实测 sm_120 可用 |
| warp-lang | **1.20.0** | NVIDIA Warp，JIT 编译 CUDA 内核 |
| mujoco / mujoco-warp | 3.11.0 | mjlab 锁定的版本 |
| rsl-rl-lib | 5.4.2 | mjlab 指定的 RL 库 |
| numpy / scipy | 2.5.5 / 1.18.1 | |

占用：环境 6.9 G + Miniconda 1.4 G。系统的 Python 3.10 与 apt 包**一个都没动**。

---

## 二、为什么升级到 Python 3.12

上一版用系统自带的 Python 3.10 能跑，但有两个隐患：

1. **Warp 明确弃用 3.10**：旧环境运行时一直刷
   `Support for Python 3.10 is deprecated and will be removed in Warp 1.20`。
   升级后 warp 已经是 1.20.0，**警告消失**，路走通了。
2. **3.10 上装的是 warp 1.19.0 / mjlab 1.6.0**，属于被锁住的旧组合；
   新环境拿到 mjlab 1.6.1 + warp 1.20.0，后续 `pip install -U mjlab` 不会撞版本墙。

Python 3.12 在 mjlab 的 `requires-python = ">=3.10,<3.14"` 范围内，且所有依赖都有
cp312 轮子，无需编译。

### 怎么装的（走清华源，github 不可达也能装）

```bash
bash ~/mjlab/scripts/setup_py312.sh
```

脚本做 5 步：下载 Miniconda（清华镜像）→ 装到 `~/mjlab/miniconda3` →
用 conda 建 `python=3.12` 环境 → pip 装 mjlab（清华 PyPI）→ 校验 GPU。
`.condarc` 已指向清华源，全流程不碰 GitHub 和官方 PyTorch 源。

> 踩过的坑：`.condarc` 里 `channel_alias` 不能直接写 `.../anaconda` 配 `conda-forge`，
> 那会拼成 `.../anaconda/conda-forge`（404）。用 `defaults` + `default_channels`
> 指向 `pkgs/main` 最稳。

---

## 三、目录结构

```
~/mjlab/
├── envs/mjlab312/          # Python 3.12 + mjlab 环境（6.9 G）
├── miniconda3/             # Miniconda 本体（1.4 G）
├── data/motions/           # 动捕数据：g1_stand_squat.csv / .npz
├── docs/                   # 本说明、实测报告、动捕管线说明
├── scripts/
│   ├── make_g1_motion.py       # 生成参考动作 CSV（FK 反解基座高度）
│   ├── csv_to_npz_offline.py   # CSV -> npz 转换（官方脚本的离线版）
│   ├── mjlab-smoke-test.py     # 一键冒烟测试
│   ├── setup_py312.sh          # Python 3.12 环境安装脚本
│   └── setup/                  # 系统级 apt / ROS2 安装脚本
├── logs/                   # 训练日志
└── tmp/                    # 安装包临时目录
```

---

## 四、怎么用

环境不会自动激活，用绝对路径最省事：

```bash
PY=~/mjlab/envs/mjlab312/bin/python
```

### 常用命令

```bash
# 列出任务
~/mjlab/envs/mjlab312/bin/list-envs

# 训练（Go1 速度跟踪，4096 环境很宽裕）
~/mjlab/envs/mjlab312/bin/train Mjlab-Velocity-Flat-Unitree-Go1 \
    --env.scene.num-envs 4096 --agent.logger tensorboard --log-root ~/mjlab/logs

# 看曲线
tensorboard --logdir ~/mjlab/logs --port 6006

# 零动作回看某个任务能不能建起来
~/mjlab/envs/mjlab312/bin/play Mjlab-Cartpole-Swingup --agent zero

# 跑跟踪任务（需要动捕文件，见下）
~/mjlab/envs/mjlab312/bin/train Mjlab-Tracking-Flat-Unitree-G1 \
    --env.commands.motion.motion-file ~/mjlab/data/motions/g1_stand_squat.npz \
    --env.scene.num-envs 4096
```

### 动捕（Tracking）任务

**这类任务必须外部提供动作文件**，默认 `motion_file=""`，包内无数据。
完整体管线与格式见 [`动捕数据管线说明.md`](动捕数据管线说明.md)，最短路径：

```bash
cd ~/mjlab/scripts
PY=~/mjlab/envs/mjlab312/bin/python
$PY make_g1_motion.py ../data/motions/g1_stand_squat.csv
$PY csv_to_npz_offline.py ../data/motions/g1_stand_squat.csv \
      ../data/motions/g1_stand_squat.npz --input-fps 30 --output-fps 50
```

---

## 五、这台机器的硬约束

| 约束 | 数值 | 建议 |
|---|---|---|
| 显存 | 8.2 GB | 实测 32768 环境也只占 3.9 G，**显存不是瓶颈**，直接上 2048~4096 |
| 内存 | 15 GiB + 16 GiB swap | 这才是真瓶颈，训练时别同时开一堆浏览器 |
| 算力 | fp16 ≈ 20.7 TFLOPS | 吞吐在 16384 环境附近饱和（约 17.6 万步/秒） |
| 磁盘 | 剩约 103 G | checkpoint / wandb / 录屏会持续增长，定期清 |

---

## 六、注意事项

1. **别在新环境里随手 `pip install` 大包**，可能改动 torch 版本导致 CUDA 不匹配。
   装之前先 `pip install --dry-run` 看会不会动 torch。
2. **wandb 默认会联网**：不想用就 `export WANDB_MODE=disabled` 或
   `--agent.logger tensorboard`。
3. **首次跑某个任务会慢**：warp 要 JIT 编译内核（几十秒），之后有 `~/.cache/warp` 缓存。
4. **`github.com` 和 `download.pytorch.org` 不可达**：装包一律走清华 PyPI 镜像，
   不要照抄需要 `git clone` 或官方 pytorch 源的命令。
5. **官方 `csv_to_npz.py` 别直接用**：它写死上传 W&B artifact，离线拿不到文件，
   本目录的 `csv_to_npz_offline.py` 是替代品。

---

## 七、验证方法

```bash
# 一键冒烟（建环境、步进、吞吐、加载 Go1）
~/mjlab/envs/mjlab312/bin/python ~/mjlab/scripts/mjlab-smoke-test.py

# 只看 GPU
~/mjlab/envs/mjlab312/bin/python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

2026-12-02 实测结果：torch 2.15.0 / CUDA 13.2 / capability (12,0) / 200 步 0.49 s
（52,075 env-steps/s @128 环境）/ Go1 资产管线 OK / 12 个任务全部注册。

---

## 八、卸载

```bash
rm -rf ~/mjlab/envs/mjlab312      # 只删环境
rm -rf ~/mjlab/miniconda3         # 连 conda 一起删
rm -rf ~/.cache/warp ~/.cache/pip # 可选，清缓存能省几个 G
```

---

## 九、与 ROS2/Gazebo 的关系

两条独立路线，互不冲突：

- **mjlab / MuJoCo**：GPU 并行物理仿真 + 强化学习，适合控制策略研究、论文复现。
- **ROS2 + Gazebo**：系统集成、导航/SLAM、多节点通信、真机对接。

目前 `/opt/ros` 不存在，ROS2 未安装。需要时执行
`~/mjlab/scripts/setup/02-ROS2与机器人仿真.sh`（走清华 ROS 源）。
