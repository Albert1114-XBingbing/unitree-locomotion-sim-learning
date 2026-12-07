# 宇树机器人模型索引

这里**不存文件**，只是一层软链接，方便从一个地方看到工作区里所有的宇树机体。
真实资产在 mjlab 仓库里，由 git 管理：

```
mjlab/repos/unitree_rl_mjlab/src/assets/robots/unitree_*
```

改模型请去上面这个目录改（或改上游仓库），不要在这里放副本，避免两份文件漂移。

## 机体一览

| 入口 | 机型 | 自由度 | 机器人 MJCF | 完整场景（带执行器） |
|---|---|---|---|---|
| `g1/` | G1 人形（29 dof） | 29 | `xmls/g1.xml` | `xmls/scene_g1.xml` |
| `g1/` | G1 人形（23 dof） | 23 | `xmls/g1_23dof.xml` | `xmls/scene_g1_23dof.xml` ※ |
| `h1_2/` | H1-2 人形 | 27 | `xmls/h1_2.xml` | `xmls/scene_h1_2.xml` |
| `h2/` | H2 人形 | 29 | `xmls/h2.xml` | `xmls/scene_h2.xml` |
| `h2x/` | H2x 人形 | 29 | `xmls/h2x.xml` | — |
| `r1/` | R1 人形 | 24 | `xmls/r1.xml` | — |
| `go2/` | Go2 四足 | 12 | `xmls/go2.xml` | `xmls/scene_go2.xml` |
| `a2/` | A2 四足 | 12 | `xmls/a2.xml` | `xmls/scene_a2.xml` |
| `as2/` | AS2 四足 | 12 | `xmls/as2.xml` | — |

- 每个机体的 `xmls/assets/` 里是 STL 网格（MJCF 用 `meshdir="assets"` 引用）。
- `scene_*.xml` 自带 actuator，适合直接看：

  ```bash
  python -m mujoco.viewer --mjcf=models/g1/xmls/scene_g1.xml
  ```

  代码里不引用这些 scene 文件，训练用的是各机体的 `*_constants.py`（`mujoco.MjSpec.from_file`）。

※ 已知不一致：`scene_g1_23dof.xml` 的关节数实际是 29 个（上游复制 scene_g1 时留下的），
要 23 dof 请用 `g1_23dof.xml` 配合 `g1_23dof_constants.py`。

## 在代码里怎么用

mjlab 通过 `src/assets/robots/unitree_*/*_constants.py` 注册每个机体，例如：

- `unitree_g1/g1_constants.py` → `G1_XML`、`G1_ACTION_SCALE`
- `unitree_go2/go2_constants.py` → `GO2_XML`、`GO2_ACTION_SCALE`
- ……其余同理，导入入口是 `src/assets/robots/__init__.py`

任务侧的名字是 `Mjlab-*-Unitree-<机型>`，可用
`mjlab/envs/mjlab312/bin/list-envs` 查看。

## Isaac Lab 那一侧

`isaaclab/` 里**没有本地模型文件**，只注册了配置：

- `isaaclab/isaaclab/source/isaaclab_assets/isaaclab_assets/robots/unitree.py`（只有 `UnitreeG1`）
- `mjlab/repos/unitree_rl_lab/source/unitree_rl_lab/unitree_rl_lab/assets/robots/unitree.py`
  （`UnitreeUrdfFileCfg` / `UnitreeUsdFileCfg`，引用仓库或远程 USD）

USD 资产首次运行时从 Nucleus 远程拉取，不进这个工作区。

## 非宇树资产

`mjlab/repos/TienKung-Lab/legged_lab/assets/tienkung2_lite/` 是天工 2 Lite，
属于参考项目，不在本索引内。
