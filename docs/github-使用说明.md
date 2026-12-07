# 在 Ubuntu 上建 GitHub 仓库（从零到推送成功）

> 面向：Ubuntu 22.04 + 已经有一个本地项目目录（就是本工作区 `~/桌面/simulation`）
> 目标：把这台电脑上的仿真工程，变成一个能持续备份、能和别人协作、能写进简历的 GitHub 仓库。
> 写这份文档时在你机器上实测过：git 2.34.1 ✅、git-lfs 3.0.2 ✅、gh 未安装（可选）、
> `github.com` 网页 7 秒可达（偏慢但能用）、SSH 的 22 与 443 端口都通 ✅。

---

## 0. 先建立心智模型：4 个地方 + 5 步动作

**4 个地方**（后面所有命令都在动这 4 个地方）：

```
① 工作区（你正在编辑的文件）
      ~/桌面/simulation/**
             │  git add        ↑ git restore / git checkout
             ▼                 │
② 暂存区（stage / index，"这次要提交哪些改动"的清单）
             │  git commit
             ▼
③ 本地仓库（.git 目录，有完整历史，离线可用）
             │  git push       ↑ git fetch / git pull
             ▼
④ 远程仓库（GitHub 服务器上的那份）
```

记住一句话：**add 是把改动放进"待发货清单"，commit 是本地拍一张快照，push 才是发到 GitHub。**
很多人以为 `git add` 就上传了 —— 不是。只有 `push` 才出本机。

**5 步动作**（本文正文就按这 5 步走，每步做完都有"验证方法"）：

| 步 | 做什么 | 在哪做 | 一次性/每次 |
|---|---|---|---|
| 1 | 配置身份（user.name / user.email） | 本机终端 | 一次性 |
| 2 | 生成 SSH 密钥并加到 GitHub | 本机 + GitHub 网页 | 一次性 |
| 3 | 在 GitHub 网页创建一个**空**仓库 | 浏览器 | 每个项目一次 |
| 4 | 本地 `git init` → `add` → `commit` | 本机终端 | 每个项目一次 |
| 5 | `remote add` → `push -u` | 本机终端 | 每个项目一次 |

之后日常只有一条循环：`git add -A && git commit -m "..." && git push`。

> 为什么用 SSH 而不是账号密码？GitHub 从 2021 年起禁止了 HTTPS 的用户名+密码推送。
> HTTPS 现在只能用 Personal Access Token（PAT），要定期续期、还要管起来别泄露。
> SSH 密钥配一次，之后 `git push` 什么都不用输，是个人项目最省事的路子。

---

## 1. 确认工具链（30 秒）

```bash
git --version          # 期望：git version 2.34.1（你的机器已是这个版本，够用）
git lfs version        # 期望：git-lfs/3.0.2（已装，后面存 .pt/.mp4 要用）
```

如果 `git` 都没有（新机器）：

```bash
sudo apt update && sudo apt install -y git git-lfs
```

`gh`（GitHub 官方命令行）**不是必需**。它只是让"建仓库"少点几次网页，装它反而多一步。
真想装（Ubuntu 22.04 自带源里没有，要用官方源）：

```bash
(type -p wget >/dev/null || sudo apt install wget -y) \
&& sudo mkdir -p -m 755 /etc/apt/keyrings \
&& wget -qO- https://cli.github.com/packages/githubcli-archive-keyring.gpg \
   | sudo tee /etc/apt/keyrings/githubcli-archive-keyring.gpg >/dev/null \
&& sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg \
&& echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
   | sudo tee /etc/apt/sources.list.d/github-cli.list >/dev/null \
&& sudo apt update && sudo apt install gh -y
```

本文主线不依赖 `gh`，第 9 节给出"用 gh 一条命令建仓"的捷径。

---

## 2. 配置提交身份（一次性）

Git 每次 commit 都要把"作者"写进历史，所以必须告诉它你是谁。**必须做，否则 commit 直接报错。**

```bash
git config --global user.name  "Xu Chaohui"          # 换成你的名字，英文或拼音
git config --global user.email "你的GitHub邮箱"        # 重要：见下方说明
```

