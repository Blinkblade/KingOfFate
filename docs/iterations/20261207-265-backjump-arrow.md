# 2026-12-07（二）265 后跳斜下射箭：动作、轨迹、箭身三处重做

## 一、反馈

「后跳向下斜射箭动画特效不对，目前只是直着跳起来平移往后，而不是从地上往后跳
的感觉；射箭更离谱，横着然后一直斜向下，根本不是从天上射出来斜向下。」

## 二、三处根因与修法

### 2.1 轨迹：不是抛物线，是「上升 + 平移 + 急停 + 垂直下落」

旧代码把水平后退写死在起手段，10 tick 后强制 `velSet{x: 0}`：

```zss
if time < 1 {              velSet{x: -5; y: -7.5} }
if time >= 1 && time < 10 { velSet{x: -5} }     # 匀速后退
if time >= 10 {            velSet{x: 0} }       # ★ 半空急停
```

⇒ 前 10 tick 斜着上升，之后**纯垂直下落**，看起来就是「直着跳 + 平移往后」。

现在：下蹲 6 tick 不动 → tick 6 给一次起跳初速 → **x 速度全程保持到落地**，
y 完全交给重力 ⇒ 真正的斜抛物线。

### 2.2 动画：没有蹬地起跳的姿势

原来直接用站姿拉弓 14 帧（源包 action 1000）。现在映射源包跳跃动画
（action 40）的下蹲蓄力帧到新组 **2680**，播完再接拉弓帧：

```text
2680,0-2  下蹲蓄力   6 tick（源 40,2..4）
2650,0-13 拉弓放箭  31 tick
合计 17 元素 / 37 tick，放箭 = elem 14 @tick 26
```

### 2.3 箭身：水平精灵 + 斜向飞行 = 「横着飘」

引擎的 `projectile{}` **没有角度参数** —— 编译器的参数表里只有
`projscale / projclsnscale / projpriority / projremovetime …`，
`projangle` 只存在于**投射物变量查询**（`ProjVar(projangle)`）里。
写进 `projectile{}` 会变成未知参数。

所以箭身必须**自己画成飞行方向**。程序绘制一支 45° 斜箭（绯红箭身 + 金色箭头），
用 `set-sprite` 追加为 **2700,0**，替换原来的水平箭 1005。

## 三、过程中踩的三个坑

### 3.1 ★ `type: A` 状态下蹲会被引擎判为落地（STATE-MISS）

第一版把下蹲也写在 `type: A; physics: A`（空中状态）里，角色前 6 tick 站在
地上不动 ⇒ 引擎认为「空中状态却在地面」= 已落地，**立刻把状态切走**，
探针根本抓不到 265（`STATE-MISS`）。

修法：状态头改 `type: S; physics: N`（站立 + 无物理），起跳瞬间再切空中：

```zss
if time = 6 {
    statetypeSet{statetype: A; physics: A}
    velSet{x: -2.2; y: -7}
}
```

### 3.2 `projangle` 是未知参数

写进 `projectile{}` 后 265 直接 `STATE-MISS`（状态编译不出来）。
查 `bytecode.go:8055-8075` 的参数表确认不存在，才改成自绘箭身。

### 3.3 箭太陡会在对手面前落地（0 伤害）

第一版 `velocity 6,9`（56°）+ `offset 55,-95`：箭从 −151 高度出发，
落地只需 16.8 tick、水平只飞 101 世界，而对手在 117 处 ⇒ **没打到就落地**，
实测 0 伤害（之前能中只是因为旧箭 1005 的判定框有 196 世界宽）。

改成 `velocity 8,8`（45°）+ `offset 55,-80`：落地 17 tick、水平 136 世界 ✓。

## 四、实测轨迹（探针 CSV）

```text
tick  1-6   posY 0.00   dist 120.2   ← 下蹲蓄力，原地不动
tick  7     posY -7.00  dist 130.4   ← 起跳
tick 22     posY -59.20 dist 163.4   ← apex（上升段一直在后退）
tick 28     p2Life 30000 -> 29954    ← 箭命中，46 伤害
tick 38     posY -5.76  dist 198.6   ← 下落段继续后退
tick 39     state 52    posY 0.00    ← 落地
```

总后退 **78px**、跳高 **59px**，上升与下落全程保持后退 —— 是抛物线，
不是「上升 + 平移 + 垂直下落」。

## 五、验证

```text
verify_moves -Pass moves      39/39 PASS（265 46/55，收招 41 tick）
airtool validate              0 error / 3 既有 warning
set-sprite                    556 个未触碰精灵逐字节一致，557 精灵
frame_data 四角色 --check     全 PASS
```

## 六、改动文件

| 文件 | 内容 |
| --- | --- |
| `design/characters/archer/asset_map.csv` | +3 行：2680 ← 源 40,2..4（下蹲蓄力帧） |
| `game/chars/archer/archer.sff` | 556 → 557 精灵（+2680 起跳帧 +2700 斜向箭） |
| `game/chars/archer/archer.air` | Action 265 重排（17 元素）；新增 Action 2700 |
| `game/chars/archer/archer.zss` | 265：站立起手 + `statetypeSet` + 全程后退 + 新箭参数 |

## 七、未做 / 注意

- **斜向箭是程序绘制的**（`.tmp/make_arrow.py`），没有纳入 `tools/`，
  重建 SFF 后需要重新生成并 `set-sprite` 追加 —— 和特效改色一样属于
  「transcode 会冲掉」的后处理步骤，建议后续把这两步都接进
  `build_archer_art.ps1`。
- 箭的判定框是矩形（引擎不支持旋转），45° 箭用 `-55,-55,55,55` 覆盖整支箭。
- 观感（起跳是否像「从地上往后跳」、箭是否像「从天上射下来」）仍需人眼确认。
