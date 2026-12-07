# unitree_rl_mjlab 上手指南（本机实测流程）

> 环境：`~/mjlab/envs/mjlab312`（Python 3.12.16 / mjlab 1.6.1 / mujoco-warp 3.11 / torch 2.15.0）
> 仓库：`~/mjlab/repos/unitree_rl_mjlab`（main @ f954f6e）
> 本文所有命令均已在本机验证通过（2026-12-02）。

---

## 0. 重要前提：必须在「你自己的终端」里跑

DSH 当前的会话权限是 `workspace-write`，会给命令套 bwrap 沙箱，**看不到 `/dev/nvidia*`**，
于是 `nvidia-smi` 报错、`torch.cuda.is_available()` 为 False。这不是驱动故障。

所以下面所有涉及 GPU 的命令，请在**你自己的终端**（或把 DSH 会话切到 Full Access）执行。
先确认：

```bash
nvidia-smi -L
# 期望：GPU 0: NVIDIA GeForce RTX 5060 Laptop GPU (UUID: GPU-xxx)
```

---

## 1. 准备工作（已完成，无需重做）

```bash
# 可编辑安装，--no-deps 关键：不要让它按 runtime.txt 把 torch 降到 2.9.1
cd ~/mjlab/repos/unitree_rl_mjlab
~/mjlab/envs/mjlab312/bin/pip install -e . --no-deps
```

**为什么要 `--no-deps`**：仓库 `requirements/runtime.txt` 钉的是 mjlab 1.6.0 + torch 2.9.1 +
warp 1.19.0，本机是 1.6.1 + torch 2.15.0 + warp 1.20.0。带 `--no-deps` 安装后**实测全部功能正常**
（34 个任务全部注册、训练、checkpoint 加载回放均通过），不需要也不能降级。

每开一个新终端，先设两个变量：

```bash
export PY=~/mjlab/envs/mjlab312/bin/python
export REPO=~/mjlab/repos/unitree_rl_mjlab
cd "$REPO"          # 必须在仓库根目录！scripts 里 import src，logs 也生成在当前目录
```

另外建议加一句，避免 matplotlib 缓存告警：

```bash
export MPLCONFIGDIR=~/.cache/matplotlib
```

---

## 2. 看有哪些任务

```bash
$PY scripts/list_envs.py
```

期望：34 个任务。前 12 个是 mjlab 自带的（`Mjlab-*`），后 22 个是本仓库的 `Unitree-*`。
想过滤可以加关键词：`$PY scripts/list_envs.py --keyword G1`

可用机器人：GO2 / A2 / AS2 / G1 / G1-23DOF / R1 / H1_2 / H2 / H2X，每个都有 Flat 和 Rough 两种地形。

---

## 3. 第一步：不训练，先让机器人在仿真里出现（建议先做这个）

`play.py` 支持假策略，**不需要任何 checkpoint**，用来验证仿真链路是否通：

```bash
$PY scripts/play.py Unitree-G1-Flat --agent zero --viewer viser --num-envs 1
```

- `--agent zero`：动作恒为 0，机器人会软塌塌地站着/倒下，这是正常的
- `--agent random`：随机动作，会乱挥，用来确认关节都在动
- `--viewer viser`：起一个网页查看器，**浏览器打开 <http://localhost:8080>**

期望输出末尾出现：

```
╭────── viser (listening *:8080) ───────╮
│   HTTP      │ http://localhost:8080   │
╰───────────────────────────────────────╯
```

看到这个就说明**仿真本身已经完全跑通了**。按 `Ctrl+C` 退出。

### 查看器二选一

| 方式 | 命令 | 适用 |
|---|---|---|
| 网页（推荐，最稳） | `--viewer viser` | 浏览器开 8080，不需要本地 GL 窗口 |
| 本地窗口 | `--viewer native` | 直接开 MuJoCo GLFW 窗口，需要有效的 `$DISPLAY` |
| 自动 | 不加参数 | 有 `$DISPLAY` 用 native，否则用 viser |

网页版冒烟通过、但画面全黑 → 是 EGL 选错 GPU（本机是 Intel 核显 + NVIDIA 独显的 Optimus 结构）。
换成 `--viewer native`，或临时 `export MUJOCO_GL=glfw` 再试。

---

## 4. 第二步：短训练（确认训练链路，5 分钟级别）

先用极小规模跑通，避免训几小时才发现参数错：

```bash
$PY scripts/train.py Unitree-G1-Flat --env.scene.num-envs 64 --agent.max-iterations 20
```

期望：打印 `[INFO] Training with: device=cuda:0, seed=..., rank=0`，然后每轮一行
`Iteration time: x.xxs`，最后在 `logs/rsl_rl/g1_velocity/<时间戳>/` 下生成 `model_*.pt`。

CPU 上也能跑（把 `CUDA_VISIBLE_DEVICES=` 置空），只是慢，仅用于验证。

---

## 5. 第三步：正式训练

```bash
$PY scripts/train.py Unitree-G1-Flat --env.scene.num-envs 4096
```