### 邮箱怎么填？两种都行，推荐第二种

**A. 填你注册 GitHub 的邮箱** —— 好处是 GitHub 会把 commit 正确归属到你的头像，
贡献度小绿格也会亮。坏处是公开仓库会暴露真实邮箱。

**B. 填 GitHub 的隐私邮箱**（推荐，公开仓库用它）：
在浏览器打开 <https://github.com/settings/emails>，勾选
`Keep my email addresses private`，页面上会显示一个形如
`12345678+你的用户名@users.noreply.github.com` 的地址，把它填进去。
它同样能正确归属到你的账号，且不暴露真实邮箱。

### 顺手配 3 个让生活更舒服的选项

```bash
# 中文文件名不要显示成 "\346\241\214\351\235\242" 这种八进制转义
git config --global core.quotepath false
# 以后 git init 默认分支叫 main（跟 GitHub 一致，省得改名）
git config --global init.defaultBranch main
# 终端里给 git 输出上色
git config --global color.ui auto
```

### 验证

```bash
git config --global --list
# 期望能看到：
# user.name=Xu Chaohui
# user.email=12345678+xxx@users.noreply.github.com
# core.quotepath=false
# init.defaultbranch=main
```

> 常见坑：`user.email` 填错（比如漏了 `.com`）不会立刻报错，但 GitHub 上显示成
> "未验证作者"的灰色头像。填完可以用 `git log -1 --format='%an <%ae>'` 回头检查。

---

## 3. 生成 SSH 密钥并交给 GitHub（一次性，最关键的一步）

SSH 密钥是一对文件：**私钥**留在你电脑上（相当于钥匙），**公钥**贴到 GitHub（相当于锁）。
私钥永远不要发给任何人、不要提交进仓库。

### 3.1 生成密钥（三次回车）

```bash
ssh-keygen -t ed25519 -C "你的GitHub邮箱"
```

会依次问三个问题，**全部直接回车**：

```
Generating public/private ed25519 key pair.
Enter file in which to save the key (/home/xuchaohui/.ssh/id_ed25519):      ← 回车（用默认路径）
Enter passphrase (empty for no passphrase):                                 ← 回车（不设密码，方便）
Enter same passphrase again:                                                ← 回车
```

不设 passphrase 的代价：别人拿到你电脑上的私钥文件就能推你的仓库。个人笔记本上可以接受；
如果做的是敏感工作，设了 passphrase 后每次 push 输一次也行。

生成的两个文件：

| 文件 | 是什么 | 能不能外传 |
|---|---|---|
| `~/.ssh/id_ed25519` | **私钥** | ❌ 绝对不能 |
| `~/.ssh/id_ed25519.pub` | 公钥（贴 GitHub 用的） | ✅ 可以公开 |

```bash
ls -l ~/.ssh/id_ed25519*          # 权限应为 -rw-------（600）
chmod 700 ~/.ssh && chmod 600 ~/.ssh/id_ed25519   # 顺手确保权限正确，权限太宽 ssh 会拒绝使用
```

### 3.2 复制公钥内容

```bash
cat ~/.ssh/id_ed25519.pub
```

输出是一整行，形如：

```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI...很长... 你的GitHub邮箱
```

**整行全部复制**（从 `ssh-ed25519` 开始，到结尾邮箱为止，一个字符都别少、别换行）。
在终端里选中复制不顺手的话，用这条命令直接进剪贴板（Ubuntu 桌面）：

```bash
xclip -selection clipboard < ~/.ssh/id_ed25519.pub   # 没装就先 sudo apt install xclip
```

### 3.3 贴到 GitHub

1. 浏览器打开 <https://github.com/settings/keys>（右上头像 → Settings → SSH and GPG keys）
2. 点绿色按钮 **New SSH key**
3. **Title**：填一台机器的名字，比如 `xuchaohui-ubuntu-5060`（以后多台机器时能分清是哪台）
4. **Key type**：保持 `Authentication Key`
5. **Key**：粘贴刚才那一整行公钥
6. 点 **Add SSH key**（可能要输一次 GitHub 密码确认）

### 3.4 验证（这一步必须看到成功提示再往下）

