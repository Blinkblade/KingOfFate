# 交接文档（新窗口从零接手用）

> **2026-12-21 · M4 部分完成**　[D 伪·螺旋剑（状态 3000）](iterations/20261220-archer-draw-anchor.md) 已由负责人确认，定稿版本为 `cbe9d41`。C 批次继续复查历史斜射叠框、墙角和打断。其余验收状态见[精修计划书](P6.5-archer-polish-plan.md#signoff)。

> [Archer 特效修订与动态预览](iterations/20261212-archer-effects.md) · 重建使用 Pillow ≥ 9.1 和 `scripts/build_archer_art.ps1`。

> [265 二轮修订与慢放](iterations/20261212-archer-air-bow.md) · 组 2690 使用跳跃腿部，放箭元素 12，t22。

> **2026-12-12 · P6.5 首轮**　[动作清单](P6.5-inventory.md) · [改动、拼图与回归](iterations/20261212-archer-motion.md)。39 条配方覆盖 37 个战斗状态。M1–M5 观感签字 **BLOCKED**，下文立项时的描述供对照。

> **这是接手的第一份文件。** 读完它再去读别的。
> 写于 2026-10-21；2026-10-31 复核并修掉四条玩法规则硬伤。分支 `feature/p6-first-final-art-character`，**尚未合并 main**。
>
> 最近一次实测（2026-10-31）：smoke **26/26** · asset tool **86/86（默认）/ 91/91（-Full）** · 招式体检 **0 项** · 角色校验 **WARN（0 错误、3 警告，对应闪身的刻意无敌窗口）** · Archer 镜像 AI 对局 40 s **0 新增崩溃日志**（ZSS 加载实证）· 出招表 21 招伤害与代码 **21/21 一致**。
>
> 2026-10-21 基础美术首轮补强：独立闪身动作、双刀突进、空中下斩、11 个纯视觉动画、四种正式配色和待机黑边清理。重建/预览见 [`art-pass.md`](../design/characters/archer/art-pass.md)。
>
> 2026-10-31 修掉「文档写着、代码没做」的五处：射箭/升斬不扣气、幻想崩坏多扣、闪身收招仍在前移、跳劈不是 overhead、AI 零气白嫖。详见 [`20261031-gameplay-rule-fixes.md`](iterations/20261031-gameplay-rule-fixes.md)。

---

## 一、这个项目是什么

**KingOfFate** —— 一个 2D 格斗游戏，用 IKEMEN GO 引擎 + 自制角色。

**目标不是"做一个格斗游戏"，而是"做一个操作门槛低、但深度足够的格斗游戏"**。
核心设计决定（见 [`game-design-charter.md`](game-design-charter.md)，**方向性最高优先级**）：

| 设计支柱 | 含义 | 落地方式 |
| --- | --- | --- |
| **人人能放** | 禁止搓招 | 所有技能 = 「方向+按钮」或「按钮+按钮」 |
| **量大管饱** | 招式多 = 正反馈频率高 | 每角色 20+ 招 |
| **反制为纲** | 深度来自拆解对手的选择 | 每招有可被确反的收招 + 空间/惩罚层 |
| **三层深度模型** | 广度 / 空间惩罚 / 可选技术 | 不是招式相克表 |

**操作分层只有一条规则**（不需要新增按键、不改引擎键位）：

```text
只用 A / S / Z / X  →  不耗气的普通招式
带 C 或 D           →  消耗气槽的技能（C 中型 300~400、D 大型 600~800、C+D 终极 2000）
```

---

## 二、现在做到哪里了

**P0–P5 全部完成并已合入 main。P6（第一个正式美术角色）功能与机器验收已完成（39/39），P6.5 首轮已落地，伪·螺旋剑已定稿，其余观感待签字，见 [`P6.5-summary.md`](P6.5-summary.md)。尚未合并。**

### 阶段回顾

| 阶段 | 内容 | 状态 |
| --- | --- | --- |
| P0 | 骨架（引擎 pin、目录、脚本） | ✅ 已合 main |
| P1 | 引擎架构实测（状态号、帧数据、判定框语义） | ✅ 已合 main |
| P2 | 角色模板（`_template`） | ✅ 已合 main |
| P3 | 首个角色（`test_fighter_a`） | ✅ 已合 main |
| P4 | 第二个角色（`test_fighter_b`，Zoner 样板） | ✅ 已合 main（有遗留问题，见第五节） |
| P5 | 资产工具链（SFF/AIR/SND 读写 + 校验） | ✅ 已合 main（PR #7 `9f8dcad`） |
| **P6** | **第一个正式美术角色 `game/chars/archer/`** | **进行中，未合并** |
| **P6.5** | **Archer 全动作优化**（37 个独立战斗状态逐个过动作、判定、位移、特效、打击反馈） | **2026-12-12 立项，进行中** → [`P6.5-summary.md`](P6.5-summary.md) |

### P6 已完成的东西

- **美术**：高清素材（1803 精灵 / 423 动作，站立 162×249），SFF v1→v2 转码完成
- **21 个攻击招式全部可用**：12 普通 + 投技 + 4 中型（带 C）+ 3 大型（带 D）+ 1 终极；另有 3 种闪身
- **每招都有可被确反的收招**（9~20 tick）—— 深度的来源
- **伤害已配平**（按"风险 × 回报"）
- **闪身系统**（KOF97 的 A+B）：12 tick 无敌 + 8 tick 可惩罚
- **可选技术层三个全部落地**：T1 同键二段（250~253）/ T2 完美防（格挡瞬间按 ← → +80 气 + 格挡环）/
  T3 前摇取消（普通技起手内按气键，多花 100 气）
- **端到端验收入口**：`pwsh -File tests/p6/verify_moves.ps1 -Pass all` ——
  30 条配方 + T2，全部有 Runtime 数字；**当前 30/30 PASS + T2 PASS**（2026-10-31）
- **招式体检工具**已接入回归
- 退役代码（旧 EX 1010）已删除

---

## 三、必须掌握的命名陷阱（**最容易搞错的地方**）

**同一个"键"有三套名字**，设计文档、引擎文件、键盘三者不一致：

| 设计文档里叫 | 引擎里叫 | **键盘实际按** | 说明 |
| --- | --- | --- | --- |
| `A`（轻拳） | `x` | **`a`** | |
| `S`（重拳） | `y` | **`s`** | |
| `Z`（轻脚） | `a` | **`z`** | |
| `X`（重脚） | `b` | **`x`** | |
| `C`（气键·中型） | `c` | **`c`** | |
| `D`（气键·大型） | `z` | **`d`** | ⚠️ 引擎里叫 `z`，但键盘是 `d` |
| `C`+`D`（终极） | `c`+`z` | **`c`+`d`** | |
| **闪身** | 方向 + `x`+`a` | **`→`/`←`/`↓` + `a`+`z`** | 方向配合轻拳+轻脚同时按；不带方向未定义闪身命令 |

方向键就是方向键。物理键位来自 `engine/ikemen-go/save/config.ini` 的 `[Keys_P1]`，四键分工来自 `archer.def` 的注释。

---

## 四、代码结构（改哪里能改什么）

```text
game/chars/archer/
├── archer.def        文件映射 + 四键→调色板映射（唯一实质内容就是映射）
├── archer.const      常量：体力/尺寸/速度/位移/变量台账
├── archer.cmd        命令定义：物理按键 → 命令名
├── command.zss       命令路由：命令名 → 状态号（★ 书写顺序 = 优先级，窄条件在前）
├── archer.zss        状态机本体（StateDef + 帧数据）
├── AI.zss            CPU AI（★ 书写顺序 = 优先级）
├── hits.zss          投技受击方状态
├── archer.air        动画 + 判定框（AIR）
├── archer.sff        精灵容器
├── archer.snd        音效
└── movelist.dat      游戏内出招表（纯展示）

design/characters/archer/
├── movelist.md       ★ 招式总表（数据全部实测，改完 .air 要重跑生成）
├── situation_table.md 情境标签表 + 覆盖检查
├── asset_map.csv     ★ 我们的动作号 → 源素材的组/图（换美术只改这张表）
└── README.md         角色设计与验收说明
```

**权威文档（按这个顺序读）**：
1. `docs/PROGRESS.md` — **进展总览 + 唯一清单，入口**
2. `docs/game-design-charter.md` — **总纲，方向性最高优先级**
3. `docs/HANDOFF.md` — 本文
4. `docs/GLOSSARY.md` — **术语表，讨论前先对齐用词**
5. `docs/character_asset_tooling.md` — 工具链权威说明
6. `docs/ikemen_character_architecture.md` — 引擎架构（状态号语义、判定框语义）
7. `docs/P6-acceptance-checklist.md` — 验收记录（31 项 PASS）
8. `docs/TODO-backlog.md` — 施工清单

---

## 五、当前问题（按严重度排序）

### 5.1 需要人实测（机器验不了）

> 265 已改用 2690 屈膝弓姿，t22 离弦。待确认双向观感。

| # | 问题 | 为什么机器验不了 |
| --- | --- | --- |
| **1** | **闪身（方向 + `a`+`z`）是否真的能穿过箭矢** | 注入测试装置送不出可靠的双键同按 |
| **2** | **伤害手感**（刚配平，需用眼睛看血条） | 需要人的判断 |
| **3** | **音效对不对**（哪个是打击感、哪个是格挡声） | 我按使用频次猜的映射（`9000,0` / `9000,1`），需试听 |
| **4** | **无限剑制的剑形态**（`c`+`d` 触发） | 之前是"实心光柱"，已换成剑阵，未目检 |
| **5** | **气账节奏**（2026-10-31 起射箭真的扣 300 气了） | 出招自带 +40，净扣 260 → 满槽 2000 约 7 发。"够不够用、会不会太紧"只有人能判断 |
| **6** | **三个可选技术层是否"有意思"** | T1 同键二段 / T2 完美防 / T3 前摇取消 —— 机器只证明了**能触发**（30/30 + T2 PASS），好不好玩要人打 |

### 5.2 已知未修完的技术项

| # | 项 | 说明 |
| --- | --- | --- |
| 1 | 四个气键技能的**垂直判定带**是统一算法给的 | 外缘按素材实测了，高度带没逐帧精调 |
| 2 | `test_fighter_b` 有 **7 项体检问题**（收招过短、受击框缺口、特效帧） | P4 遗留角色，本轮未动（守卫测试会标记非 P6 改动） |
| 3 | ~~突进斩（1300）/ 后撤投剑（1200）的位移与新动作是否对齐~~ | ✅ 2026-10-31 已复现：对峙距离 **+82.50 / −91.25**，期间最大 `abs(velX)` 6.38 / 5.53，收招后不再滑 |
| 4 | **T2 的样本量受 AI 行为限制** | 24 s 内只发生 3 次蹲防（对手出招中位距离 94.6，多数打空）。判定以「特效环出现」为准，样本数写进报告 |
| 5 | **T1 连 X（253）的二段不稳定** | 重脚击退把对手推到 `body gap 54.6`，二段 9 tick 射程 77.8 覆盖不到 → 按 `min` 判定。这是平衡事实，留 P10 |

> 2026-10-31 已修：射箭/升斬扣气、幻想崩坏扣气量、AI 用气门槛、闪身收招位移、跳劈 overhead —— 见 [`20261031-gameplay-rule-fixes.md`](iterations/20261031-gameplay-rule-fixes.md)。
> 2026-10-31 端到端验收又补掉 5 条：受击框预放大、投技三段空、T1 二段窗口、方向键语义（验收脚本侧）、T2 测试方式（验收脚本侧）—— 见 [`20261031-full-moveset-acceptance.md`](iterations/20261031-full-moveset-acceptance.md)。

### 5.3 需要负责人决策（卡住的）

| # | 项 | 卡在哪 |
| --- | --- | --- |
| **M1** | **可选技术层**（总纲 §3.3 建议 3~5 个：同键二次 / 完美防 / 前摇取消） | ✅ 三个都实现并机器验证；剩「好不好玩」要人判断（见 5.1 #6） |
| **F1** | 闪身够不够（作为"不耗气的脱身手段"） | 需试玩判断 |
| **F3** | **PR 合并 main** | 负责人明确「P6 等完善后再合入」 |

### 5.4 ⚠️ 最大风险：动画产能（P7 开工前必须有结论）

一个角色 20+ 招 = 20+ 段动画。**当前素材只能覆盖一部分**。
这是「量大管饱」能否落地的关键。对策方向：换动作更全的素材源 / AI 辅助重绘 / 招式复用。

**这条不解决，P7 会撞墙。**

---

## 六、接下来的事（推荐顺序）

```text
★ 当前主线：P6.5 Archer 全动作优化（见 P6.5-summary.md）
  M0 已盘点 39 个正号状态，含 37 个战斗状态和 2 个表演状态。
  M1 265 已移除整身旋转，新增 9 张空中弓姿，待试玩确认离弦前后腿部姿态。
  M2 普通技 12 招 → M3 二段 4 + 方向变体 7 → M4 气技 7 + 终极 → M5 闪身 + 投技
  M6 全量回归 + 文档 + PR

每个里程碑结束必须：verify_moves 39/39 + test.ps1 + 实机 0 崩溃，不引入回归
每个里程碑交一次拼图/截图给负责人看观感（机器验不了这部分）

之后：
  · 5.1 其余几项人工实测（闪身能否穿箭、音效、气账节奏、可选技术层好不好玩）
  · 手感 OK → 合并 main（负责人明确要求「P6 等完善后再合入」）
  · 动画产能的结论（决定 P7 怎么做）
  · 之后才是 P7（第二个正式角色）—— 直接复用 tests/p6/verify_moves.ps1 的配方表与探针接线
```

---

## 七、⚠️ 给接手者的警告（**这一节最值钱**）

这些坑**每一条都真实发生过**，而且大部分**引擎不报错**——招只是"不出伤害"或"看起来不对"，没有任何提示。

### 7.1 最容易重犯的错（每一条都真实发生过）

| 错误写法 | 真实行为 |
| --- | --- |
| 投射物动画没有 `Clsn1` | **完全不造成伤害**（状态脚本里 `damage: 60` 写得再对也没用） |
| 判定框存在 = 打得中 | ❌ 还要看**判定框与受击框是否重叠**。箭矢曾从头顶 1 个单位处飞过，全程打空 |
| `Clsn2: 0` = 无敌 | ❌ 那是**空数组**不是 nil；引擎用 `Clsn2 == nil` 判断。**要无敌就一行 Clsn2 都不写** |
| `velSet` 写在 `if time = 0` 里 | ❌ 只生效一帧 → **人物不动**。要移动必须写在**状态级**（每 tick 生效） |
| 状态级 `velSet` + `if time = 12 { velSet{x: 0} }` = 停住 | ❌ 下一 tick 状态级又把速度写回来 → **收招仍在滑**，"可被惩罚"不存在。要停住必须 `if time >= 12 { velSet{x: 0} }` **分段** |
| 路由层写了 `power >= 300` = 会扣气 | ❌ 门槛只**挡**不**扣**。扣气要状态里的 `powerAdd{value: -N}`；只挡不扣 = **300 气无限放** |
| AI 会遵守 `command.zss` 的气量门槛 | ❌ AI 直接 `changeState`，**完全绕过路由层** → 每条 AI 技能规则都要自带 `power >= N`，否则零气白嫖 |
| `guardflag: MA` = 破防 | ❌ 引擎里 `M = H|L`（`compiler.go` 的 `flagSub`）→ 上下都能防。**overhead 要写裸 `H`** |
| 帧高够大 = 人物帧 | ❌ 举臂拉弓的角色帧可达 396px。判据是**填充率 15~65% + 行宽有起伏** |
| 写了 `hitDef` = 打得中 | ❌ `clsnCheckSingle`（`char.go:10485`）先看 `len(clsn1) > 0`：**AIR 里没有 Clsn1 就永远打不中**。投技 0 伤害就是这么来的 |
| `hitflag: M-` 的 `-` = "某种附加条件" | ❌ `-` 在 `compiler.go:flagSub` 里是 `HF_MNS`，判据 `HF_MNS != 0 && hittmp > 0 → 打不中`，即**只打从没被打过的目标**。投技抓不到站着的人 |
| 文件头写"Clsn 已预放大" = 真的放大了 | ❌ 只放大 Clsn1、漏掉 Clsn2 时**不报任何错**，症状是一片招 0 伤害（受击框比推挤盒还窄）。改判框后必须**两头都查** |
| 按键窗口按墙钟毫秒估够用 | ❌ 命令缓冲按 **gameTime** 计时，而**命中停顿期间 gameTime 走、状态不走** → 一次重拳命中能吞掉 13 tick，窗口凭空少一半 |
| 设计方向 `fwd` 直接映射成键盘右键 | ❌ 引擎里**物理 LEFT/RIGHT 恒等于世界 −x/+x**（`char.go:6510` 的 `fbFlip` + `input.go:2802`），不是角色的前/后。p1 一转身，所有"方向 + 键"就镜像了 |
| `powerAdd{value: 80}` 一定观测得到 | ❌ 满槽时 `setPower` 会 `Clamp(0, powerMax)`（`char.go:8807`）把增益吃掉。**扣气不受影响**，增益要留余量才测得到 |
| 调试脚本留在 `external/mods/*.lua` | ❌ `external/script/main.lua:3986` 会 `require` 该目录里**每一个** lua，在 "NOW LOADING" 界面抛 Engine error 直接退出（2026-11-03 被一行 `error()` 探针卡死）。目录被 gitignore，`git status` 永远干净 —— 靠 `run_game.ps1` 预检（exit 4）发现 |
| `hittime` 抄参考角色就够了 | ❌ 僵直和**动画长度**共同决定帧优势：`adv = hittime − (total − startup − 1)`。hittime 抄了 KFM 的 11，但动画比 KFM 长 40~60% → 轻斩帧优势 **−6**，打中反而被反打。换素材后必须重算 `python tools/frame_data.py` |
| 判定框"差不多长"就行 | ❌ 判定框和刀**不在同一帧**等于没有：210 重斩伸得最远的一帧（77.3）原本是空帧，230 的框比刀短 18.7。必须逐帧把框对齐到该帧的刀尖，`frame_data.py --check` 会报 |
| 终极技伤害写够就行 | ❌ 默认 `guardflag` 就是可防，站着举手能挡掉从天上落下来的剑。不可防要攻方带 `assertSpecial{flag: unguardable}`（见 §7.3） |
| `assertSpecial` 在某一 tick 写一次就生效 | ❌ 它每 tick 都要重新声明，写在 `if time = 0` 里等于只有 1 tick 有效 |
| 某一帧没写 `Clsn2` = 沿用上一帧 | ❌ 该帧**没有受击框 = 无敌**。`test_fighter_b` 的 210 有 16 tick、230 有 8 tick 是这样 —— 玩家想反击时打空。整段覆盖用 `Clsn2Default`（同角色的 240 一直是对的，210/230 是漏的） |
| `guard.hittime` 不写没关系 | ❌ 缺省 = **取 `ground.hittime`**（`char.go:883`）⇒「被防」和「打中」收益完全一样，防线形同虚设。要"安全于命中、危险于被读"必须显式写小（210：hittime 20 / guard.hittime 13 ⇒ +2 / **−5**） |
| 判定框比画面长只是"更宽松" | ❌ 那是**看不见的判定**：210 框到 105 而精灵只画到 81，玩家的体感是"人机出拳比我的刀还远"。框比画面长和短**两个方向都要查**，`frame_data.py` 的「框 vs 画面」列给差值 |
| 判定框和画面对齐了 = 玩家能躲开 | ❌ **两回事**。能不能跳过取决于**画面顶端 vs 跳跃顶点**，跟框与画面对不对齐无关。`test_fighter_b` 的气弹素材 84 px 高、浮在 40..123，而 `apex = 8.4²/(2×0.44) = 80.2` ⇒ 永远跳不过去，框再准也没用。调"躲得开"先算 `apex`，再算 `-offset_y + 素材高` |
| `numProj()` 和其他触发器一样带括号 | ❌ `numproj` 在 `compiler.go:3189` 里**不读括号**（直接 `out.append(OC_numproj)`），必须写裸 `numProj`。写成 `numProj()` 编译失败，而 `validate_character` **不解析 ZSS 语法**，只会表现为"角色加载失败" |
| `changeState{...}` 之后的语句还会执行 | ❌ `bytecode.go:5203` 是 `stop := (crun.id == c.id)` —— **对自己 ChangeState 时 `Run()` 返回 true，引擎就此停止执行同一块里剩下的语句**（除非显式 `continue: 1`）。所以"换状态 + 置变量/加气/放特效"必须**把赋值写在前面**。这条让 Fighter B 的波冷却 240 变成 0、实际 42 tick 一发，**两轮调参都没发现**（表现只是"波变密"，正是当时被投诉的现象）。四个角色 19 处同批修正，见 `docs/iterations/20261103-...` 第十一节 |
| `damage: N, 0` 里的 0 无所谓 | ❌ 第二个数是 **guard damage（被防削减伤害）**，写在 `hd.guarddamage`（`char.go:10859`）。全填 0 = 对手站着防就零收益，玩家会觉得"打他不掉血"。kfm 的必杀是 `90,4`~`155,12`。2026-11-08 给普通技补 6、必杀/投射物翻倍，见 `20261108-combo-and-damage-balance.md` |
| 命中硬直够长 = 能连招 | ❌ **还要看击退**。Archer 轻拳 `slidetime 12 × velocity −5` 把对手推 60 px，而 kfm 是 `5 × −4` = 20 px；二段判定框和一段一样长，必然空振。hittime 16 比 kfm 的 11 还长，白给。轻技击退降到 ≈15 px 后四连打实测 74 伤害 |
| 取消链「等级严格递增」= 有连段 | ❌ lv1 → lv1 时 `var(3) < 1` **恒假**，猛按 A 只能出一下。kfm 在 `kfm.cmd:637` 用 `stateno = 200 && time > 6` 允许轻拳取消自己。本项目 2026-11-08 在 `CanChain` 加同等级取消分支（带 `time >= 6` 守卫）。另注意 `var(0)` 全仓只有 `:= 0`、从未置 1，"一次攻击只取消一次"是死条件 |
| 改 `defence` 不影响验收脚本 | ❌ `computeDamage` 是 `damage *= atkmul / finalDefense`（`char.go:8672`），验收局是 archer vs archer，双方共用 .const ⇒ 改 defence 120 后所有实测伤害 ×0.833，30 条配方集体假失败。`verify_moves.ps1` 现在从 `.const` 读 `attack/defence` 算 ratio，并给 `exact` ±2 容差（引擎按**每段命中单独取整**） |
| 位移招 `velSet` 写满整个起手没问题 | ❌ 起手 8~9 tick × 后撤 5~6 ⇒ 判定帧出现时人已退 40~52 px，**退出自己的判定框**，实测 0 伤害（265/267 第一版）。位移只能占起手前 3~6 tick，判定帧时早已停住 |
| 判定帧后写一次 `Clsn1: 0` 就够了 | ❌ 逐帧 Clsn **只作用于紧邻一个元素**，后面还有几帧就要写几次，否则第二帧可能把攻击框带回来 |
| 方向变体路由放哪都行 | ❌ 单键规则是 `command = "x" && !holddown`，**不排除 `holdfwd`/`holdback`** ⇒ 按 →+A 时单键也成立。方向变体必须排在单键之前。另外极贴身 →/←+S/X 会被既有投技抢走（KOF 惯例，保留），验收配方因此要用中距走位 `Move-Mid` |
| 想加新动作就得找新素材 | ❌ 先查**原始导入包**：`assets/imports/archer_hires/Nameless_Archer/Archer.sff` 有 1805 精灵 / 423 动作，而成品 SFF 只映射了 470 个，约 306 个动作从未用过，同一作者/调色板/轴心、授权已登记。改 `design/characters/archer/asset_map.csv` + 跑 `scripts/build_archer_art.ps1` 即可。2026-11-09 就是这样给 8 招换上全新动作的 |
| 换素材可以照抄旧判定框 | ❌ 新帧的画面延伸完全不同。要逐帧量可见像素相对轴心的最右 reach（× `xscale`），把 reach 最大的帧放到判定元素，再按 `框 = reach + 3 世界` 重算。旧框曾比新画面长 30~50 世界单位 = 隐形判定。另外框 x 起点 38 素材 = 18 世界，`Move-Near` 后两人只隔 10~16 ⇒ **贴身漏判**，短 reach 的招要把起点移到 0 |
| 挑几帧拼个动作就够了 | ❌ 源包动作是作者的**完整连击**（8~14 帧，含 20 tick 的收刀/落地与发力前定格）。只取 6 帧、判定帧后留 2 帧 ⇒ 负责人反馈「半成品、戛然而止」。2026-11-11 扩成 83 帧完整序列；判定元素仍保持第 4 个，所以 ZSS 不用改。收招拉长会压低 `adv_hit`，必须**同步提高 `hittime`**（现 +4~+8），并补 `pausetime` / 命中帧 `explod` |
| 打击特效写在 `animElem = N` 块里 | ❌ `animElem = N` 在整个元素持续期为真，会每 tick 重复生成特效。用 `if time = <判定帧起始tick> { explod{...} }`，或照投射物那样加 `var(10)` 闩锁 |
| 空中状态的收尾可以 `EndState(0)` | ❌ `state 0` 是站立（`physics: S`），**不应用重力**。角色在空中时切过去会永久悬停（实测 265 射完箭卡在 posY −95.56）。要写成 `if animTime = 0 && pos y >= 0 { changeState{value: 0} }`，落地后才回站立；或让状态自然结束后回跳跃状态 |
| `posY` / `velY` 可以直接写 | ❌ ZSS 的位置触发器是**带空格**的 `pos y` / `vel y`。写成 `posY` 会在**加载期** panic（`Invalid data: posy`），症状是 `run_match_watch` 报 "no probe rows"，极易误判成探针没接上。先看 `save/logs/Ikemen_*.log` 的 `Engine error` |
| 为了不动 `animElem` 可以重排帧序 | ❌ 把"最伸展帧"强行塞到固定元素会让动作**倒放跳帧**（262 曾是 `1,2,3,0,4,5,6,7`）。正确做法：帧按源顺序播放，把 ZSS 的 `animElem` 改到该动作真正的攻击帧。另外"reach 最大"不等于攻击帧：261 的峰值在收招、264 的 frame 6 是披风（130 世界），要取中段平滑峰并设合理上限 |
| harness 改 `[Keys_P1]` 靠 `finally` 还原就够 | ❌ 被打断（Ctrl+C / 进程被杀 / 工具层拦截）时 `finally` 不执行，键位会**永久停在注入态**（`x=SPACE / y=RETURN / a=TAB / b=BACKSPACE / c=LSHIFT / z=LCTRL`），玩家的 A/S/Z/X/C/D 全部失效，只能手工改回 `save/config.ini`。2026-12-06 真实发生一次。现已加 `scripts/guard_keys.ps1`：启动前检测残留并从 `logs/keys_p1.snapshot.txt` 自动还原（没有快照则报错并给手工改法，绝不把注入键位当成用户自定义继续跑），键位正常则刷新快照；`verify_moves` / `inject_phases` / `framestep_probe` 三个 harness 都已接上。**用户报"按键不管用"时先查这一项** |
| 重建 SFF 后特效改色还在 | ❌ `build_archer_art.ps1` 的 `transcode` 从源包重建**整个**容器，会把 `set-sprite` 做的特效改色冲掉（特效退回蓝紫/青色）。构建脚本在转码后生成空中弓姿，再通过 `tools/build_archer_fx.py` 写入全部战斗特效及发射物 |
| 导出特效审阅图用 `--force-palette 0` | ❌ 特效在 `asset_map.csv` 里标的是 `palette_index=source`（保留源色板），人物才是 force-palette 0。用统一色板导特效会**花屏**，那是导出方式的假象，不是素材坏了 |
| 同一个文件里状态号可以重复 | ❌ **不行**。引擎 `compiler.go:6821` 遇到重复 StateDef 会 `Skipping duplicate` —— **只认第一份，第二份是死代码**。更坑的是批量改状态的脚本：`bounds[no]` 字典遇到重复号会被后者静默覆盖，改动全部写到死代码上、还不报错。2026-12-07 发现 `1150/1200/1300/1400/3000/3100` 各有两份，上一轮给气技加的震屏和特效**一个都没生效**。**批量改 ZSS 前必须先查重号**（`grep -c '^\[StateDef N;'`），改完确认 `unique == total` |
| `type: A` 的状态可以站在地上 | ❌ 引擎会把「空中状态却在地面」判为已落地，**立刻把状态切走**，表现是 `STATE-MISS`（探针抓不到这个状态）。需要「先站着蓄力再起跳」时，状态头写 `type: S; physics: N`，起跳瞬间用 `statetypeSet{statetype: A; physics: A}` 切空中。265 踩过 |
| 投射物可以用 `projangle` 旋转 | ❌ 编译器 `bytecode.go:8055-8075` 的 projectile 参数表里**没有** `projangle`（它只存在于 `ProjVar(projangle)` 查询里）。写进 `projectile{}` 是未知参数，会让整个状态编译失败。箭身要斜只能**自己把精灵画成飞行方向**（265 的 45° 斜箭 = 程序绘制 + `set-sprite` 追加 2700）。同理 `angle` 只对 explod/角色有效 |
| 状态里的元素序号可以凭感觉写 | ❌ `animElem = N` 指的是 AIR 的**第 N 个元素**，算它的起始 tick 要用 `sum(frames[:N-1])`。265 曾写成 `animElem = 9`（当时第 8 个，P6.5 改为第 11 个），结果箭永远不发射：状态正常进入、收招正常、但 **0 伤害**。改 AIR 帧序列后必须同步核对元素序号 |
| 源包 action 40 的帧都是下蹲 | ❌ 语义是分段的：`action 40`（40,0-1）= 跳跃起始下蹲、`41/42/43`（40,2-6）= 上升、`44/45`（40,7-11）= 下落。265 曾拿 40,2-4 当下蹲用，实际是上升帧，导出看是「站立持刀」根本没蹬地 |
| 箭能命中就说明参数没问题 | ❌ 旧箭 1005 的判定框有 196 世界宽，即使飞行路线已经够不到对手也能「隔空」命中。改箭的精灵/判定框后必须**重新实测命中**，并按 `落地时间 × 水平速度` 核对箭是否飞得到对手（265 用 `velocity 6,9` 时箭在对手面前落地 = 0 伤害） |

### 7.2 工作流纪律

- **改完 `.zss` 必须跑一次引擎加载** —— `validate_character` **不解析 ZSS 语法**，
  `hitsound::`（双冒号）能让整个角色加载失败而它不报
- **批量改脚本只改数据行、不动注释**；要加注释一律加在完整语句之后（注释吞参数踩过）
- **heredoc 有两个坑**：`<<'PYEOF'` 仍会**吞反斜杠**（`\d`→`d`，正则静默失配）；
  `<<PYEOF`（无引号）会让 markdown 里的**反引号被 bash 当命令执行**，吃掉文档内容
- **输入测试失败时，先怀疑测试装置，再怀疑角色**（踩过两次）
- **2026-10-31 第三次，也是最贵的一次**：验收脚本把设计方向写死成物理键，p1 一转身，
  四条配方全部镜像，报告上表现为「三个技能坏了」。两条硬规矩：
  ① **方向键一律按 `facing` 换算**（引擎里物理 L/R = 世界 ∓x）；
  ② **走位失败必须标 `POS-FAIL`**，不许伪装成 `STATE-MISS` —— 两者症状一模一样，会误导排查方向
- **改完招式跑体检**：`python tools/audit_moveset.py`
- **只通过过的检查不算检查** —— 必须有"应该失败"的用例（已有 `tests/fixtures/assets/char_broken_clsn`）

### 7.3 引擎事实（改任何数值前必读）

- 角色 `xscale = 0.48`，而 **`clsnBaseScale = {xscale, yscale}` → 所有判定框都会乘缩放**
  → AIR 里要写「世界尺寸 ×(1/0.48)」预放大
  例外 1：`projectile{ offset }` **不**跟随缩放
  例外 2：**Clsn3（推挤盒 / `sizeWidth`）用 `localscl`，不乘 `size.xscale`**
  （`char.go:10489-10501` 的 `clsnCheckSingle`：`if charbox == 3 { charscale = {localscl, localscl} }`）
- **`Clsn2Default` 是整个动画所有帧 Clsn2 的并集** —— 头部声明它，就必须预放大，
  否则受击框只有设计值的一半，而画面看起来完全正常
- **逐帧 `Clsn2: N` 只作用于紧邻的那一个元素** → 覆盖整段必须用 `Clsn2Default`
- **`animElem = N`** 会持续整个元素时长 → 投射物发射必须配 `var(10)` 闩锁
- **公共状态勿重实现**（0 / 20 / 50 / 100 / 105 / 170 / 5000+ 在 `engine/ikemen-go/data/common1.cns.zss`）
- 状态号：站立 200、蹲 400、跳 600；必杀 1000/1100；Super 3000；终极 3100；投 800/810；闪身 110/115/117
- **`guardflag` 的字母含义**（`compiler.go` 的 `flagSub`）：`H` = 只能站防、`L` = 只能蹲防、
  `M` = **H|L**（上下都行）、`A` = 可空中防。`char.go` 判防时只查 **H / L / A** 三个位，
  所以 `M` 之所以"上下都能防"是因为它展开成了 H|L。**overhead 必须写裸 `H`，`MA` 不是破防**
- **气量两件事互不替代**：`command.zss` 的 `power >= N` 只**挡**，状态里的 `powerAdd{value: -N}` 才**扣**。
  `power` 是上限（`.const` 里 2000）不是起始值，起点 0、跨 Round 保留；AI 走 `changeState` 绕过路由，需自带门槛
- **方向键的语义（最容易搞错的一条）**：`char.go:6510` 的 `fbFlip = facing < 0` 让
  `input.go:2802-2816` 把**物理 L/R** 换成角色的 B/F。连起来读的结论是：
  **物理 LEFT/RIGHT 永远等于世界 −x/+x**，与朝向无关；而角色的「前/后」需要按 `facing` 换算。
  从引擎外部注入按键时，这两件事必须分开处理（方向指令按 facing，走位按世界方向）。
- **命令缓冲按 gameTime 计时**：`buffer_hitpause` 关闭时（默认），命中停顿期间
  gameTime 照走、状态不执行 → 一次重击能吃掉十几个 tick 的窗口
- **遥测探针能读 `facing` 与 `var(n)`**（`tests/p6/fixtures/archer_probe.zss`），
  不必为观测再加引擎侧能力
- **帧优势的算法（改任何攻击数值前先算一遍）**：`adv = hittime − (total − startup − 1)`。
  受击方等 `hittime`（`char.go:5509` `hitOver()`），攻方等动画播完（`EndState` 判 `animTime = 0`）；
  命中停顿对双方等长，相互抵消。`hitshaketime = hd.pausetime[1]`（`char.go:11050`），
  它只决定"5000 → 5001"的切换，不改变总僵直。**负帧优势 = 打中之后对手先动**
- **"不可防御"只认攻方的 `ASF_unguardable`**：`char.go:10844` 的
  `canguard := !c.asf(ASF_unguardable) && ...`，`c` 是**攻方**。紧邻注释明确写着
  "Unguardable flag also affects projectiles"（issue #2367）→ 对投射物同样有效，
  不需要改 `guardflag`。写法：状态级 `assertSpecial{ flag: unguardable }`（每 tick 都要声明）
- **`guard.hittime` / `guard.slidetime` 的缺省链**（`char.go:878-888`）：
  ikemenver 角色 `guard.hittime` ← `ground.hittime`，非 ikemenver ← `ground.slidetime`；
  再 `guard.slidetime` ← `guard.hittime`、`guard.ctrltime` ← `guard.slidetime`。
  **所以"被防"默认和"打中"一样长** —— 想做出防御劣势必须显式写
- **一帧没有 `Clsn2` = 该帧无敌**（不是沿用上一帧）。`validate_character` 报
  `AIR_HURTBOX_GAP` 就是在说这件事；`test_fighter_b` 的 210/230 曾各有 16 / 8 tick 如此，
  2026-11-03 用 `Clsn2Default` 补齐
- **击倒 / 击飞招不能用 `adv_hit` 判断**：`fall: 1` 或 `ground.type: Trip` 之后是对手的
  起身段；`ground.velocity` 的 y ≤ −3 时对手走 `air.hittime`。`frame_data.py` 会自动跳过这两类
- **跳跃顶点要算，不要估**：`apex = jump.neu_y² / (2 × yaccel)`。本工程两个角色都是
  `8.4² / (2 × 0.44) = 80.2 px`。投射物"能不能跳过"只看**画面顶端**与 `apex` 的关系，
  与判定框是否与画面对齐无关
- **`numProj` / `numProjID(id)` 决定"屏幕上还有没有我的弹"**：`numProj` → `Char.numProj()`
  → `getMultipleProjs(-1,-1)`，**按 `p.ownerId` 过滤**（`char.go:7662-7687`）⇒ 只数自己的、
  且只数 `isActive()` 的。这是 AI "空场才发"闸门的正确写法（`numProj` 无括号，见 §7.1）
- **`Clsn3`（推挤盒 / `size` 里的 ground.front）用 `localscl` 不乘 `size.xscale`**，
  而 Clsn1/Clsn2 乘 —— 所以推挤盒和受击框不是同一套缩放，对距离时别混用

---

## 八、命令速查

```powershell
# 构建（离线稳定跑法，实测 52s）
pwsh -File scripts/build_engine.ps1 -BuildFfmpeg no

# 运行
pwsh -File scripts/run_game.ps1            # 加 -CheckOnly 只做预检
                                           # 若 external/mods/ 里有 .lua 会拒绝启动（exit 4）
                                           # 确实要加载则 -AllowMods

# 全量回归（smoke + 工具测试，含招式体检）
pwsh -File scripts/test.ps1

# 把 game/ 同步到 engine/ikemen-go/（单向、幂等；**改完 game/ 必须跑**）
pwsh -File scripts/sync_game_content.ps1

# 角色校验
python tools/character_validate/validate_character.py game/chars/archer

# 招式体检（查那些引擎不报错的问题）
python tools/audit_moveset.py               # 干净=0，有问题=1

# 帧数据 / 帧优势（改攻击数值前先跑）
#   列：adv_hit = 命中帧优势（正 = 我的回合）、adv_gr = 被防帧优势（负 = 对手能反制）
#   --check 会因「地面普通技负帧优势」或「框比画面短」而失败；击倒/击飞招自动跳过
python tools/frame_data.py game/chars/archer
python tools/frame_data.py game/chars/archer --check
pwsh -File scripts/test.ps1 -Suite frame    # 对 game/chars/*/ 逐个 --check（已进回归）

# 实测装置
pwsh -File tests/p6/verify_moves.ps1 -Pass all      # ★ 端到端全招式验收（30 条配方 + T2）
pwsh -File tests/p6/verify_moves.ps1 -List          # 只列出配方与编号
pwsh -File tests/p6/verify_moves.ps1 -Pass moves -Only 25,26,28    # 只跑指定配方（隔离排查）
pwsh -File tests/p6/verify_moves.ps1 -Pass guard     # 只跑 T2 完美防
pwsh -File tests/p2/inject_phases.ps1 -P1 archer -P2 test_fighter_b -Phases '0x09:0.12' -ButtonMap 'x=TAB' -Shots 3
pwsh -File tests/p3/run_match_watch.ps1 -P1 archer -P2 test_fighter_b -Ai1 8 -Ai2 8 -RunSec 30

# ★ 遥测读数（不开窗口注入，纯 AI 对局 + stdout）：屏幕上有几枚波、隔多少 tick、远距离有没有打中
pwsh -File tests/p4/probe_projectile.ps1 -RunSec 45
pwsh -File tests/p4/probe_projectile.ps1 -P1 test_fighter_a -P2 test_fighter_b -RunSec 45
```

`probe_projectile.ps1` 只改 runtime 副本（探针 `tests/p4/fighter_b_probe.zss` 由它复制并
在 `.def` 里加 `st5`，跑完写回原始字节）。它读 `var(1)` 这一列是为了回答
"冷却到底有没有被写进去" —— 这个问题的答案曾经是"没有"，见 §7.1 的 `changeState` 条目。

`verify_moves.ps1` 的产物（`logs/p6/verify/`）：`report.md`（人读）、`run.csv`（moves 趟逐 tick）、
`run_guard.csv`（T2 趟，**单独一份**，不再被覆盖）、`windows.json`（每条配方的采样窗口）。
注意它会把 `[Keys_P1]` 临时改成 SPACE/RETURN/TAB/BACKSPACE/LSHIFT/LCTRL（本机只有这 6 个键能注入），
跑完无条件还原；跑的过程中不要动键盘。

**本机网络**：外网需手动启动 `http://127.0.0.1:7897`。**push 必须显式带代理**（直连会被掐断）：

```bash
git -c http.proxy=http://127.0.0.1:7897 -c https.proxy=http://127.0.0.1:7897 push origin <branch>
```

---

## 九、交付纪律

- 文档写实话：实测日期 / 真实结果 / 准确路径；**阶段 PASS 与 PR 合并分开报告**
- 未完成必须写 `BLOCKED`，不得写 `PASS`
- 素材许可进 `assets/LICENSE_MANIFEST.csv`；**占位素材绝不能当正式资产验收**
- 不在 `main` 开发；走 `feature/*` + PR（Squash Merge）；一个 PR ≥ 一份 `docs/iterations/YYYYMMDD-<topic>.md`
- 提交前：`git diff --check`、无 logs/导出残留、submodule 指针未动

---

## 十、一页速览

```text
项目       2D 格斗游戏，IKEMEN GO 引擎，自制角色
核心理念   无搓招 / 20+ 招 / 深度来自拆解对手选择
当前阶段   P6（第一个正式美术角色 Archer）功能完成，等试玩验收 + 合并
代码位置   game/chars/archer/          ← Git 真值
运行时     engine/ikemen-go/chars/     ← 由 sync 脚本单向生成
最重要文件 design/characters/archer/movelist.md（招式表，数据实测）
             docs/PROGRESS.md（进展总览 + 清单入口）
             docs/GLOSSARY.md（术语，讨论前先对齐）
回归       pwsh -File scripts/test.ps1 -Full → 26/26 + 91/91
验收       pwsh -File tests/p6/verify_moves.ps1 -Pass all → 30/30 + T2 PASS（Runtime 数字）
下一步     试玩验收（含三个可选技术层好不好玩）→ 合并 main → 解决动画产能 → P7
最大风险   动画产能（20+ 招 = 20+ 段动画），P7 前必须有结论
```