### 参数怎么选

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--env.scene.num-envs` | **1** | 默认只有 1！**必须显式指定**，否则慢到没法看 |
| `--agent.max-iterations` | 10001 | 完整训练量。先跑 20~100 验证流程，再跑完整 |
| `--agent.seed` | 固定 | 复现用 |
| `--agent.resume True` | False | 断点续训，自动找最近一次 checkpoint |
| `--gpu-ids` | `[0]` | 单卡不用管 |

### 显存/内存建议（本机实测基线）

- 显存 8.1 GB **不是瓶颈**：32768 个环境也只用不到 4 GB
- 真正的瓶颈是 **15 GiB 内存**，建议从 `4096` 起步，开另一个终端 `free -h` 盯着
- 训练时观察 `Iteration time` 和 `ETA`，按实测值决定要不要加环境数

全量 10001 轮在 4096 环境下的耗时以实际 `ETA` 为准（数小时量级）。

### 训练产物

```
logs/rsl_rl/g1_velocity/<时间戳>/
├── model_0.pt, model_100.pt, ...   # 每 100 轮存一次
├── 2026-xx-xx_xx-xx-xx.onnx        # 同步导出，供实物部署
├── params/agent.yaml, env.yaml     # 超参快照
└── events.out.tfevents.*           # TensorBoard 日志
```

---

## 6. 看训练曲线

```bash
~/mjlab/envs/mjlab312/bin/tensorboard --logdir logs/rsl_rl --port 6006
```

浏览器开 <http://localhost:6006>。重点看 `Episode_Reward/track_linear_velocity` 是否上升、
`Episode_Termination/fell_over` 是否下降。

---

## 7. 第四步：回放训练好的策略

```bash
$PY scripts/play.py Unitree-G1-Flat \
  --checkpoint_file logs/rsl_rl/g1_velocity/<时间戳>/model_10000.pt \
  --viewer viser --num-envs 1
```

`--agent trained` 是默认值，可以省略。加载成功会打印 actor/critic 网络结构，
并且 `strict=True` 严格校验权重形状——**如果网络结构对不上会直接报错，不会静默糊弄**。

回放时 `--num-envs` 建议设 1，多个环境挤在一个窗口里看不清。

### 想让它走起来需要多少轮？

速度跟踪任务通常要 **2000 轮以上**才开始出现像样的步态，10001 轮是官方默认完整量。
只想快速看到效果，可以先用 1000 轮左右观察趋势，再 `--agent.resume True` 续训。

---

## 8. 动作模仿（Tracking）任务

这条链路额外需要动捕文件，本仓库自带一个示例 CSV：

```bash
# 8.1 CSV → NPZ（30fps 输入转 50fps 训练用）
$PY scripts/csv_to_npz.py \
  --input-file src/assets/motions/g1/dance1_subject2.csv \
  --output-name dance1_subject2.npz \
  --input-fps 30 --output-fps 50 --robot g1

# 8.2 训练
$PY scripts/train.py Unitree-G1-Tracking-No-State-Estimation \
  --motion_file src/assets/motions/g1/dance1_subject2.npz \
  --env.scene.num-envs 4096
```

跟踪类任务**即使 `--agent zero` 也必须给 `--motion_file`**，因为它要用参考动作驱动场景。

相关任务名：
- `Unitree-G1-Tracking` / `Unitree-G1-Tracking-No-State-Estimation`
- `Unitree-G1-23DOF-Tracking` / `Unitree-G1-23DOF-Tracking-No-State-Estimation`

---

## 9. 常见问题

| 现象 | 原因 / 解决 |
|---|---|
| `nvidia-smi` 报 couldn't communicate | 在 DSH 沙箱里跑就是这样，换自己终端。驱动没问题 |
| `OSError: Read-only file system: '~/.cache/warp/...'` | warp 缓存目录不可写。`export WARP_CACHE_PATH=~/mjlab/tmp/warpcache` |
| `ModuleNotFoundError: No module named 'src'` | 没在仓库根目录执行。`cd $REPO` 再跑 |
| 8080 端口被占用 | 换 `--viewer native`，或先 `ss -lptn 'sport = :8080'` 找到占用进程 |
| 画面全黑但日志正常 | EGL 用到核显了，改 `--viewer native` 或 `MUJOCO_GL=glfw` |
| 训练被 OOM kill | 是内存不是显存，降 `--env.scene.num-envs` |
| 显存看着只用了几十 MB | 正常，warp 用自己的分配器，torch 统计不到；看 `nvidia-smi` 真实值 |

---

## 10. 与 mjlab 自带任务的对照

本仓库的 `Unitree-G1-Flat` 和 mjlab 自带的 `Mjlab-Velocity-Flat-Unitree-G1` 是两套独立实现
（不同团队、不同奖励函数设计），可以对比着看：

| 本仓库 | mjlab 自带 |
|---|---|
| `Unitree-G1-Flat` | `Mjlab-Velocity-Flat-Unitree-G1` |
| `Unitree-GO2-Flat` | `Mjlab-Velocity-Flat-Unitree-Go1` |
| `Unitree-G1-Tracking-No-State-Estimation` | `Mjlab-Tracking-Flat-Unitree-G1-No-State-Estimation` |

本仓库的任务配置文件在 `src/tasks/{velocity,tracking}/config/`，
奖励函数在 `src/tasks/*/mdp/`，改奖励就改这两处。