```bash
ssh -T git@github.com
```

第一次连接会问：

```
The authenticity of host 'github.com (140.82.xx.xx)' can't be established.
ED25519 key fingerprint is SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU.
Are you sure you want to continue connecting (yes/no/[fingerprint])?
```

输入 `yes` 回车（这是确认对面确实是 GitHub，只问一次）。

成功时输出：

```
Hi 你的用户名! You've successfully authenticated, but GitHub does not provide shell access.
```

注意两件事：
- 出现 `Hi xxx!` 就是**成功**，即使这条命令的退出码是 1（GitHub 不提供 shell，属正常）。
- 出现 `Permission denied (publickey)` 就是**失败**，99% 是公钥没贴对/没贴全，回 3.2 重来。

### 3.5 如果卡住/超时（国内网络常见，你的机器现在不用，但以后换网可能要）

症状：`ssh -T git@github.com` 卡在那里不动，最后 `Connection timed out`。
原因：公司/校园网封了 22 端口。**改用 GitHub 的 443 端口 SSH 服务**：

```bash
cat >> ~/.ssh/config <<'CFG'
Host github.com
  HostName ssh.github.com
  Port 443
  User git
CFG
chmod 600 ~/.ssh/config
ssh -T git@github.com        # 再试一次，应该同样出现 Hi xxx!
```

以后想还原就编辑 `~/.ssh/config` 删掉那 4 行。

> 另一个选择：走 HTTPS + PAT（token），但每次新机器都要重新配 credential helper，
> 而且 token 泄露风险更高。你已经把 SSH 打通了，就别折腾了。

---

## 4. 在 GitHub 网页创建**空**仓库（每个项目一次）

1. 浏览器打开 <https://github.com/new>
2. **Repository name**：`unitree-locomotion-sim`（建议全小写、用连字符，别用中文和空格）
   —— GitHub 域名里会出现这个名字，中文会被转义成一串 `%E5%AD%97`，很难看。
3. **Description**：`Unitree Go2 / G1 强化学习运动控制：walk → trot → run → 复杂地形`
4. **Public / Private**：训练阶段的仓库建议 **Private**。
   - Private：代码别人看不到，安全；以后想公开，Settings 里一键改 Public。
   - Public：适合最后整理成作品集，但注意别把个人信息、内部资料、别人的代码原样传上去。
5. **⚠️ 三个勾选框全部不要勾**：`Add a README file`、`Add .gitignore`、`Choose a license`。
   全部留空 → 得到一个"空仓库"。
   **为什么必须空？** 因为一旦 GitHub 上有了 README 文件，你本地 push 时就会出现
   "两边的历史没关系"（`Updates were rejected because the remote contains work that you do not have locally`），
   新手在这一步卡住的比例最高。空仓库 + 本地已有文件，是最顺的组合。
6. 点 **Create repository**
7. 创建完页面会显示一堆命令。**只看 SSH 那一段**，记下你的仓库地址，形如：

```
git@github.com:你的用户名/unitree-locomotion-sim.git
```

> 如果你先按了 HTTPS 标签看到的 `https://github.com/...`，也能用，但每次 push 要 PAT，别用。

---

## 5. 本地：初始化 → 提交 → 推送（每个项目一次）

### 5.1 先放 `.gitignore`，再 `git init`（顺序很重要）

**这一步的顺序错了会很痛苦**：如果先 `git add .` 把 45 G 环境加进去，再想撤回来，
`git rm -r --cached` 要跑很久，.git 目录也可能已经撑爆。

本工作区的 `.gitignore` 和 `.gitattributes` 我已经按你的目录结构写好了（见第 6 节说明），
你只需要确认它们在：

```bash
cd ~/桌面/simulation
ls -l .gitignore .gitattributes
```

### 5.2 初始化本地仓库

```bash
cd ~/桌面/simulation
git init                 # 输出：Initialized empty Git repository in /home/xuchaohui/桌面/simulation/.git/
git lfs install --local  # 只对本仓库启用 LFS（.pt/.mp4 走大文件通道），不改全局配置
git status               # 看看待提交清单：应该只有 README/docs/results/scripts/models 等小文件
```

