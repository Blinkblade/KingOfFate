# 2026-12-10 265 再改：真起跳帧 + 空中后仰 + 箭矢样式

## 一、反馈

「斜射箭射出的箭矢本身位置准确也是斜向下射出（这部分对了），但是跳跃动作还是
不对，目前只是普通的 C 的拉弓动作然后向上平移并后退，而不是真正的后跳向下拉弓
射箭。然后再优化一下箭矢的样式。」

## 二、根因

### 2.1 下蹲帧映射错了

上一轮我拿源包 `action 40` 的帧 **2-4** 当「下蹲蓄力」，但源包的动作语义是：

| 源 action | 帧 | 语义 |
| --- | --- | --- |
| 40 | 40,0-1 | **跳跃起始（下蹲）** |
| 41 / 42 / 43 | 40,2-6 | **上升** |
| 44 / 45 | 40,7-11 | **下落** |

也就是说我用的是**上升帧**。导出确认那三帧是「站立持刀」，根本没有蹬地。

### 2.2 空中播的是站姿拉弓

源包**没有**「空中拉弓」的现成动作，拉弓 14 帧（action 1000）全程脚踩在地上。
直接在空中播它，读起来就是「拉弓动作 + 位移」。

## 三、修法

### 3.1 起跳帧改用正确的源帧

新组 **2681** ← 源 `40,0-1`（下蹲）+ `40,2-3`（上升）：

```text
2681,0  下蹲   3 tick
2681,1  下蹲   3 tick
2681,2  上升   3 tick
2681,3  上升   3 tick
2650,3  举弓   3
2650,6  拉满   4
2650,9  保持   3
2650,10 放箭   5   ← elem 8 @tick 22
2650,11-13 收招 3/3/4
合计 11 元素 / 37 tick
```

### 3.2 空中身体后仰（`angleSet`）

站姿拉弓 + 后仰 = 「空中后仰拉弓」：

```zss
if time < 6                 { angleSet{value: 0} }
if time >= 7 && time < 22   { angleSet{value: -22} }   # 起跳到放箭：明显后仰
if time >= 22 && time < 30  { angleSet{value: -12} }   # 放箭后逐渐回正
if time >= 30               { angleSet{value: 0} }
```

角度必须**分段写**（状态级 `angleSet` 每 tick 都会写回）。

### 3.3 箭矢样式重绘

新增 `tools/make_arrow_sprite.py`（正式工具，不再是 `.tmp` 里的临时脚本）：
45° 斜箭，绯红箭身 + 中线高光、金色箭头 + 白芯、尾部三片箭羽、
暖白渐隐拖尾、整体柔光。

**已接进 `scripts/build_archer_art.ps1`** —— 斜箭是 `set-sprite` 追加的
（`2700,0` 不在 `asset_map.csv` 里），`transcode` 重建会冲掉它，
所以和特效改色一样属于必须重跑的后处理步骤。

## 四、过程中踩的坑

### 4.1 放箭元素算错 → 箭根本没生成（0 伤害）

AIR 里放箭帧 `2650,10` 是**第 8 个元素**（起始 tick 22），我脚本按
`frames[:8]` 求和算成了「elem 9 @tick 27」—— `animElem = 9` 指向了放箭后
一帧，箭永远不发射。表现是状态正常进入、收招正常、但 **0 伤害**。
修正为 `animElem = 8` / 特效 tick 22 后恢复 46 伤害。

> 教训：算「第 N 个元素的起始 tick」要用 `sum(frames[:N-1])`，
> 不是 `sum(frames[:N])`。

### 4.2 截图验证走不通

`tests/p2/inject_phases.ps1` 注入 `0x25+0x0D`（back + S）**没有触发 265**
（22 张 burst 全是站立）—— 它的键位映射与 `verify_moves` 不同。
所以「后仰方向」无法用截图自证，只能由试玩确认。

## 五、验证

```text
verify_moves -Pass moves      39/39 PASS（265 46/55，收招 41 tick）
frame_data 四角色 --check     全 PASS
validate_character archer     0 error / 3 既有 warning
audit_moveset archer          共 0 项
airtool validate              0 error
set-sprite                    560 个未触碰精灵逐字节一致，561 精灵
```

## 六、★ 需要你确认的一点

`angleSet{value: -22}` 的**方向**我按 MUGEN 惯例取「负值 = 逆时针 = 面朝右时
后仰」。引擎 `render.go:313` 是 `Rotate3DZ(angle * π/180)`，屏幕 y 向下，
所以视觉方向需要实际看一眼：

- 如果看起来是**后仰**（上身向远离对手一侧倾）→ 对了；
- 如果是**前倾**（朝对手一侧）→ 把三处符号改成 `+22 / +12` 即可。

## 七、改动文件

| 文件 | 内容 |
| --- | --- |
| `design/characters/archer/asset_map.csv` | +4 行：2681 ← 源 40,0..3 |
| `game/chars/archer/archer.sff` | 561 精灵（+2681 起跳帧 +2700 斜箭） |
| `game/chars/archer/archer.air` | Action 265 重排为 11 元素 |
| `game/chars/archer/archer.zss` | 265：angleSet 分段 + animElem 8 + 特效 tick 22 |
| `tools/make_arrow_sprite.py` | **新增**：斜箭绘制 + 追加（正式工具） |
| `scripts/build_archer_art.ps1` | 末尾接上 `make_arrow_sprite.py` |
