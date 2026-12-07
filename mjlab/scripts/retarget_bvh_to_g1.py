"""把 LAFAN1 / 任意人体 BVH 动作重定向到 Unitree G1（29 自由度）。

核心思路
--------
1. BVH 正向运动学 -> 人体关节世界坐标（米）
2. 坐标对齐：LAFAN1 是 (X 左右, Y 上, Z 前后)，G1 是 (X 前, Y 左, Z 上)，
   用循环置换矩阵完成；缩放取"腿长比"（比单帧 Procrustes 稳）
3. 目标点**自上而下构造**（关键）：每段目标 = 父关节世界位置 + 人体骨方向 ×
   G1 自身骨长。这样目标天然落在可达范围内，避免"绝对位置不可达"导致的
   关节顶限位和姿态崩坏。
4. 逐帧 mink IK，每帧从站姿独立求解（不靠上一帧热启动），杜绝漂移累积。
5. 输出 mjlab 格式 CSV：x y z qx qy qz qw + 29 关节角。

用法
----
  python retarget_bvh_to_g1.py <in.bvh> <out.csv> \
      [--start-frame 0] [--max-frames 0] [--fps 30] [--iters 30]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import mujoco
import mink
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from bvh_utils import BVH, fk  # noqa: E402

from mjlab.asset_zoo.robots import get_g1_robot_cfg  # noqa: E402
from csv_to_npz_offline import JOINT_NAMES  # noqa: E402

# 人体 (X 左右, Y 上, Z 前后) -> G1 (X 前, Y 左, Z 上)
R_AXIS = np.array([[0.0, 0.0, 1.0],
                   [1.0, 0.0, 0.0],
                   [0.0, 1.0, 0.0]])

# 腿链：(人体髋, 人体膝, 人体踝, G1 髋, G1 膝, G1 踝)
LEG_CHAIN = {
    "L": ("LeftUpLeg", "LeftLeg", "LeftFoot",
          "left_hip_roll_link", "left_knee_link", "left_ankle_roll_link"),
    "R": ("RightUpLeg", "RightLeg", "RightFoot",
          "right_hip_roll_link", "right_knee_link", "right_ankle_roll_link"),
}

# 臂链：(人体肩, 人体肘, 人体腕, G1 肩, G1 肘, G1 腕)
ARM_CHAIN = {
    "L": ("LeftArm", "LeftForeArm", "LeftHand",
          "left_shoulder_roll_link", "left_elbow_link", "left_wrist_yaw_link"),
    "R": ("RightArm", "RightForeArm", "RightHand",
          "right_shoulder_roll_link", "right_elbow_link", "right_wrist_yaw_link"),
}


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    return v / n if n > 1e-8 else np.array([0.0, 0.0, 1.0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_bvh")
    ap.add_argument("output_csv")
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--max-frames", type=int, default=0, help="0 = 全部")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--iters", type=int, default=30)
    ap.add_argument("--dt", type=float, default=0.05)
    a = ap.parse_args()

    t0 = time.time()

    # ---------- 1. BVH ----------
    bvh = BVH(a.input_bvh)
    pos_h, rot_h = fk(bvh, scale=0.01)
    hidx = {n: i for i, n in enumerate(bvh.joint_names)}
    print(f"[1/5] BVH {Path(a.input_bvh).name}: {bvh.n_joints} 关节, "
          f"{bvh.frames.shape[0]} 帧 @ {bvh.fps:.0f}fps")

    step = bvh.fps / a.fps if a.fps else 1.0
    sel = np.arange(0, len(pos_h), step).astype(int) if step > 1 else np.arange(len(pos_h))
    sel = sel[(sel < len(pos_h)) & (sel >= a.start_frame)]
    if a.max_frames > 0:
        sel = sel[:a.max_frames]
    pos_h, rot_h = pos_h[sel], rot_h[sel]
    T = len(pos_h)
    print(f"      使用 {T} 帧 @ {a.fps:g}fps（原帧 {sel[0]}~{sel[-1]}）")

    # ---------- 2. G1 模型 ----------
    model = get_g1_robot_cfg().spec_fn().compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    bid = lambda s: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, s)
    rest = {mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, i): data.xpos[i].copy()
            for i in range(model.nbody)}
    pelvis_rest_rot = data.xmat[bid("pelvis")].reshape(3, 3).copy()
    print(f"[2/5] G1 nq={model.nq}（7 根 + {model.nq - 7} 关节）")

    # ---------- 3. 对齐 + 构造目标 ----------
    leg_h = float(np.mean([
        np.linalg.norm(pos_h[0, hidx["LeftUpLeg"]] - pos_h[0, hidx["LeftFoot"]]),
        np.linalg.norm(pos_h[0, hidx["RightUpLeg"]] - pos_h[0, hidx["RightFoot"]]),
    ]))
    leg_g = float(np.linalg.norm(rest["left_hip_roll_link"] - rest["left_ankle_roll_link"]))
    s = leg_g / leg_h
    print(f"[3/5] 对齐 腿长 人体={leg_h:.3f}m G1={leg_g:.3f}m -> 缩放 s={s:.4f}")

    # 人体关节 -> G1 世界坐标（缩放 + 轴置换）
    pos_g = s * (pos_h @ R_AXIS.T)
    # 骨盆目标：人体 Hips 在髋关节高度，G1 pelvis 原点高约 13cm，需要补偿
    hip_center_rest = 0.5 * (rest["left_hip_roll_link"] + rest["right_hip_roll_link"])
    pelvis_off = rest["pelvis"] - hip_center_rest
    pelvis_tgt = pos_g[:, hidx["Hips"]] + pelvis_off

    # 根姿态：用解剖学向量重建躯干坐标系（不直接用 BVH 骨骼旋转，骨架帧含偏置）
    #   up    = 髋 -> 脊柱
    #   left  = 左髋 -> 右髋 的反方向
    #   fwd   = left x up
    Rh = np.zeros((T, 3, 3))
    for f in range(T):
        up_v = _unit(pos_g[f, hidx["Spine2"]] - pos_g[f, hidx["Hips"]])
        lf_v = pos_g[f, hidx["LeftUpLeg"]] - pos_g[f, hidx["RightUpLeg"]]
        lf_v = _unit(lf_v - up_v * np.dot(lf_v, up_v))   # 去掉沿 up 的分量
        fw_v = np.cross(lf_v, up_v)
        Rh[f] = np.column_stack([fw_v, lf_v, up_v])      # 列 = 前/左/上
    root_rots = np.einsum("tij,jk->tik", np.einsum("tij,jk->tik", Rh, Rh[0].T),
                          pelvis_rest_rot)

    # 垂直偏移：最低脚踝贴到 G1 站姿脚踝高度
    ground = float(rest["left_ankle_roll_link"][2])
    min_z = float(min(pos_g[:, hidx["LeftFoot"], 2].min(), pos_g[:, hidx["RightFoot"], 2].min()))
    dz = ground - min_z
    pelvis_tgt[:, 2] += dz
    print(f"      垂直对齐 dz={dz*1000:+.1f} mm")

    # 水平居中：第 0 帧骨盆到原点
    pelvis_tgt[:, 0] -= pelvis_tgt[0, 0]
    pelvis_tgt[:, 1] -= pelvis_tgt[0, 1]

    # G1 骨长 + 骨盆坐标系下的肩/髋偏移（前向计算，不回读求解结果）
    bone = {}
    for side, (_, _, _, g_hip, g_knee, g_ank) in LEG_CHAIN.items():
        bone[f"thigh_{side}"] = float(np.linalg.norm(rest[g_knee] - rest[g_hip]))
        bone[f"shin_{side}"] = float(np.linalg.norm(rest[g_ank] - rest[g_knee]))
    for side, (_, _, _, g_sh, g_el, g_wr) in ARM_CHAIN.items():
        bone[f"uarm_{side}"] = float(np.linalg.norm(rest[g_el] - rest[g_sh]))
        bone[f"farm_{side}"] = float(np.linalg.norm(rest[g_wr] - rest[g_el]))

    pr_inv = pelvis_rest_rot.T
    local_off = {}
    for side, (_, _, _, g_hip, _, _) in LEG_CHAIN.items():
        local_off[f"hip_{side}"] = pr_inv @ (rest[g_hip] - rest["pelvis"])
    for side, (_, _, _, g_sh, _, _) in ARM_CHAIN.items():
        local_off[f"sh_{side}"] = pr_inv @ (rest[g_sh] - rest["pelvis"])

    # 逐帧构造膝/踝/肘/腕目标（方向 × G1 骨长）
    tgt = {k: np.zeros((T, 3)) for k in
           ["knee_L", "ankle_L", "knee_R", "ankle_R", "elbow_L", "wrist_L", "elbow_R", "wrist_R"]}
    for f in range(T):
        Rf = root_rots[f]
        for side, (h_hip, h_knee, h_ank, _, _, _) in LEG_CHAIN.items():
            hip = pelvis_tgt[f] + Rf @ local_off[f"hip_{side}"]
            d1 = _unit(pos_g[f, hidx[h_knee]] - pos_g[f, hidx[h_hip]])
            tgt[f"knee_{side}"][f] = hip + d1 * bone[f"thigh_{side}"]
            d2 = _unit(pos_g[f, hidx[h_ank]] - pos_g[f, hidx[h_knee]])
            tgt[f"ankle_{side}"][f] = tgt[f"knee_{side}"][f] + d2 * bone[f"shin_{side}"]
        for side, (h_sh, h_el, h_wr, _, _, _) in ARM_CHAIN.items():
            sh = pelvis_tgt[f] + Rf @ local_off[f"sh_{side}"]
            d1 = _unit(pos_g[f, hidx[h_el]] - pos_g[f, hidx[h_sh]])
            tgt[f"elbow_{side}"][f] = sh + d1 * bone[f"uarm_{side}"]
            d2 = _unit(pos_g[f, hidx[h_wr]] - pos_g[f, hidx[h_el]])
            tgt[f"wrist_{side}"][f] = tgt[f"elbow_{side}"][f] + d2 * bone[f"farm_{side}"]

    # ---------- 4. IK ----------
    print(f"[4/5] mink IK: {T} 帧 × {a.iters} 迭代")
    cfg_ik = mink.Configuration(model)
    limits = [mink.ConfigurationLimit(model)]
    posture = mink.PostureTask(model, cost=3.0)
    posture.set_target(data.qpos.copy())

    root_task = mink.FrameTask("pelvis", "body", position_cost=100.0, orientation_cost=30.0)
    task_spec = [
        ("left_knee_link", "knee_L", 40.0),
        ("left_ankle_roll_link", "ankle_L", 60.0),
        ("right_knee_link", "knee_R", 40.0),
        ("right_ankle_roll_link", "ankle_R", 60.0),
        ("left_elbow_link", "elbow_L", 12.0),
        ("left_wrist_yaw_link", "wrist_L", 8.0),
        ("right_elbow_link", "elbow_R", 12.0),
        ("right_wrist_yaw_link", "wrist_R", 8.0),
    ]
    tasks = [(mink.FrameTask(g, "body", position_cost=c, orientation_cost=0.0), k)
             for g, k, c in task_spec]
    all_tasks = [root_task, posture, *[t for t, _ in tasks]]

    q_default = data.qpos.copy()
    q_out = np.zeros((T, model.nq))
    err_leg = []
    for f in range(T):
        cfg_ik.update(q_default)
        root_task.set_target(mink.SE3.from_rotation_and_translation(
            mink.SO3.from_matrix(root_rots[f]), pelvis_tgt[f]))
        for task, key in tasks:
            task.set_target(mink.SE3.from_translation(tgt[key][f]))
        for _ in range(a.iters):
            vel = mink.solve_ik(cfg_ik, all_tasks, a.dt, solver="daqp",
                                limits=limits, damping=1e-3)
            cfg_ik.integrate_inplace(vel, a.dt)
        q_out[f] = cfg_ik.q
        q_warm = cfg_ik.q
        for side in LEG_CHAIN:
            p = cfg_ik.get_transform_frame_to_world(
                LEG_CHAIN[side][5], "body").translation()
            err_leg.append(np.linalg.norm(p - tgt[f"ankle_{side}"][f]))
        if (f + 1) % 300 == 0:
            print(f"      {f+1}/{T}  踝误差 {np.mean(err_leg[-600:])*1000:.1f}mm")
    print(f"      平均踝误差 {np.mean(err_leg)*1000:.1f} mm, 最大 {np.max(err_leg)*1000:.1f} mm")

    # ---------- 5. CSV ----------
    jn = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, i) for i in range(model.njnt)]
    adr = {nm: model.jnt_qposadr[i] for i, nm in enumerate(jn)}
    miss = [n for n in JOINT_NAMES if n not in adr]
    if miss:
        raise RuntimeError(f"G1 缺少关节 {miss}")

    rows = np.zeros((T, 36))
    for f in range(T):
        q = q_out[f]
        rows[f, 0:3] = q[0:3]
        rows[f, 3:7] = [q[4], q[5], q[6], q[3]]
        rows[f, 7:] = [q[adr[n]] for n in JOINT_NAMES]
    np.savetxt(a.output_csv, rows, delimiter=",", fmt="%.6f")

    print(f"[5/5] 写出 {a.output_csv}  形状={rows.shape}  耗时 {time.time()-t0:.1f}s")
    print(f"      基座高度 {rows[:,2].min():.3f}~{rows[:,2].max():.3f} m")
    print(f"      关节角 [{rows[:,7:].min():.3f}, {rows[:,7:].max():.3f}] rad")


if __name__ == "__main__":
    main()