### 5.3 检查清单（**推送前必看**，这是安全闸门）

```bash
# ① 待提交文件数量：应该在 100 个以内
git add -A
git status --short | wc -l

# ② 有没有误入的大文件？按大小排前 10
git status --short | awk '{print $2}' | xargs -r du -h 2>/dev/null | sort -rh | head -10

# ③ 确认 .git 目录本身还不大（此时还没 commit，应该 < 1 MB）
du -sh .git
```

如果 ① 出现上千个文件，或者 ② 里有 `isaaclab/`、`.venv`、`miniconda3`、`*.npz` 之类，
**先停手**，说明 `.gitignore` 没生效，回到 5.1 检查文件名拼写（`.gitignore` 前面有点号）。

### 5.4 提交（在本地拍快照）

```bash
git commit -m "chore: 初始化仿真工作区（Isaac Lab 3.0 + mjlab 1.6 环境与文档）"
```

第一次 commit 成功会打印类似：

```
[main (root-commit) 3f9a1c2] chore: 初始化仿真工作区...
 87 files changed, 12345 insertions(+)
```

> 如果报 `Author identity unknown` / `Please tell me who you are`：
> 说明第 2 步没做或做漏了，执行
> `git config --global user.name "..."` 和 `git config --global user.email "..."` 后重新 commit。

### 5.5 关联远程仓库并首次推送

```bash
git remote add origin git@github.com:你的用户名/unitree-locomotion-sim.git
git remote -v                    # 确认 origin 的地址是你的仓库，且是 git@ 开头（SSH）
git push -u origin main
```

第一次 push 会问：

```
The authenticity of host 'github.com (140.82.xx.xx)' can't be established.
...
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes     ← 输 yes
```

成功输出：

```
Enumerating objects: 95, done.
Counting objects: 100% (95/95), done.
...
To github.com:你的用户名/unitree-locomotion-sim.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
```

`-u`（= `--set-upstream`）的作用：把本地 main 和远程 main 绑定，
**以后直接 `git push` / `git pull` 就行，不用再写 `origin main`**。

---

## 6. 验证：怎么确认真的成功了

```bash
# ① 远程地址对不对
git remote -v
# origin  git@github.com:你的用户名/unitree-locomotion-sim.git (fetch)
# origin  git@github.com:你的用户名/unitree-locomotion-sim.git (push)

# ② 本地历史
git log --oneline -5
# 3f9a1c2 (HEAD -> main, origin/main) chore: 初始化仿真工作区...

# ③ 本地和远程是否一致（关键：两边 commit 号必须相同）
git status
# 期望：On branch main / Your branch is up to date with 'origin/main'. / nothing to commit, working tree clean

# ④ 远程真的收到了
git ls-remote --heads origin
# 期望：<同一个 40 位 sha>  refs/heads/main
```

最后再刷新一下浏览器里的仓库页面，应该能看到 `README.md`、`docs/`、`scripts/` 等文件，
并且有 1 次 commit。**看到这些，仓库就算建成了。**

---

## 7. 大文件红线，以及"训练成果"到底该提交什么

### 7.1 三条硬规矩（违反就是推不上去）

| 规矩 | 数值 | 后果 |
|---|---|---|
| 单个文件 | **≤ 50 MB 建议，100 MB 硬上限** | 超过直接拒绝 push，报 `File ... is 105.00 MB; this exceeds GitHub's file size limit of 100.00 MB` |
| 整个仓库 | 建议 < 1 GB | 超过 clone/push 都变得很慢，网页也卡 |
| 单次 push | 建议 ≤ 2 GB | 超过可能被服务端中断，靠 LFS 或分次推 |

所以：**虚拟环境、checkpoint 全集、动捕原始数据、渲染视频，都不能直接进 git。**

你的工作区现在是 **45 G**（isaaclab 36 G + mjlab 9.6 G），里面有
25 G 的 `.venv`、6.9 G 的 conda 环境、489 M 的动捕数据。
如果误 `git add .`，`git commit` 会直接把磁盘写满、push 永远推不上去。

### 7.2 本仓库的忽略策略（哪些进、哪些不进）

