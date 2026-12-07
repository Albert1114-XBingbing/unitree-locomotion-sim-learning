"""把 mjlab 格式的动捕 npz 渲染成视频，用于肉眼检查重定向质量。

用法：
  MUJOCO_GL=egl python render_motion.py <motion.npz> <out.mp4> \
      [--max-frames 300] [--stride 5] [--height 480] [--width 640]
"""

from __future__ import annotations

import argparse

import mediapy as media
import numpy as np
import torch

from mjlab.scene import Scene
from mjlab.sim.sim import Simulation, SimulationCfg
from mjlab.tasks.tracking.config.g1.env_cfgs import unitree_g1_flat_tracking_env_cfg
from mjlab.viewer.offscreen_renderer import OffscreenRenderer
from mjlab.viewer.viewer_config import ViewerConfig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("motion_npz")
    ap.add_argument("out_mp4")
    ap.add_argument("--max-frames", type=int, default=300)
    ap.add_argument("--stride", type=int, default=5)
    ap.add_argument("--height", type=int, default=480)
    ap.add_argument("--width", type=int, default=640)
    a = ap.parse_args()

    d = np.load(a.motion_npz)
    jp = torch.tensor(d["joint_pos"], dtype=torch.float32)
    bp = torch.tensor(d["body_pos_w"], dtype=torch.float32)
    bq = torch.tensor(d["body_quat_w"], dtype=torch.float32)
    T = jp.shape[0]
    print(f"motion: {T} 帧, fps={float(d['fps'][0]):.0f}")

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    sim_cfg = SimulationCfg()
    sim_cfg.mujoco.timestep = 1.0 / float(d["fps"][0])
    scene = Scene(unitree_g1_flat_tracking_env_cfg().scene, device=device)
    model = scene.compile()
    sim = Simulation(num_envs=1, cfg=sim_cfg, model=model, device=device)
    scene.initialize(sim.mj_model, sim.model, sim.data)
    robot = scene["robot"]

    vcfg = ViewerConfig(
        height=a.height, width=a.width,
        origin_type=ViewerConfig.OriginType.ASSET_ROOT,
        entity_name="robot", distance=2.6, elevation=-8.0, azimuth=35.0,
    )
    renderer = OffscreenRenderer(model=sim.mj_model, cfg=vcfg, scene=scene)
    renderer.initialize()

    frames = []
    idxs = list(range(0, min(T, a.max_frames * a.stride), a.stride))
    for i in idxs:
        root = robot.data.default_root_state.clone()
        root[:, 0:3] = bp[i, 0].to(device)
        root[:, 3:7] = bq[i, 0].to(device)
        root[:, 7:] = 0.0
        robot.write_root_state_to_sim(root)
        jpos = robot.data.default_joint_pos.clone()
        jvel = robot.data.default_joint_vel.clone() * 0.0
        jpos[0, :] = jp[i].to(device)
        robot.write_joint_state_to_sim(jpos, jvel)
        sim.forward()
        scene.update(sim.mj_model.opt.timestep)
        renderer.update(sim.data)
        frames.append(renderer.render())
        if len(frames) % 50 == 0:
            print(f"  {len(frames)} 帧", flush=True)

    fps = float(d["fps"][0]) / a.stride
    media.write_video(a.out_mp4, frames, fps=fps)
    print(f"已写 {a.out_mp4}  {len(frames)} 帧 @ {fps:.1f}fps "
          f"({len(frames)/fps:.1f}s)")


if __name__ == "__main__":
    main()
