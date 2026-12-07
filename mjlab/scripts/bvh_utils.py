"""BVH 解析 + 正向运动学（不依赖第三方 BVH 库）。

LAFAN1 的 BVH 约定：Y 轴向上，单位为厘米，根节点 Hips 带 6 通道
（Xposition Yposition Zposition + Zrotation Yrotation Xrotation），
其余关节各 3 个旋转通道。

用法（自检）：
    python bvh_utils.py <file.bvh>
"""

from __future__ import annotations

import numpy as np


class BVH:
    def __init__(self, path: str):
        self.path = path
        self.joints: list[dict] = []   # {name, parent, offset, channels}
        self.frames: np.ndarray | None = None
        self.frame_time: float = 0.0
        self._parse()

    # ---------- 解析 ----------
    def _parse(self):
        with open(self.path, "r", errors="ignore") as f:
            lines = f.readlines()

        stack: list[int] = []
        i = 0
        n = len(lines)
        while i < n:
            raw = lines[i].strip()
            if raw.startswith("MOTION"):
                i += 1
                break
            if raw.startswith("ROOT") or raw.startswith("JOINT"):
                name = raw.split()[1]
                # 下一行 {
                i += 1
                while i < n and lines[i].strip() == "":
                    i += 1
                assert lines[i].strip() == "{", f"期望 '{{' 在 {name} 后"
                i += 1
                offset, channels = self._read_body(lines, i)
                i = self._skip_body(lines, i)
                self.joints.append({
                    "name": name,
                    "parent": stack[-1] if stack else -1,
                    "offset": offset,
                    "channels": channels,
                })
                stack.append(len(self.joints) - 1)
            elif raw == "}":
                if stack:
                    stack.pop()
                i += 1
            else:
                i += 1

        # MOTION 段
        while i < n and not lines[i].strip():
            i += 1
        nframes = int(lines[i].split()[1]); i += 1
        self.frame_time = float(lines[i].split()[2]); i += 1
        data = []
        for j in range(i, n):
            s = lines[j].strip()
            if not s:
                continue
            data.append([float(x) for x in s.split()])
        self.frames = np.asarray(data, dtype=np.float64)
        assert len(self.frames) == nframes, f"帧数不符 {len(self.frames)} != {nframes}"

    @staticmethod
    def _read_body(lines, i):
        """读 OFFSET / CHANNELS（只看当前层，遇到 JOINT 停）。"""
        offset = np.zeros(3)
        channels: list[str] = []
        n = len(lines)
        while i < n:
            s = lines[i].strip()
            if s.startswith("OFFSET"):
                offset = np.array([float(x) for x in s.split()[1:4]])
                i += 1
            elif s.startswith("CHANNELS"):
                parts = s.split()
                channels = parts[2:2 + int(parts[1])]
                i += 1
            else:
                break
        return offset, channels

    @staticmethod
    def _skip_body(lines, i):
        """跳过 End Site 等，回到下一个同级/上级关键字。"""
        n = len(lines)
        while i < n:
            s = lines[i].strip()
            if s.startswith("JOINT") or s.startswith("ROOT") or s == "}":
                return i
            if s.startswith("End Site"):
                # 跳过其 {} 块
                while i < n and lines[i].strip() != "{":
                    i += 1
                depth = 0
                while i < n:
                    t = lines[i].strip()
                    if t == "{":
                        depth += 1
                    elif t == "}":
                        depth -= 1
                        if depth == 0:
                            i += 1
                            break
                    i += 1
                continue
            i += 1
        return i

    # ---------- 属性 ----------
    @property
    def joint_names(self) -> list[str]:
        return [j["name"] for j in self.joints]

    @property
    def n_joints(self) -> int:
        return len(self.joints)

    @property
    def fps(self) -> float:
        return 1.0 / self.frame_time

    def channel_layout(self) -> list[tuple[int, str, int]]:
        """返回 [(joint_idx, channel_name, column_offset)]，并给出总列数。"""
        layout = []
        col = 0
        for ji, j in enumerate(self.joints):
            for c in j["channels"]:
                layout.append((ji, c, col))
                col += 1
        return layout


