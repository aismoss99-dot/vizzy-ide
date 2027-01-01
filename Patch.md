# Patch.xml — 补全说明

原稿只有 19 条 `DisplayMessage`（VectorOp 9 条 + `Craft.*` 10 条，
其中 `Craft.PeriapsisArgument` 重复了一次）。本文件补全后共 39 条，
顺序为：原有条目在前（去重），新增条目追加在后，id 连续重排 0–39
（Event = 0，DisplayMessage = 1–39，与原稿一致）。

## 补了什么

### VectorOp：9 → 14 个（游戏运行时算子全集，见 `vizzy_runtime_reverse_report.md` 表 B 第 10 行）

| id | op | style | 操作数 |
|---|---|---|---|
| 1–9 | `angle, clamp, cross, dist, dot, min, max, project, scale` | `vec-op-2` | `a=(1,2,3)`, `b=(4,5,6)` |
| 10–14 | `length, norm, x, y, z`（新增） | `vec-op-1` | `a=(1,2,3)` |

### Craft.*：9 个不重复 → 25 个（IDE 目录 `CRAFT_XQUERY` 全集，IDE.html:1983-1989）

- id 15–23：原稿的轨道根数 9 个，去掉重复的第二个 `Craft.PeriapsisArgument`。
- id 24–39（新增）：`Altitude, Apoapsis, ApoapsisTime, Mass, Periapsis,
  PeriapsisTime, Period, Velocity, Position, Planet, Grounded, Destroyed,
  IsPlayer, PartCount, BoundMax, BoundMin`。

## 两处刻意改动（否则测不出结果）

1. **操作数不再全是 `(0,0,0)`**：全零时 dot/dist/cross/scale/project 全为 0，
   angle/norm 更是 0 除 0，和“算子不存在时默认返回 0”无法区分。
   改用 `a=(1,2,3)`、`b=(4,5,6)`，期望结果如下，可逐条对答案：

   | op | 期望（按分量语义推定，`clamp/scale` 存疑） |
   |---|---|
   | angle | ≈12.933（度）或 0.2257（弧度），看返回值即知单位 |
   | clamp | `(1,2,3)`（分量钳位或限长钳位在该输入下都不变） |
   | cross | `(-3,6,-3)` |
   | dist | ≈5.196152 |
   | dot | `32` |
   | min / max | `(1,2,3)` / `(4,5,6)` |
   | project | ≈`(1.662,2.078,2.494)`（a 在 b 上） |
   | scale | `(4,10,18)`（若为分量相乘；若为标量缩放则结果不同） |
   | length / norm | ≈3.741657 / ≈`(0.267,0.535,0.802)` |
   | x / y / z | `1` / `2` / `3` |

2. **向量写法改为游戏原生形式** `<Vector style="vec">` + 三个
   `<Constant number>`（与 `Falcon9_Block5_RTLS.xml`、`a.txt`、`y.txt` 的真实
   游戏导出一致），不再用 IDE 的 `<Constant vector="(…)">` 形式
   （`const.vector`，XML.md §4/§10 注明该形式不保证游戏运行时语义）。

## 注意

- 每条 `Craft.*` 的子节点保留原稿的 `<Constant number="0" />`（craft #0 的
  写法，见 IDE.html 中 craftid 槽位注释）。若当前场景没有 id=0 的载具，
  这一段会全为 0 或异常，需要换成目标载具的 `Craft.NameToID` 包装节点。
- 每条显示 7 秒，39 条约 273 秒播完。只要轨道那段（id 15–30），可删掉
  31 之后的块；只要 VectorOp，把 id 15 之后全删即可。
- 若游戏对某个不存在的 op 直接终止线程，其后所有条目都不会显示——
  按“播到第几条停”即可定位，直接往后拆文件复测。
- **IDE 导入警告**：`IDE.html` / `codeIDE.html` 的块目录里 VectorOp 只有
  `length`、`dot`、`hex` 三个（各 389 个定义），其余 12 个算子导入 IDE
  会被拒。本文件是给游戏实测用的；在游戏验证了算子的参数个数与语义之前，
  不往 IDE 目录里臆造定义（XML.md §10 的原则）。实测通过后再补
  IDE 定义、标签和 DSL 别名。
