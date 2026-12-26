# Threes 合成 12288 的上界证明评测

正式提交要证明 `Threes.UpperBound num den`。从项目的标准开局出发，玩家可根据当前棋盘、预告及全部公开历史选择方向。对每个这样的策略和每个步数上限，合出 12288 的概率都应至多为 `num / den`。有限步内获胜的事件随步数增加而扩大，它们的并集就是最终获胜事件，因此这个定义也约束不限步数的胜率。独立随机化的策略可以先固定自己的随机数，再对确定性策略取平均。

| 现有提交 | 声明 | 本地裁判结果 |
| --- | --- | --- |
| `submissions/unit.json` | 整局胜率 ≤ 1 | 正式接受 |
| `submissions/v71-table.json` | V71 递推表的 17,112 个入口给出的胜率上界均 ≤ 998914632 / 1000000000（通过入口最小失败值计算） | 数值组件通过 |
| 同一份 `v71-table.json` 提交到正式入口 | 整局胜率 ≤ 998914632 / 1000000000 | 拒绝，缺少把具体游戏归约到递推表的证明 |

## 运行

从仓库根目录执行，需要 Python 3.9+ 和本目录 `lean-toolchain` 指定的 Lean 4.19.0，不需要 mathlib。脚本会查找 elan 已安装的对应工具链，也支持通过 `LEAN4_BIN` 指向该版本的 bin 目录。

```sh
python3 benchmarks/win-bound/benchmark.py verify
python3 benchmarks/win-bound/benchmark.py submit benchmarks/win-bound/submissions/unit.json
python3 benchmarks/win-bound/benchmark.py check-table benchmarks/win-bound/submissions/v71-table.json
```

最后一条返回 `component-verified`。把同一文件交给 `submit` 会返回 `rejected` 和退出码 1。`verify` 会重新导出两份证书、重跑规则用例、检查公理依赖，并检验错报数字、缺少证明、分母为零和使用 `sorry` 的提交都被拒绝。V71 原报告的 C++、JavaScript 及布局见证可以另用 `python3 training/v71-win-bound/check.py` 复算。

## Agent 如何提交

在本目录中参考 [Unit.lean](submissions/Unit.lean) 写候选定理。最后加上导出指令，填写分子、分母和输出 JSON 的路径。分子和分母使用整数。辅助定义和引理放在 `Candidate` 命名空间。导出器支持传送定义和定理的证明项，参赛者自定义的归纳类型等声明目前需要改用裁判环境已有类型表示。

```lean
import Threes.Export

theorem Candidate.first : Threes.UpperBound 1 1 := Threes.unitBound
#export_bound Candidate.first as 1 / 1 to "submissions/first.json"
```

用指定工具链在本目录运行 `lake build Threes.Export` 和 `lake env lean 提交文件.lean`，把产生的 JSON 交给 `benchmark.py submit`。裁判固定规则、构造目标类型，并逐条使用 Lean 内核检查证书里的定义和证明。它读取 JSON，参赛者的 Lean 源码只在作者端运行。本地样例不涉及向远端上传。仓库根目录运行 `python3 benchmarks/win-bound/benchmark.py compare A.json B.json` 可比较两份证书。程序重新判定两份整局证明，用整数交叉相乘比较上界，返回 `first`、`second` 或 `tie`；有一项未通过就返回拒绝。

## 数学模型和信任范围

[Game.lean](Threes/Game.lean) 按 [网页游戏引擎](../../dist/engine.js) 的理想独立均匀随机规则建模。每次随机选择使用等概率整数，720720 可被每种实际抽取的选项数整除。开局把九张牌均匀发到不同格子，第一张预告接着抽同一袋。之后每 21 个位置随机选择一个隐藏奖励槽，奖励依次抽候选窗口和牌值。玩家选择方向时可以看到窗口。目标牌在滑动中合成时立刻获胜。计数包括尝试无效方向的策略。规则测试覆盖典型移动和发牌用例。规则对应关系仍需像任何 benchmark 题面一样接受人工审核。

[Judge.lean](Judge.lean) 的正式入口允许 Lean 标准公理 `propext`、`Quot.sound`、`Classical.choice`。V71 的大型整数运算通过固定工具链的 `native_decide` 完成，依赖 `Lean.ofReduceBool`，仅数值入口接受这项额外信任。数值组件来自 [V71Numeric.lean](Threes/V71Numeric.lean)，覆盖入口数、递推最小值和最大值，取整方向写在 [V71.lean](Threes/V71.lean) 中。正式排名入口从另一组固定模块建立环境。

在固定工具链上将同一计算直接改为 `decide +kernel`，归约停在 `Std.Range.forIn'.loop`。独立的 C++、JavaScript、Lean 三次计算给出相同数值。若要进入当前严格排名，仍需把大计算转成内核可检查的证据，例如对分块计算给出可复核的局部不等式。

## V71 整局证明当前进度

- [Bounds.lean](Threes/Bounds.lean) 已证明，若初始平均值和每个合法方向的后继平均值满足给定不等式，则上界对所有策略及所有步数成立。
- [Conservation.lean](Threes/Conservation.lean) 与 [Compact.lean](Threes/Compact.lean) 已从滑动规则证明材料守恒、最少占 16 格时的死局，以及最少占 15 格时任意合法滑动后恰有 15 张牌且任意两个格子都无法再自由配对。[Entries.lean](Threes/Entries.lean) 进一步证明进牌格唯一，落牌与该格所有相邻牌都不能配对时，四个方向立即全部失效。
- [ContactProof.lean](Threes/ContactProof.lean) 用内核计算验证 16 种边界模板和 560 种三张同值牌模板产生的窗口限制。 [Slot.lean](Threes/Slot.lean) 已证明隐藏槽的剩余位置可以按“本次出奖励”和“后续位置出奖励”拆分，且已用过的槽位编号对策略的余下胜局数没有影响。
- [Deal.lean](Threes/Deal.lean) 从每一个合法落点推导普通牌和奖励牌的材料增量。[V71Index.lean](Threes/V71Index.lean) 验证了递推用的二进制计数、后继牌袋奇偶性及滚动存储的页间距。偶数材料量有 64 种入口牌袋，奇数有 60 种，各有 138 个材料量，独立计得 17,112 种组合。
- 尚需证明所有相关真实棋盘的奖励接触都被所列模板覆盖，并从真实开局、牌袋和预告分支推导出 V71 的各条转移不等式及入口覆盖。还需验证滚动数组实现满足这些不等式，并为严格内核入口提供其所需的数值证据。原报告中的推导及独立数值复算可用于核对这些步骤。正式的 99.8914632% 证书尚未产生。

[V71Transfer.lean](Threes/V71Transfer.lean) 把剩余的概率归约写成具体命题 `RefinesGame`。对每种策略和步数，需要把真实随机结果分组，证明总数及胜局数都能对账，并证明各入口组的失败质量满足表中的下界。[V71Conditional.lean](Threes/V71Conditional.lean) 已证明 `RefinesGame → UpperBound 998914632 1000000000`。正式提交必须消去左侧前提。
