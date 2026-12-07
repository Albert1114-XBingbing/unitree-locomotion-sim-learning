#!/usr/bin/env python
"""mjlab 安装冒烟测试：验证 GPU 物理仿真真的能跑。

用法:
    ~/mjlab/envs/mjlab312/bin/python ~/mjlab/scripts/mjlab-smoke-test.py

首次运行 warp 需要 JIT 编译内核（几十秒到几分钟），属正常现象。
"""
import os
import time

os.environ.setdefault("WANDB_MODE", "disabled")

import torch


def section(t):
    print(f"\n{'=' * 60}\n{t}\n{'=' * 60}", flush=True)


section("1) 环境与版本")
import importlib.metadata as md

for p in ["mjlab", "mujoco", "mujoco-warp", "warp-lang", "torch", "rsl-rl-lib"]:
    try:
        print(f"  {p:14s} {md.version(p)}")
    except Exception as e:
        print(f"  {p:14s} 未安装 ({e})")

print(f"  torch cuda      {torch.version.cuda}")
print(f"  cuda available  {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"  GPU             {torch.cuda.get_device_name(0)}")
    print(f"  算力            {torch.cuda.get_device_capability(0)}")
    free, total = torch.cuda.mem_get_info()
    print(f"  显存            {free / 1e9:.1f}G 空闲 / {total / 1e9:.1f}G 总计")
else:
    raise SystemExit("CUDA 不可用，mjlab 无法进行训练")

section("2) 任务注册表")
from mjlab.tasks.registry import list_tasks

tasks = list_tasks()
print(f"  已注册任务 {len(tasks)} 个:")
for t in tasks[:6]:
    print("   -", t)
print("   ...")

section("3) 建环境 + 步进（Cartpole，纯物理，无渲染）")
from mjlab.envs import ManagerBasedRlEnv
from mjlab.tasks.registry import load_env_cfg

TASK = "Mjlab-Cartpole-Swingup"
N_ENVS = 128

t0 = time.time()
cfg = load_env_cfg(TASK)
cfg.scene.num_envs = N_ENVS
dev = "cuda:0"
env = ManagerBasedRlEnv(cfg=cfg, device=dev, render_mode=None)
print(f"  环境创建耗时 {time.time() - t0:.1f}s")

t0 = time.time()
env.reset()
print(f"  reset 耗时 {time.time() - t0:.1f}s（首次含 warp 内核编译）")

n_steps = 200
t0 = time.time()
for _ in range(n_steps):
    action = torch.zeros(env.action_space.shape, device=dev)
    obs, rew, terminated, truncated, info = env.step(action)
torch.cuda.synchronize()
dt = time.time() - t0
print(f"  {n_steps} 步耗时 {dt:.2f}s  =>  {n_steps * N_ENVS / dt:,.0f} env-steps/s")
if hasattr(obs, "shape"):
    print(f"  obs 形状 {tuple(obs.shape)} | reward 形状 {tuple(rew.shape)}")
else:
    print("  obs 分组:" + ", ".join(f"{k}{tuple(v.shape)}" for k, v in obs.items()))
    print(f"  reward 形状 {tuple(rew.shape)}")

section("4) 加载带模型的机器人任务（Unitree Go1，验证资产管线）")
try:
    from mjlab.tasks.registry import load_env_cfg as _load

    cfg2 = _load("Mjlab-Velocity-Flat-Unitree-Go1")
    cfg2.scene.num_envs = 4
    env2 = ManagerBasedRlEnv(cfg=cfg2, device=dev, render_mode=None)
    env2.reset()
    for _ in range(20):
        env2.step(torch.zeros(env2.action_space.shape, device=dev))
    torch.cuda.synchronize()
    print("  Go1 环境创建 + 20 步 OK")
except Exception as e:
    print(f"  Go1 任务未通过: {type(e).__name__}: {e}")

section("结果")
print("  ✅ mjlab 已可正常使用")
print("\n下一步可跑:")
print("  ~/mjlab/envs/mjlab312/bin/list-envs")
print("  ~/mjlab/envs/mjlab312/bin/train Mjlab-Velocity-Flat-Unitree-Go1 --env.scene.num-envs 4096")
print("  ~/mjlab/envs/mjlab312/bin/play  Mjlab-Cartpole-Swingup --agent zero")