已写进 `.gitignore`，逻辑是"**只留能看懂、能复现的东西**"：

| 路径 | 处理 | 原因 |
|---|---|---|
| `isaaclab/isaaclab/`（上游仓库 + .venv） | ❌ 忽略 | 25 G，且能用 `uv sync` 重装 |
| `isaaclab/.python/` `.cache/` `.tmp/` `.venv/` `logs/` | ❌ 忽略 | 缓存与运行时产物，可重建 |
| `isaaclab/activate.sh` `install.sh` `scripts/` `README.md` | ✅ 保留 | **这才是值钱的部分**：环境怎么装的、自检脚本 |
| `mjlab/envs/` `miniconda3/` `tmp/` `logs/` | ❌ 忽略 | 6.9 G conda 环境 + 缓存 |
| `mjlab/repos/` | ❌ 忽略 | 3 个上游 git 仓库，共 900 M；要改代码用 patch 方式记录（见 7.5） |
| `mjlab/data/` | ❌ 忽略 | 489 M 动捕数据，可从 LAFAN1 重新下载 |
| `mjlab/scripts/` `docs/` `README.md` | ✅ 保留 | 你的管线脚本和踩坑文档，最该备份 |
| `models/` 软链接 | ❌ 忽略（保留 `README.md`） | 软链接指向被忽略的 `repos/`，别人 clone 下来是断链，留索引即可 |
| `results/` | ✅ 保留 | 训练成果的**精选**存档，见 7.4 |
| `*.npz` `*.mp4` `*.stl` `*.usd*` | ❌ 默认忽略 | 大文件；`results/` 里的例外放行（走 LFS） |

效果：45 G 的目录，真正入库的只有约 **250 KB** 文档与脚本。
你可以随时 `du -sh .git` 验证 —— 仓库体积应该一直在几 MB 以内。

### 7.3 训练成果分五类，五种处理方式

| 类别 | 典型文件 | 体积 | 怎么进仓库 |
|---|---|---|---|
| ① 代码/配置 | 改过的 reward、`*_env_cfg.py`、`agent.yaml`、`env.yaml` | KB | **直接 git**，天然适合 |
| ② 训练曲线 | `events.out.tfevents.*`、导出的 `metrics.csv` | 几百 KB ~ 几 MB | 直接 git（tfevents > 5 MB 就只留 csv） |
| ③ 策略权重 | `model_5000.pt` | 5 ~ 30 MB | 只挑 **1 个**最好的，用 **Git LFS**（已配好） |
| ④ 演示视频 | `play.mp4` | 5 ~ 50 MB | 优先传 **GitHub Release**，README 里贴链接；或 LFS |
| ⑤ 原始数据 | LAFAN1 npz/bvh、USD、STL | 百 MB ~ G | **不进 git**，写清下载地址和转换脚本 |

核心原则：**仓库里存的是"结论 + 复现路径"，不是"全部中间产物"。**
GitHub 不是网盘，它更适合当"版本化的实验笔记本"。

### 7.4 `results/` 目录约定（我用脚本帮你收集）

每次实验结束后，把成果按下面的结构归档（脚本 `scripts/collect_run.sh` 会自动做）：

```
results/
└─ 2026-12-08_go2-run-flat_4096env/      # 日期_任务_关键参数
   ├─ README.md          # 这次实验：目标/改动/结果/结论（手写，最重要）
   ├─ metrics.csv        # 从 tensorboard 导出的曲线数据（小，直接 git）
   ├─ params/            # agent.yaml + env.yaml（复现用，必须留）
   ├─ policy.pt          # 只留一个最好的权重（走 LFS）
   ├─ video.mp4          # 演示视频（走 LFS，或传 Release 后删掉本地这份）
   └─ cmd.txt            # 完整训练命令，能原样再跑一遍
```

### 7.5 改了上游仓库代码怎么办（`mjlab/repos/` 被忽略了）

上游三个仓库（`unitree_rl_mjlab` / `unitree_rl_lab` / `TienKung-Lab`）是独立 git 仓库，
不纳入本仓库。但你改的 reward、地形、课程参数必须留痕，两种办法任选：

