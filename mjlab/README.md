# ~/mjlab — 机器人仿真（mjlab / MuJoCo-Warp）工作区

本目录集中存放 mjlab 的**环境、动捕数据、脚本和文档**，不再放在 DSH 默认工作区里。

> 工作区总览见 [../README.md](../README.md)，宇树模型索引见 [../models/README.md](../models/README.md)。

环境：**Python 3.12.16** · **mjlab 1.6.1** · **torch 2.15.0 (CUDA 13.2)** · **warp-lang 1.20.0**
硬件：i7-14650HX / 15 GiB RAM / RTX 5060 Laptop 8.2 GB (**sm_120**)

---

## 快速开始

```bash
PY=~/mjlab/envs/mjlab312/bin/python

# 冒烟测试
$PY ~/mjlab/scripts/mjlab-smoke-test.py

# 训练 Go1 速度跟踪
$PY ~/mjlab/envs/mjlab312/bin/train Mjlab-Velocity-Flat-Unitree-Go1 \
    --env.scene.num-envs 4096 --agent.logger tensorboard --log-root ~/mjlab/logs

# 训练 G1 动作跟踪（真实 LAFAN1 舞蹈）
$PY ~/mjlab/envs/mjlab312/bin/train Mjlab-Tracking-Flat-Unitree-G1 \
    --env.commands.motion.motion-file ~/mjlab/data/motions/g1_dance1_subject1.npz \
    --env.scene.num-envs 4096

# 把任意人体 BVH 转成 G1 动捕（重定向）
$PY ~/mjlab/scripts/retarget_bvh_to_g1.py 动作.bvh out.csv --fps 30 --iters 40
$PY ~/mjlab/scripts/csv_to_npz_offline.py out.csv out.npz --input-fps 30 --output-fps 50

# 看曲线
tensorboard --logdir ~/mjlab/logs --port 6006
```

---

## 目录

| 路径 | 内容 |
|---|---|
| `envs/mjlab312/` | Python 3.12 + mjlab 环境（6.9 G），用 `bin/` 下的可执行文件 |
| `miniconda3/` | Miniconda 本体（1.4 G），只提供 Python 解释器 |
| `data/lafan1/` | LAFAN1 原始数据集：`lafan1.zip` + `bvh/` 77 个 BVH（333 MB） |
| `data/motions/` | 重定向产物：`g1_dance1_subject1` / `g1_walk1_subject1` 的 `.csv`+`.npz`，以及预览视频 |
| `scripts/` | BVH 重定向、格式转换、渲染、冒烟测试、环境安装脚本 |
| `docs/` | 安装说明、动捕管线说明、实测报告、历史环境报告 |
| `repos/` | 参考项目源码：`unitree_rl_mjlab`（mjlab）、`unitree_rl_lab`（IsaacLab）、`TienKung-Lab`（IsaacLab），共 901 M |
| `logs/` | 训练日志（TensorBoard）；`archive/` 放一次性克隆/安装日志 |
| `tmp/` | warp 编译缓存（即 `WARP_CACHE_PATH`），删了会自动重建 |

## 文档

- [安装与使用说明](docs/mjlab安装与使用说明.md) — 装了什么、为什么这么装、怎么用
- [动捕数据管线说明](docs/动捕数据管线说明.md) — Tracking 任务的数据格式与三步流程
- [环境实测报告](docs/mjlab环境实测报告-2026-12-02.md) — 硬件、性能、已知问题
- [Ubuntu 22.04 环境检查报告](docs/Ubuntu22.04环境检查报告.md) — 历史归档
- [unitree_rl_mjlab 上手指南](docs/unitree_rl_mjlab上手指南.md) — 34 个任务、训练/回放/动作模仿全流程

## 三个要点

1. **12 个任务里有 10 个开箱即用**；2 个 Tracking 任务需要外部动捕文件
   （`--env.commands.motion.motion-file`），现已配好真实 LAFAN1 数据。
2. **动捕管线已打通**：人体 BVH →（重定向）→ G1 CSV →（转换）→ mjlab npz，
   舞蹈踝误差 9.4 mm、行走 26.7 mm，见[动捕数据管线说明](docs/动捕数据管线说明.md)。
3. **显存不是瓶颈**：实测 32768 个环境也只占 3.9 G。真正的瓶颈是 15 GiB 内存。

## 数据获取备忘

`github.com` 不通，但 **`media.githubusercontent.com` 可以取到 GitHub 仓库里的
LFS 实体文件**；`cdn.jsdelivr.net` 可以取普通代码文件。装包走清华 PyPI 镜像。
