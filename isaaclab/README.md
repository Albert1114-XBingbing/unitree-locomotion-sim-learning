# isaaclab — Isaac Lab 3.0 + Isaac Sim 6.2

本目录是 Isaac Lab 的**工作区壳**：上游仓库、Python 环境、激活脚本和自检脚本。
所有重量级内容都在 `isaaclab/` 子目录（仓库自带 `.venv`），外层只放使用入口。

- 上游仓库：`isaaclab/`，tag `v3.0.0`（`git describe` → v3.0.0）
- Python：3.12.16，uv 建的 venv `isaaclab/.venv`（约 25 G）
- 硬件：NVIDIA 驱动 ≥ 580；本机 RTX 5060 Laptop（sm_120）

## 目录

```
isaaclab/
├─ README.md                # 本文件
├─ activate.sh              # 激活：venv + 环境变量 + 别名
├─ install.sh               # 一键安装（uv + Isaac Sim + Isaac Lab extras）
├─ scripts/test_sim.py      # 无界面自检：物理、GPU、场景创建
├─ isaaclab/                # 上游仓库（含 .venv，勿动）
│   └─ scripts/ docs/ source/ ...   # 官方教程与源码
├─ logs/                    # smoke-test.log；archive/ 放安装期日志
├─ .cache/uv/               # uv 构建缓存（与 .venv 硬链接共享，别单独删）
├─ .python/                 # uv 托管的 CPython 3.12（venv 的 python 指向这里）
└─ .tmp/                    # TMPDIR：uv 临时文件 + IsaacLab USD 缓存
```

`.cache`、`.python`、`.tmp`、`.venv` 都是运行时目录，**不要移动或删除**：
venv 里的 `python` 是指向 `.python/...` 的绝对路径软链，`pyvenv.cfg` 也写死了 home。

## 安装

```bash
cd ~/桌面/simulation/isaaclab
./install.sh          # 已装过则跳过克隆，只补依赖
```

安装脚本把 uv、Python、缓存、临时目录全部约束在本目录内，不碰系统环境，
也不需要 sudo。

## 激活

```bash
cd ~/桌面/simulation/isaaclab && source activate.sh
```

激活后会设置：

| 变量 | 作用 |
|---|---|
| `ISAACLAB_WORKSPACE` / `ISAACLAB_PATH` | 工作区 / 上游仓库路径 |
| `UV_CACHE_DIR` / `UV_PYTHON_INSTALL_DIR` / `TMPDIR` | 全部指向本目录内 |
| `OMNI_KIT_ACCEPT_EULA=YES` | 无界面运行时自动接受 EULA |
| `__NV_PRIME_RENDER_OFFLOAD` 等 | 强制走独显，避免绑到 Intel 核显 |

并提供别名：

- `isaaclab` → `uv run --directory "$ISAACLAB_PATH" isaaclab`
- `isaaclab-python` → `python`（当前 venv）

## 自检

```bash
python scripts/test_sim.py                    # 无界面，自动判定 PASS/FAIL
python scripts/test_sim.py --visualizer kit   # 开 Omniverse 窗口
python scripts/test_sim.py --steps 600
python scripts/test_sim.py --physics newton_mjwarp
```

退出码 0 = 通过。自检只用程序化的地面、灯光和立方体，不依赖 Nucleus / 网络，
结果可以对照 `logs/smoke-test.log`（最近一次成功记录）。

## 其它

- 上游仓库自带教程：`isaaclab/scripts/tutorials/`（01_assets 起）。
- `uv` 操作统一加 `--directory "$ISAACLAB_PATH"`，例如
  `uv run --directory ~/桌面/simulation/isaaclab/isaaclab python -c "import isaaclab"`。
- `logs/archive/` 里是安装期的一次性日志，可随时删。