```bash
# 办法 A（推荐，轻量）：把改动存成 patch 文件，patch 本身是文本，直接入库
cd ~/桌面/simulation/mjlab/repos/unitree_rl_mjlab
git diff > ~/桌面/simulation/results/patches/$(date +%F)-my-changes.patch

# 办法 B：把改过的配置文件复制一份到 results/<run>/configs/ 下（脚本已自动做）
```

办法 A 的好处：别人（未来的你）拿到这个 patch，`git apply` 一下就能复现当时的环境。

---

## 8. 以后每天怎么用（真正的日常循环）

### 8.1 三步循环（记住这个就够了）

```bash
cd ~/桌面/simulation
git status                    # 1. 看自己改了啥
git add -A                    # 2. 全部放进待提交清单（也可以只 add 某个文件）
git commit -m "feat: Go2 快跑奖励加入速度跟踪项"   # 3. 本地快照
git push                      # 4. 发到 GitHub（配过 -u 后不用写 origin main）
```

### 8.2 commit message 写什么（别写 "update"）

推荐前缀（业界通用，`git log` 一眼能扫）：

| 前缀 | 用在 |
|---|---|
| `feat:` | 新功能，如新增快跑任务、新地形 |
| `fix:` | 修 bug，如奖励函数符号写反 |
| `exp:` | 一次实验结果（主题+结论），如 `exp: 3000 步后仍跳不上 15cm 台阶` |
| `docs:` | 只改文档 |
| `chore:` | 杂活，如整理目录、加 .gitignore |

### 8.3 常用命令速查

```bash
git status -s                 # 精简状态：M=改过 A=新增 ??=未跟踪
git diff                      # 看具体改了哪几行（还没 add 的）
git diff --cached             # 看已经 add 的将提交内容
git log --oneline --graph -10 # 最近 10 条历史，带分支图
git show HEAD                 # 看最近一次 commit 全貌
git remote -v                 # 远程地址
git branch -a                 # 所有分支

# —— 后悔药 ——
git restore 文件名             # 丢弃工作区对这个文件的修改（危险，不可恢复）
git restore --staged 文件名     # 只从暂存区撤下，保留文件改动
git commit --amend -m "新说明"  # 改最近一次的提交说明（还没 push 时安全）
git reset --soft HEAD~1       # 撤销最近一次 commit，改动留在暂存区
git push --force-with-lease   # 强制推送（仅在自己一个人的分支上用，别对 main 用）

# —— 实验分支（做快跑/地形时强烈建议）——
git switch -c exp/go2-fast-run   # 新建并切到实验分支
git switch main                  # 切回主线
git push -u origin exp/go2-fast-run   # 把实验分支也备份到 GitHub
```

> 为什么建议开分支：快跑、地形这两件事都会大量改奖励和地形参数。
> 在主线上一边改一边推，很快就不知道自己哪版是好的。
> 每试一个新想法就开一个 `exp/xxx` 分支，跑挂了直接切回 main，一点心理负担都没有。

### 8.4 改了文件但不想提交（临时）

```bash
git stash            # 把当前改动"暂存到抽屉"，工作区变干净
git stash list       # 看抽屉里有什么
git stash pop        # 取回来
```

---

## 9. 两条捷径（可选）

### 9.1 `gh` 一条命令建仓（装了 gh 之后）

```bash
gh auth login                                    # 选 GitHub.com → SSH → 浏览器登录
cd ~/桌面/simulation
gh repo create unitree-locomotion-sim --private --source=. --remote=origin --push
```

这一条等价于"网页建空仓 + git remote add + push -u"。适合以后开第 2、第 3 个仓库。
`gh` 的额外好处：`gh repo view --web` 直接开浏览器、`gh issue list` 管 TODO。

### 9.2 VS Code 图形界面（你有 `code`，推荐日常用）

1. `code ~/桌面/simulation/simulation.code-workspace`（用你现在的多根工作区打开）
2. 左侧活动栏点 **源代码管理** 图标（分支形状，快捷键 `Ctrl+Shift+G`）
3. 改完文件，在列表里逐项看 diff → 输入框写说明 → 点 **✓ 提交**
4. 点状态栏的 **同步更改**（循环箭头）就是 push
5. 左下角分支名可以点开切分支、建分支

