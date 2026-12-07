#!/usr/bin/env python
"""生成 G1 跟踪任务可用的参考动作 CSV。

思路：只指定 29 个关节角，基座高度由正运动学自动反解 —— 让双脚保持与
默认站姿相同的高度，因此脚不会穿地也不会悬空，是一条"站姿微动"的
干净参考轨迹，可直接作为 Tracking 任务的 motion_file 使用。

若要换成真实动捕，只需按同样的 CSV 格式（x y z qx qy qz qw + 29 关节角）
提供数据即可，后续转换流程完全一致。

用法：python make_g1_motion.py <output.csv> [--seconds 8] [--fps 30]
"""

from __future__ import annotations

import argparse

import numpy as np
import torch

from mjlab.scene import Scene
from mjlab.sim.sim import Simulation, SimulationCfg
from mjlab.tasks.tracking.config.g1.env_cfgs import unitree_g1_flat_tracking_env_cfg

from csv_to_npz_offline import JOINT_NAMES

# G1 默认站姿（与 unitree_g1_flat_tracking_env_cfg 的 init_state 一致）
DEFAULT_JOINTS = {
    "hip_pitch": -0.312,
    "knee": 0.669,
    "ankle_pitch": -0.363,
    "elbow": 0.6,
    "shoulder_roll": 0.2,
    "shoulder_pitch": 0.2,
}


def default_joint_vector() -> np.ndarray:
    q = np.zeros(len(JOINT_NAMES), dtype=np.float64)
    for i, name in enumerate(JOINT_NAMES):
        if name.endswith("_hip_pitch_joint"):
            q[i] = DEFAULT_JOINTS["hip_pitch"]
        elif name.endswith("_knee_joint"):
            q[i] = DEFAULT_JOINTS["knee"]
        elif name.endswith("_ankle_pitch_joint"):
            q[i] = DEFAULT_JOINTS["ankle_pitch"]
        elif name.endswith("_elbow_joint"):
            q[i] = DEFAULT_JOINTS["elbow"]
        elif name.endswith("_shoulder_roll_joint"):
            sign = 1.0 if name.startswith("left") else -1.0
            q[i] = sign * DEFAULT_JOINTS["shoulder_roll"]
        elif name.endswith("_shoulder_pitch_joint"):
            q[i] = DEFAULT_JOINTS["shoulder_pitch"]
        else:
            q[i] = 0.0
    return q


def build_scene(device: str):
    sim_cfg = SimulationCfg()
    sim_cfg.mujoco.timestep = 0.002
    scene = Scene(unitree_g1_flat_tracking_env_cfg().scene, device=device)
    model = scene.compile()
    sim = Simulation(num_envs=1, cfg=sim_cfg, model=model, device=device)
    scene.initialize(sim.mj_model, sim.model, sim.data)
    return sim, scene


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output_csv")
    ap.add_argument("--seconds", type=float, default=8.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()

    dev = a.device if torch.cuda.is_available() else "cpu"
    sim, scene = build_scene(dev)
    robot = scene["robot"]
    jidx = robot.find_joints(JOINT_NAMES, preserve_order=True)[0]

    q_default = default_joint_vector()
    base_z_default = float(robot.data.default_root_state[0, 2])

    ankle_ids = [robot.body_names.index(n) for n in
                 ("left_ankle_roll_link", "right_ankle_roll_link")]

    def forward(base_z: float, q: np.ndarray):
        """写入一组状态并做一次正运动学，返回双脚最低点高度。"""
        root = robot.data.default_root_state.clone()
        root[:, 0] = 0.0
        root[:, 1] = 0.0
        root[:, 2] = base_z
        root[:, 3:7] = torch.tensor([1.0, 0.0, 0.0, 0.0], device=dev)  # wxyz
        root[:, 7:] = 0.0
        robot.write_root_state_to_sim(root)

        jp = robot.data.default_joint_pos.clone()
        jv = robot.data.default_joint_vel.clone() * 0.0
        jp[:, jidx] = torch.tensor(q, dtype=jp.dtype, device=dev)
        robot.write_joint_state_to_sim(jp, jv)
        sim.forward()
        z = robot.data.body_link_pos_w[0, ankle_ids, 2]
        return float(torch.min(z))

    # 基准：默认站姿下的脚踝高度
    ref_ankle_z = forward(base_z_default, q_default)
    print(f"默认站姿 base_z={base_z_default:.4f}  脚踝最低点={ref_ankle_z:.4f}")

    n_frames = int(a.seconds * a.fps)
    rows = []
    for f in range(n_frames):
        t = f / a.fps
        # 平滑起停包络（前 1.5s 和最后 1.5s 静止）
        env = np.clip((t - 1.0) / 1.5, 0.0, 1.0) * np.clip((a.seconds - 1.0 - t) / 1.5, 0.0, 1.0)
        # 两次缓慢下蹲，幅度温和（膝盖 +0.35 rad）
        squat = env * 0.5 * (1 - np.cos(2 * np.pi * t / 3.0)) * 0.35
        sway = env * 0.04 * np.sin(2 * np.pi * t / 4.0)
        arm_swing = env * 0.15 * np.sin(2 * np.pi * t / 3.0)

        q = q_default.copy()
        for i, name in enumerate(JOINT_NAMES):
            if name.endswith("_knee_joint"):
                q[i] += squat
            elif name.endswith("_hip_pitch_joint"):
                q[i] -= 0.55 * squat          # 髋随膝盖弯曲前倾
            elif name.endswith("_ankle_pitch_joint"):
                q[i] += 0.45 * squat          # 踝回正，脚掌贴地
            elif name.endswith("_shoulder_pitch_joint"):
                q[i] += arm_swing
            elif name.endswith("_hip_roll_joint"):
                q[i] += sway
            elif name.endswith("waist_yaw_joint"):
                q[i] += 0.3 * sway

        # 反解基座高度：让双脚保持在默认站姿高度
        base_z = base_z_default
        for _ in range(2):  # 迭代两次足够收敛
            cur = forward(base_z, q)
            base_z += (ref_ankle_z - cur)

        rows.append([0.0, 0.0, base_z, 0.0, 0.0, 0.0, 1.0, *q])

    arr = np.asarray(rows, dtype=np.float64)
    np.savetxt(a.output_csv, arr, delimiter=",", fmt="%.6f")
    print(f"已写入 {a.output_csv}  形状={arr.shape}  ({n_frames} 帧 @ {a.fps} fps = {a.seconds}s)")
    print(f"base_z 范围: {arr[:,2].min():.4f} ~ {arr[:,2].max():.4f}")
    # 自检：关节角是否都在合理范围
    print(f"关节角范围: [{arr[:,7:].min():.3f}, {arr[:,7:].max():.3f}] rad")


if __name__ == "__main__":
    main()
