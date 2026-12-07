#!/usr/bin/env python
"""离线版 CSV -> .npz 动捕转换器（mjlab 官方 csv_to_npz.py 的离线改写）。

官方脚本把结果硬编码上传到 Weights & Biases，本脚本改为直接存到指定路径，
其余转换逻辑（插值、速度差分、正运动学、body 状态记录）与官方一致。

CSV 格式：每行 = x y z qx qy qz qw + 29 个关节角（弧度，顺序见 JOINT_NAMES）

用法：
  python csv_to_npz_offline.py <input.csv> <output.npz> [--input-fps 30] [--output-fps 50]
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import torch

import mjlab
from mjlab.scene import Scene
from mjlab.sim.sim import Simulation, SimulationCfg
from mjlab.tasks.tracking.config.g1.env_cfgs import unitree_g1_flat_tracking_env_cfg
from mjlab.scripts.csv_to_npz import MotionLoader

# 与官方脚本 main() 中传给 run_sim 的 joint_names 完全一致（顺序不能改）
JOINT_NAMES = [
    "left_hip_pitch_joint",
    "left_hip_roll_joint",
    "left_hip_yaw_joint",
    "left_knee_joint",
    "left_ankle_pitch_joint",
    "left_ankle_roll_joint",
    "right_hip_pitch_joint",
    "right_hip_roll_joint",
    "right_hip_yaw_joint",
    "right_knee_joint",
    "right_ankle_pitch_joint",
    "right_ankle_roll_joint",
    "waist_yaw_joint",
    "waist_roll_joint",
    "waist_pitch_joint",
    "left_shoulder_pitch_joint",
    "left_shoulder_roll_joint",
    "left_shoulder_yaw_joint",
    "left_elbow_joint",
    "left_wrist_roll_joint",
    "left_wrist_pitch_joint",
    "left_wrist_yaw_joint",
    "right_shoulder_pitch_joint",
    "right_shoulder_roll_joint",
    "right_shoulder_yaw_joint",
    "right_elbow_joint",
    "right_wrist_roll_joint",
    "right_wrist_pitch_joint",
    "right_wrist_yaw_joint",
]


def convert(input_file, output_file, input_fps=30.0, output_fps=50.0, device="cuda:0"):
    if device.startswith("cuda") and not torch.cuda.is_available():
        print("[WARN] CUDA 不可用，回退 CPU（会较慢）")
        device = "cpu"

    sim_cfg = SimulationCfg()
    sim_cfg.mujoco.timestep = 1.0 / output_fps

    scene = Scene(unitree_g1_flat_tracking_env_cfg().scene, device=device)
    model = scene.compile()
    sim = Simulation(num_envs=1, cfg=sim_cfg, model=model, device=device)
    scene.initialize(sim.mj_model, sim.model, sim.data)

    motion = MotionLoader(
        motion_file=input_file,
        input_fps=input_fps,
        output_fps=output_fps,
        device=sim.device,
        line_range=None,
    )

    robot = scene["robot"]
    robot_joint_indexes = robot.find_joints(JOINT_NAMES, preserve_order=True)[0]

    log = {k: [] for k in (
        "joint_pos", "joint_vel", "body_pos_w",
        "body_quat_w", "body_lin_vel_w", "body_ang_vel_w",
    )}

    scene.reset()
    print(f"开始转换：{motion.output_frames} 帧 @ {output_fps} fps", flush=True)
    t0 = time.time()
    done = False
    while not done:
        ((
            motion_base_pos, motion_base_rot, motion_base_lin_vel,
            motion_base_ang_vel, motion_dof_pos, motion_dof_vel,
        ), reset_flag) = motion.get_next_state()

        root_states = robot.data.default_root_state.clone()
        root_states[:, 0:3] = motion_base_pos
        root_states[:, :2] += scene.env_origins[:, :2]
        root_states[:, 3:7] = motion_base_rot
        root_states[:, 7:10] = motion_base_lin_vel
        root_states[:, 10:] = motion_base_ang_vel
        robot.write_root_state_to_sim(root_states)

        joint_pos = robot.data.default_joint_pos.clone()
        joint_vel = robot.data.default_joint_vel.clone()
        joint_pos[:, robot_joint_indexes] = motion_dof_pos
        joint_vel[:, robot_joint_indexes] = motion_dof_vel
        robot.write_joint_state_to_sim(joint_pos, joint_vel)

        sim.forward()
        scene.update(sim.mj_model.opt.timestep)

        log["joint_pos"].append(robot.data.joint_pos[0, :].cpu().numpy().copy())
        log["joint_vel"].append(robot.data.joint_vel[0, :].cpu().numpy().copy())
        log["body_pos_w"].append(robot.data.body_link_pos_w[0, :].cpu().numpy().copy())
        log["body_quat_w"].append(robot.data.body_link_quat_w[0, :].cpu().numpy().copy())
        log["body_lin_vel_w"].append(
            robot.data.body_link_lin_vel_w[0, :].cpu().numpy().copy())
        log["body_ang_vel_w"].append(
            robot.data.body_link_ang_vel_w[0, :].cpu().numpy().copy())

        if reset_flag:
            done = True

    out = {"fps": np.array([output_fps])}
    for k in log:
        out[k] = np.stack(log[k], axis=0)

    np.savez(output_file, **out)
    print(f"已保存 {output_file}")
    for k, v in out.items():
        print(f"  {k:16s} {v.shape}")
    print(f"耗时 {time.time() - t0:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_file")
    ap.add_argument("output_file")
    ap.add_argument("--input-fps", type=float, default=30.0)
    ap.add_argument("--output-fps", type=float, default=50.0)
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()
    convert(a.input_file, a.output_file, a.input_fps, a.output_fps, a.device)


if __name__ == "__main__":
    sys.exit(main())
