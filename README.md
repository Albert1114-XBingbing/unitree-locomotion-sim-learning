# simulation — 宇树机器人仿真工作区

两套互相独立的仿真环境，共用同一份宇树机器人模型资产。

- **isaaclab/** — Isaac Lab 3.0 + Isaac Sim 6.2（PhysX / Newton，USD 资产，官方全套任务）
- **mjlab/** — mjlab 1.6.1（MuJoCo-Warp，MJCF 资产，轻量、训练快）
- **models/** — 宇树模型统一入口（8 个机型的软链接，见 [models/README.md](models/README.md)）

推荐用 `simulation.code-workspace` 打开：两个子目录各自带 `.vscode/settings.json`，多根工作区下解释器与排除规则会分别生效。

> 旧路径 `~/mjlab`、`~/Isaac Lab` 都是指向本目录的软链接，历史文档里的 `~/mjlab/...` 写法照旧可用。

## 目录

```
simulation/
├─ simulation.code-workspace      # VS Code 多根工作区
├─ README.md                      # 本文件
├─ .gitignore / .gitattributes    # 只入库文档与脚本，45 G 环境全部忽略
├─ docs/                          # 工程文档（github-使用说明.md 等）
├─ results/                       # 训练成果归档（见 results/README.md）
├─ scripts/collect_run.sh         # 把一次训练输出整理成 results/ 成果包
├─ models/                        # 宇树模型入口（纯软链接 + 索引）
│
├─ isaaclab/                                          # 环境 1（约 36 G）
│   ├─ isaaclab/                  #   上游仓库 v3.0.0 + .venv（25 G，591 个包）
│   ├─ scripts/test_sim.py        #   无界面自检（物理 + GPU + 场景，有断言）
│   ├─ activate.sh                #   ★ 激活脚本，务必用它进入环境
│   ├─ install.sh                 #   一键安装脚本（记录当初怎么装的）
│   ├─ .python/                   #   uv 托管的 Python 3.12.16
│   ├─ .cache/uv/                 #   uv 包缓存（与 .venv 硬链接共享，见文末）
│   ├─ .tmp/                      #   TMPDIR，可随时清
│   └─ logs/                      #   smoke-test.log；archive/ 放安装期日志
│
└─ mjlab/                                             # 环境 2（9.6 G）
    ├─ envs/mjlab312/             #   conda 环境（6.9 G）
    ├─ miniconda3/                #   conda 本体，只提供解释器（1.4 G）
    ├─ repos/                     #   unitree_rl_mjlab(452M) / TienKung-Lab(416M) / unitree_rl_lab(46M)
    ├─ data/                      #   LAFAN1 原始 BVH + 重定向产物 csv/npz/mp4（489 M）
    ├─ scripts/                   #   BVH 重定向、格式转换、渲染、冒烟测试
    ├─ docs/                      #   安装说明 / 动捕管线 / 实测报告 / 上手指南
    ├─ logs/                      #   安装与训练日志；archive/ 放一次性日志
    └─ tmp/                       #   warp 内核缓存（可删，会自动重建）
```

## 两套环境对比

| | isaaclab | mjlab |
|---|---|---|
| 物理后端 | PhysX / Newton | MuJoCo Warp |
| Python | 3.12.16（uv 建的 venv） | 3.12.16（conda 环境） |
| 资产格式 | USD（首次运行从 Nucleus 拉取） | MJCF + STL（仓库自带） |
| 典型用途 | 官方任务、复杂场景、渲染 | 轻量训练、动捕重定向 |

## 快速开始

```bash
# ---- Isaac Lab ----
cd ~/桌面/simulation/isaaclab
source activate.sh                    # ★ 必须：会设好 UV_* 变量并激活 venv

python scripts/test_sim.py            # 无界面自检（默认），退出码 0 即通过
python scripts/test_sim.py --visualizer kit   # 开窗口看效果
uv run --directory isaaclab isaaclab list_envs    # 141 个已注册环境
uv run --directory isaaclab isaaclab zero_agent --task Isaac-Cartpole --num_envs 4 --max_steps 50

# ---- mjlab ----
PY=~/桌面/simulation/mjlab/envs/mjlab312/bin/python
$PY ~/桌面/simulation/mjlab/scripts/mjlab-smoke-test.py   # 冒烟测试
$PY ~/桌面/simulation/mjlab/envs/mjlab312/bin/list-envs   # 12 个任务
$PY ~/桌面/simulation/mjlab/envs/mjlab312/bin/train Mjlab-Velocity-Flat-Unitree-Go1 \
    --env.scene.num-envs 4096 --agent.logger tensorboard \
    --log-root ~/桌面/simulation/mjlab/logs
```

## 版本管理（GitHub）

本工作区已按"只提交文档与脚本"的思路配好 `.gitignore` / `.gitattributes`：
45 G 的 `isaaclab/isaaclab/`、`mjlab/envs/`、`mjlab/repos/`、`mjlab/data/` 全部忽略，
入库后约 250 KB；`results/` 里的大文件（`*.pt`、`*.mp4`）走 Git LFS。

首次建仓库的完整步骤见 **[docs/github-使用说明.md](docs/github-使用说明.md)**（含 SSH 配置、
建空仓、首次 push、报错对照表）。日常只有三步：

```bash
git add -A && git commit -m "exp: ..." && git push
```

训练跑完后归档成果：

```bash
./scripts/collect_run.sh <训练输出目录> <标签> ["训练命令"]
```

## 当前验证状态（2026-12-07 实测）

| 检查 | 结果 |
|---|---|
| `isaaclab/scripts/test_sim.py` | **PASS** — `cuda:0`、`sm_120`、7.6 GiB 显存、240 步物理、立方体 0.80→0.10 m |
| `uv run --directory isaaclab isaaclab list_envs` | **141** 个环境 |
| `zero_agent --task Isaac-Cartpole` | 4 环境 50 步跑通，退出码 0 |
| isaaclab 导入 | `isaaclab 28.0.0`、`torch 2.11.0+cu130`（CUDA 可用）、`rsl_rl` / `sb3 2.9.0` / `skrl 2.1.0` / `isaacsim` |
| mjlab 冒烟测试 | Go1 环境创建 + 20 步通过，`torch 2.15.0+cu132`，12 个任务 |

## 模型

- 统一入口与对照表：[models/README.md](models/README.md)
- 实体文件：`mjlab/repos/unitree_rl_mjlab/src/assets/robots/`（8 个机体目录）
- Isaac Lab 侧只有配置（`isaaclab/isaaclab/source/isaaclab_assets/isaaclab_assets/robots/unitree.py`），USD 走远程 Nucleus 资产

## 文档

| 文档 | 内容 |
|---|---|
| [docs/github-使用说明.md](docs/github-使用说明.md) | **把本工作区建成 GitHub 仓库**：SSH、建仓、push、大文件与成果归档 |
| [results/README.md](results/README.md) | 训练成果归档约定（一次实验一个目录） |
| [mjlab/README.md](mjlab/README.md) | mjlab 环境总览与常用命令 |
| [mjlab/docs/mjlab安装与使用说明.md](mjlab/docs/mjlab安装与使用说明.md) | 装了什么、为什么这么装 |
| [mjlab/docs/动捕数据管线说明.md](mjlab/docs/动捕数据管线说明.md) | BVH → G1 CSV → npz 三步流程 |
| [mjlab/docs/unitree_rl_mjlab上手指南.md](mjlab/docs/unitree_rl_mjlab上手指南.md) | 任务清单、训练/回放全流程 |
| [mjlab/docs/mjlab环境实测报告-2026-12-02.md](mjlab/docs/mjlab环境实测报告-2026-12-02.md) | 硬件性能与已知问题 |
| [isaaclab/README.md](isaaclab/README.md) | Isaac Lab 环境速查 |
| [models/README.md](models/README.md) | 宇树模型索引 |

## 踩过的坑（务必看）

1. **不要裸跑 `uv run`。** 正确做法是先 `source activate.sh`：它会设置
   `UV_CACHE_DIR`、`UV_PYTHON_INSTALL_DIR`、`TMPDIR` 并激活 `isaaclab/isaaclab/.venv`。
   2026-12-07 就因为没设这些变量直接 `uv run`，uv 判定 venv 不匹配、把 25 G 的环境重建成了空目录。
2. **不要在 `isaaclab/` 工作区根目录执行 `python -c "import isaaclab"`。**
   根目录下有个同名的 `isaaclab/` 仓库目录，会把真包遮蔽成空命名空间。
   `scripts/test_sim.py` 已内置处理（把脚本目录从 `sys.path` 摘掉）。
3. **`pypi.nvidia.com` 不稳定**，5.1 GiB 的 `isaacsim-extscache-kit` 是重装时最容易卡死的单点。
   它一旦中断，用可续传的方式补：
   ```bash
   curl -C - -o /tmp/kit.whl \
     https://pypi.nvidia.com/isaacsim-extscache-kit/isaacsim_extscache_kit-6.2.0.0-cp312-none-manylinux_2_35_x86_64.whl
   # 校验 sha256 = 8f14f7673aeb073d7917494c7b7ae3a2ca0b83ea70e478b46390a352ccbdc88c
   uv pip install --no-deps --python isaaclab/.venv/bin/python /tmp/kit.whl
   uv sync --locked --extra isaacsim --extra rsl-rl --extra sb3 --extra skrl
   ```
   `uv sync` 会认可已装好的版本，不会重复下载。
4. **conda 环境不要用 `bin/activate`**（conda 环境没有这个文件），直接用 `envs/mjlab312/bin/python`
   或 `conda activate`；`~/.conda/environments.txt` 已指向新路径。

## 维护约定

1. **不要整体搬动 `isaaclab/` 和 `mjlab/`**。venv 的 python 软链、`pyvenv.cfg`、conda console script、
   editable 安装的 `_finder.py` 全是绝对路径，换父目录要全部重写。
2. 代码改动尽量在 `repos/` 的 git 仓库里做（三个仓库都是干净的 main）。
3. 临时文件放各自 `tmp/`，一次性日志放 `logs/archive/`，根目录只留固定几项。
4. `models/` 只放软链接；模型本体以仓库为准，避免两份文件漂移。
5. 新增环境时参照现有骨架：`README.md + scripts/ + logs/ + 环境目录 + activate.sh`。

## 磁盘

真实占用 ≈ **45 G**（isaaclab 约 36 G + mjlab 9.6 G）。

- `.cache/uv`（36 G）与 `.venv`（25 G）之间是**硬链接**共享同一份数据。
  `du` 分别统计会显示 36 G + 25 G，但只占一份；`df` 才是真实值。
- `.cache/uv` 是 `uv run` 离线可用的前提，删掉后做依赖校验会重新联网下载。
  只是要腾空间、且能接受下次联网，可直接删。
- `mjlab/tmp/` 与 `isaaclab/.tmp/` 都是可再生的临时/缓存目录。