def _rot(axis: str, deg: float) -> np.ndarray:
    a = np.deg2rad(deg)
    c, s = np.cos(a), np.sin(a)
    if axis == "X":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "Y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def fk(bvh: BVH, scale: float = 0.01):
    """正向运动学。

    返回：
      pos: (T, J, 3) 世界坐标（米）
      rot: (T, J, 3, 3) 世界旋转
    """
    T = bvh.frames.shape[0]
    J = bvh.n_joints

    # 每个关节的列位置（旋转/位移通道）
    chan_col: dict[tuple[int, str], int] = {}
    for ji, c, col in bvh.channel_layout():
        chan_col[(ji, c)] = col

    pos = np.zeros((T, J, 3))
    rot = np.zeros((T, J, 3, 3))

    for t in range(T):
        row = bvh.frames[t]
        for ji, j in enumerate(bvh.joints):
            # 局部旋转：按通道顺序左乘
            R = np.eye(3)
            for c in j["channels"]:
                if c.endswith("rotation"):
                    ang = row[chan_col[(ji, c)]]
                    R = R @ _rot(c[0], ang)

            # 局部平移
            tr = j["offset"].copy()
            for c, ax in (("Xposition", 0), ("Yposition", 1), ("Zposition", 2)):
                if (ji, c) in chan_col:
                    tr[ax] = row[chan_col[(ji, c)]]

            p = j["parent"]
            if p < 0:
                rot[t, ji] = R
                pos[t, ji] = tr * scale
            else:
                rot[t, ji] = rot[t, p] @ R
                pos[t, ji] = pos[t, p] + rot[t, p] @ (tr * scale)
    return pos, rot


if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else (
        "/home/xuchaohui/桌面/simulation/mjlab/data/lafan1/bvh/dance1_subject1.bvh")
    b = BVH(path)
    print(f"文件      {path}")
    print(f"关节数    {b.n_joints}: {b.joint_names}")
    print(f"帧数      {b.frames.shape[0]}  fps={b.fps:.1f}  时长={b.frames.shape[0]/b.fps:.1f}s")
    print(f"通道数    {b.frames.shape[1]}")

    pos, rot = fk(b, scale=0.01)
    names = b.joint_names
    hi = names.index("Hips")
    lf = names.index("LeftFoot")
    rf = names.index("RightFoot")
    ltoe = names.index("LeftToe")

    print("\n--- 世界坐标自检（米）---")
    print(f"Hips 高度   min={pos[:,hi,1].min():.3f} mean={pos[:,hi,1].mean():.3f} max={pos[:,hi,1].max():.3f}")
    print(f"左脚高度    min={pos[:,lf,1].min():.3f} mean={pos[:,lf,1].mean():.3f}")
    print(f"右脚高度    min={pos[:,rf,1].min():.3f} mean={pos[:,rf,1].mean():.3f}")
    print(f"脚趾最低    {min(pos[:,ltoe,1].min(), pos[:,names.index('RightToe'),1].min()):.3f}")
    leg = np.linalg.norm(pos[:, hi] - pos[:, lf], axis=-1)
    print(f"髋-踝距离   min={leg.min():.3f} mean={leg.mean():.3f} max={leg.max():.3f}")
    # 站姿检查：第 0 帧各关节高度
    print("\n第0帧关节高度(米):")
    for nm in ["Hips", "Spine2", "Head", "LeftUpLeg", "LeftLeg", "LeftFoot",
               "RightUpLeg", "RightLeg", "RightFoot", "LeftArm", "LeftHand"]:
        k = names.index(nm)
        print(f"  {nm:14s} {pos[0,k,1]:.3f}")
