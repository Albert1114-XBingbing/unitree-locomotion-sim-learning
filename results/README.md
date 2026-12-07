# results/ —— 训练成果归档区

这里**只放精选成果**，不是训练日志的完整拷贝。目标：任何时候翻出来，
都能说明"这版策略是什么、跑得怎么样、怎么复现、权重在哪"。

## 目录约定

```
results/
├─ README.md                                # 本文件
├─ patches/                                 # 对上游 repos/ 的改动（git diff 存成 .patch）
└─ 2026-12-08_go2-run-flat_4096env/         # 一次实验一个目录：日期_任务_关键参数
   ├─ README.md                             # 目标 / 改动 / 结果 / 结论（手写，最重要）
   ├─ cmd.txt                               # 完整训练命令，能原样再跑
   ├─ params/                               # agent.yaml + env.yaml（rsl_rl 自动落盘）
   ├─ code.diff                             # 本次实验相对上游的代码改动
   ├─ metrics.csv                           # 曲线数据（小，直接 git）
   ├─ policy.pt                             # 只留一个最好的权重（Git LFS）
   └─ video.mp4                             # 演示视频（Git LFS；大的传 Release）
```

## 三条纪律

1. **一次实验一个目录**，命名带日期，按名字排序就是时间线。
2. **`README.md` 必须手写**。哪怕只写三行：这次改了什么、reward 曲线到多少、能不能上台阶。
   三个月后你只会记得这个文件，不会记得 `model_5000.pt` 是哪个版本。
3. **权重只留一个**。`model_10000.pt` 和 `model_20000.pt` 都传上去，仓库很快就会变成几十 G。

## 收集脚本

训练目录里的中间产物（几十个 `model_*.pt`、几百 MB 的 tfevents）不要手动挑：

```bash
cd ~/桌面/simulation
./scripts/collect_run.sh <训练输出目录> <标签> ["训练命令"]
```

例：

```bash
./scripts/collect_run.sh \
  ~/桌面/simulation/mjlab/logs/rsl_rl/unitree_go2_flat/2026-12-08_10-30-00_go2run \
  go2-run-flat_4096env \
  "train Unitree-GO2-Flat --env.scene.num-envs 4096 --agent.max-iterations 3000"
```

脚本会把 `params/`、`git/` 里的 diff、最新的一个 `model_*.pt`、tfevents 复制到
`results/<日期>_<标签>/`，并生成 `README.md` 模板和 `cmd.txt`。
之后你只需要手写 README 里的"结论"，然后：

```bash
git add results/
git commit -m "exp: Go2 快跑 flat 场景 3000 迭代，最高 6.2 m/s"
git push
```

## 体积红线

- 单个 `.pt` 建议 ≤ 50 MB，硬上限 100 MB（GitHub 拒绝更大的）
- 视频 > 20 MB 就传 GitHub Release（仓库右栏 Releases → Draft a new release → 上传附件），
  `results/<run>/README.md` 里贴链接，然后把本地 mp4 从 results/ 移除
- 归档后 `du -sh results/` 应该只有几十 MB 量级
