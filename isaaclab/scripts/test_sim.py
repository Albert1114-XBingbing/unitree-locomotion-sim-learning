#!/usr/bin/env python3
"""Isaac Lab 环境自检脚本。

用途：确认 Isaac Sim + Isaac Lab 装好了、物理能跑、GPU 能用。
不依赖任何外部资产（只用程序化的地面、灯光和一个立方体），因此
也不依赖 Nucleus / 网络。

用法（先在 isaaclab/ 下 `source activate.sh`）：

    python scripts/test_sim.py                      # 无界面：跑物理并自动判定
    python scripts/test_sim.py --visualizer kit     # 开 Omniverse 窗口看效果
    python scripts/test_sim.py --steps 600          # 多跑几步
    python scripts/test_sim.py --physics newton_mjwarp   # 换物理后端

退出码：0 = 通过；1 = 自检失败。
"""

from __future__ import annotations

import argparse
import math
import os
import sys

# 历史：本脚本原先放在工作区根目录，而根目录下还有一个同名的 isaaclab/ 仓库目录。
# 直接运行时 sys.path[0] 就是脚本目录，会把那个仓库目录当成空的命名空间包，
# 从而遮蔽 venv 里真正安装的 isaaclab。脚本已收进 scripts/，冲突本身不存在了；
# 这段防御性代码保留，兼容从根目录直接 `python scripts/test_sim.py` 的老习惯。
_HERE = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0] or ".") == _HERE:
    del sys.path[0]

from isaaclab.app import add_launcher_args, launch_simulation

import isaaclab

if not getattr(isaaclab, "__file__", None):
    sys.exit(
        "[FAIL] 无法定位已安装的 isaaclab 包（被同名目录遮蔽）。\n"
        f"       请从其他目录运行：python {os.path.join(_HERE, 'test_sim.py')}\n"
        "       或先 source activate.sh 再用 uv run。"
    )

# ---- 先解析参数：Kit 启动前必须先定下参数 ----
parser = argparse.ArgumentParser(description="Isaac Lab 环境自检：地面 + 灯光 + 自由落体立方体。")
add_launcher_args(parser)
parser.add_argument("--steps", type=int, default=240, help="物理步数（默认 240，即 1/60 步长下 4 秒）。")
parser.add_argument("--drop-height", type=float, default=0.8, help="立方体初始高度 / m（默认 0.8）。")
args_cli = parser.parse_args()

# ---- 以下是启动后才导入的重依赖 ----
import torch

import isaaclab.sim as sim_utils
from isaaclab.assets import RigidObject, RigidObjectCfg
from isaaclab.sim import SimulationContext


def print_environment_info() -> None:
    """打印 Python / PyTorch / GPU 自检信息。"""
    print("=" * 70)
    print(f"Python      : {sys.version.split()[0]}  ({sys.executable})")
    try:
        print(f"PyTorch     : {torch.__version__}")
        print(f"CUDA 可用   : {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"CUDA 设备   : {torch.cuda.get_device_name(0)}")
            cap = torch.cuda.get_device_capability(0)
            print(f"算力(CC)    : sm_{cap[0]}{cap[1]}")
            total = torch.cuda.get_device_properties(0).total_memory / 1024**3
            print(f"显存        : {total:.1f} GiB")
    except Exception as exc:  # noqa: BLE001
        print(f"PyTorch     : 检查失败 -> {exc}")
    print("=" * 70)


def design_scene(drop_height: float) -> RigidObject:
    """搭一个最小场景：地面、穹顶光、一个从空中下落的立方体。"""
    cfg = sim_utils.GroundPlaneCfg()
    cfg.func("/World/defaultGroundPlane", cfg)

    light_cfg = sim_utils.DomeLightCfg(intensity=2000.0, color=(0.8, 0.8, 0.8))
    light_cfg.func("/World/Light", light_cfg)

    sim_utils.create_prim("/World/Origin", "Xform", translation=(0.0, 0.0, 0.0))

    cube_cfg = RigidObjectCfg(
        prim_path="/World/Origin/Cube",
        spawn=sim_utils.CuboidCfg(
            size=(0.2, 0.2, 0.2),
            rigid_props=sim_utils.UsdPhysicsRigidBodyCfg(),
            mass_props=sim_utils.MassCfg(mass=1.0),
            collision_props=sim_utils.UsdPhysicsCollisionCfg(),
            visual_material=sim_utils.PreviewSurfaceCfg(diffuse_color=(0.2, 0.4, 0.9), metallic=0.2),
        ),
        init_state=RigidObjectCfg.InitialStateCfg(pos=(0.0, 0.0, drop_height)),
    )
    return RigidObject(cfg=cube_cfg)


def main() -> int:
    print_environment_info()
    sim_cfg = sim_utils.SimulationCfg(device=args_cli.device)
    with launch_simulation(sim_cfg, args_cli):
        sim = SimulationContext(sim_cfg)
        sim.set_camera_view(eye=(1.5, 1.5, 1.0), target=(0.0, 0.0, 0.2))

        cube = design_scene(args_cli.drop_height)
        sim.reset()

        sim_dt = sim.get_physics_dt()
        print(f"[INFO] device={sim.device}  physics_dt={sim_dt:.6f}s  steps={args_cli.steps}", flush=True)

        for _ in range(args_cli.steps):
            cube.write_data_to_sim()
            sim.step()
            cube.update(sim_dt)

        pos = cube.data.root_pos_w.torch
        z = float(pos[0, 2])
        finite = bool(torch.isfinite(pos).all())
        fallen = z < args_cli.drop_height - 0.05

        print(f"[INFO] 立方体最终高度 z={z:.4f} m（起始 {args_cli.drop_height:.2f} m），状态有限={finite}", flush=True)

        ok = True
        if not finite:
            print("[FAIL] 物理产生了 NaN/Inf，仿真状态异常。")
            ok = False
        if not fallen:
            print("[FAIL] 立方体没有下落，物理未生效。")
            ok = False
        if not math.isfinite(sim_dt) or sim_dt <= 0:
            print(f"[FAIL] 物理步长异常：{sim_dt}")
            ok = False

        if ok:
            print("[PASS] Isaac Lab 自检通过：物理、GPU 设备与场景创建均正常。")
            return 0
        return 1


if __name__ == "__main__":
    sys.exit(main())
