#!/usr/bin/env bash
# collect_run.sh —— 把一次训练的输出目录，整理成 results/ 下可入库的成果包
#
# 用法：
#   ./scripts/collect_run.sh <训练输出目录> <标签> ["完整训练命令"]
#
# 例：
#   ./scripts/collect_run.sh ~/桌面/simulation/mjlab/logs/rsl_rl/unitree_go2_flat/2026-12-08_10-30-00_go2run \
#       go2-run-flat_4096env "train Unitree-GO2-Flat --env.scene.num-envs 4096"
#
# 做四件事：复制 params 配置、存档代码 diff、挑最新一个 model_*.pt、生成 README 模板。

set -euo pipefail

RUN_DIR="${1:-}"
TAG="${2:-}"
CMD_STR="${3:-}"

if [[ -z "$RUN_DIR" || -z "$TAG" ]]; then
    sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
fi

RUN_DIR="$(realpath "$RUN_DIR")"
[[ -d "$RUN_DIR" ]] || { echo "错误：目录不存在：$RUN_DIR"; exit 1; }

# 标签清洗：把路径分隔符和空格换成 -（保留中文，UTF-8 安全）
TAG="$(printf '%s' "$TAG" | sed 's#[/: ]#-#g')"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/results/$(date +%F)_${TAG}"

if [[ -e "$DEST" ]]; then
    echo "错误：$DEST 已存在，换个标签或先删掉旧目录。"
    exit 1
fi
mkdir -p "$DEST/params"

echo "==> 归档到：$DEST"

# 1. 配置（rsl_rl 会落盘 agent.yaml / env.yaml；没有就跳过）
shopt -s nullglob
cfgs=("$RUN_DIR"/params/*.yaml "$RUN_DIR"/*.yaml)
if [[ ${#cfgs[@]} -gt 0 ]]; then
    cp -t "$DEST/params" "${cfgs[@]}"
    echo "    ✓ 配置 ${#cfgs[@]} 个"
else
    echo "    ! 没找到 params/*.yaml（这个目录是 rsl_rl 的输出吗？）"
fi

# 2. 代码改动（rsl_rl 会把训练时所用仓库的 git diff 存到 <run>/git/*.diff）
diffs=("$RUN_DIR"/git/*.diff "$RUN_DIR"/*.diff)
if [[ ${#diffs[@]} -gt 0 ]]; then
    cat "${diffs[@]}" > "$DEST/code.diff"
    echo "    ✓ 代码 diff $(wc -l < "$DEST/code.diff") 行"
else
    echo "    · 没有 code.diff（上游仓库未改动，或没有开启 git 记录）"
fi

# 3. 最新一个权重 → policy.pt（只留一个！）
newest_pt="$(find "$RUN_DIR" -maxdepth 1 -name 'model_*.pt' -printf '%T@ %p\n' 2>/dev/null \
             | sort -n | tail -1 | cut -d' ' -f2- || true)"
if [[ -n "$newest_pt" && -f "$newest_pt" ]]; then
    size_mb=$(( $(stat -c%s "$newest_pt") / 1024 / 1024 ))
    if (( size_mb >= 100 )); then
        echo "    ✗ $(basename "$newest_pt") 有 ${size_mb} MB，超过 GitHub 100 MB 硬上限，已跳过。"
        echo "      请传到 GitHub Release，或先用 torch.save 把模型转成 fp16 / 去掉 optimizer 再存。"
    elif (( size_mb >= 50 )); then
        echo "    ! $(basename "$newest_pt") 有 ${size_mb} MB（>50 MB 会告警），仍已复制为 policy.pt"
        cp "$newest_pt" "$DEST/policy.pt"
    else
        cp "$newest_pt" "$DEST/policy.pt"
        echo "    ✓ $(basename "$newest_pt") → policy.pt（${size_mb} MB）"
    fi
else
    echo "    · 没找到 model_*.pt"
fi

# 4. tfevents：小于 20 MB 归档（可直接被 tensorboard 读），大于则只留文件名提示
events=("$RUN_DIR"/events.out.tfevents.*)
if [[ ${#events[@]} -gt 0 ]]; then
    ev="${events[0]}"
    ev_mb=$(( $(stat -c%s "$ev") / 1024 / 1024 ))
    if (( ev_mb < 20 )); then
        cp "$ev" "$DEST/"
        echo "    ✓ tfevents ${ev_mb} MB（tensorboard --logdir results/ 可直接看）"
    else
        echo "    ! tfevents ${ev_mb} MB 偏大，未复制。看曲线用："
        echo "      tensorboard --logdir $RUN_DIR"
    fi
fi

# 5. 训练命令
if [[ -n "$CMD_STR" ]]; then
    printf '%s\n' "$CMD_STR" > "$DEST/cmd.txt"
    echo "    ✓ cmd.txt"
else
    printf '# 把这次训练用的命令补在这里（从终端历史里复制）\n' > "$DEST/cmd.txt"
    echo "    · cmd.txt 已建空壳，请手动补命令"
fi

# 6. README 模板（已存在则不覆盖）
if [[ ! -f "$DEST/README.md" ]]; then
    cat > "$DEST/README.md" <<EOF
# $(date +%F) ${TAG}

## 目标
（一句话：这次想验证什么？例如"把 Go2 的 target velocity 上限提到 6 m/s 看会不会摔"）

## 改动
- 场景/地形：
- 奖励项：
- 超参：见 \`params/agent.yaml\`（环境数、学习率、迭代数都在里面）

## 结果
- 训练迭代：
- 最终 mean reward：
- 最快速度 / 最高台阶：
- 现象与问题：

## 结论与下一步
- 保留 / 回退：
- 下次要试：

## 复现
\`\`\`bash
$(cat "$DEST/cmd.txt" 2>/dev/null || echo "# 待补")
\`\`\`

原始输出目录：\`$RUN_DIR\`
EOF
    echo "    ✓ README.md 模板已生成（记得手写结论）"
fi

echo
echo "==> 下一步："
echo "    1) 编辑 $DEST/README.md 补上结论"
echo "    2) cd $ROOT && git add results/ && git commit -m \"exp: ${TAG}\" && git push"
du -sh "$DEST" 2>/dev/null | sed 's/^/    归档体积：/'