图形界面的好处是 **diff 看得清**，坏处是第一次配置（SSH 已配好，VS Code 会自动复用，不用额外配）。
建议：日常提交用 VS Code，涉及分支/回滚这种危险操作回终端。

---

## 10. 报错对照表（遇到先来这里查）

| 报错 | 原因 | 解决 |
|---|---|---|
| `Permission denied (publickey)` | 公钥没贴/没贴全/贴错行 | 回 3.2 重新 `cat` 整行；`ssh -T git@github.com` 验证 |
| `Permission denied (publickey)` 但 SSH 已通 | remote 用的是 HTTPS 地址 | `git remote set-url origin git@github.com:用户/仓库.git` |
| `Connection timed out` / `Connection closed by 140.82.x.x port 22` | 网络封 22 端口 | 用 3.5 的 443 方案 |
| `Support for password authentication was removed` | 用了 HTTPS + 账号密码 | 换 SSH（本文方案），或改用 PAT |
| `Updates were rejected because the remote contains work...` | 建仓时勾了 README/.gitignore，远程非空 | `git pull --rebase origin main` 再 `git push`；或删远程仓库重建空的 |
| `fatal: remote origin already exists` | 已经加过 origin | `git remote set-url origin 新地址` |
| `error: src refspec main does not match any` | 本地还没有 commit（或分支不叫 main） | 先 `git commit`；`git branch -M main` |
| `File xxx is 105.00 MB; this exceeds ... 100.00 MB` | 提交了大文件 | `git rm --cached 大文件`，写进 `.gitignore`；已进历史的用 `git filter-repo` 清 |
| `Filename too long` | 路径太长（Windows 常见，Linux 少见） | `git config --global core.longpaths true` |
| `fatal: not a git repository` | 不在仓库目录里 | `cd ~/桌面/simulation`，或先 `git init` |
| 中文文件名显示成 `\346\241\214` | 默认转义 | `git config --global core.quotepath false` |
| push 极慢（几十 KB/s） | 国际链路问题 | 换网络（手机热点实测常更快）；或 443 方案；或分批推 |

---

## 11. 完成检查清单（照着勾一遍）

- [ ] `git config --global --list` 里有正确的 `user.name` / `user.email`
- [ ] `ssh -T git@github.com` 输出 `Hi 你的用户名! You've successfully authenticated`
- [ ] GitHub 上有一个**空的** `unitree-locomotion-sim` 仓库（没有任何初始文件）
- [ ] `cd ~/桌面/simulation && du -sh .git` 小于 10 MB
- [ ] `git status` 显示 `working tree clean` 且 `up to date with 'origin/main'`
- [ ] 浏览器刷新仓库页面，能看到 `README.md` 和 `docs/github-使用说明.md`
- [ ] `git ls-remote --heads origin` 的 sha 与 `git rev-parse HEAD` 相同

全勾上，仓库就建好了。之后每完成一次训练/一次改动就 `add → commit → push`，
你的实验记录就再也不会丢。

---

## 附：本仓库专用的一键命令（复制粘贴即可）

```bash
# ① 配置身份（改掉引号里的内容）
git config --global user.name  "Xu Chaohui"
git config --global user.email "你的邮箱"
git config --global core.quotepath false
git config --global init.defaultBranch main

# ② 生成并查看 SSH 公钥（生成后把下面那条 cat 的输出整行贴到 github.com/settings/keys）
ssh-keygen -t ed25519 -C "你的邮箱"
cat ~/.ssh/id_ed25519.pub
ssh -T git@github.com          # 看到 Hi xxx! 即成功

# ③ 到 https://github.com/new 建一个不勾任何选项的空仓库，然后：
cd ~/桌面/simulation
git init
git lfs install --local
git add -A
git status --short | wc -l      # 应该 < 100
git commit -m "chore: 初始化仿真工作区（Isaac Lab 3.0 + mjlab 1.6）"
git remote add origin git@github.com:你的用户名/unitree-locomotion-sim.git
git push -u origin main

# ④ 检查
git status && git log --oneline -3 && du -sh .git
```
