# HL-13 奖励牌预判

[实验报告](../../RL-HL-13.md) · [验收协议](protocol.md) · [开发方案](experiments/plan.md) · [入选参数](selection.json) · [正式成绩](formal/results.json) · [配对结果](formal/paired.json)

本版沿用 [HL-12](../hl-12/) 的 16 个模型文件。引擎只读公开棋盘、预告、可推断的普通牌袋计数和奖励牌周期信息。游戏环境负责洗牌和决定哪个位置发奖励牌。合成 12288 或没有合法方向时停局。运行和复核均可离线进行。

## 两项搜索改动

每 21 次预告为一个周期。如果本轮尚未见到奖励牌，且已排除 e 个可以发奖励牌却没有发的位置，下一次预告给出奖励牌的条件概率是 1/(21−e)。只在满足奖励牌的发放条件时使用它。对每个可能出现的预告窗口，先比较看见该窗口后的方向，再对窗口作平均。每个窗口内真实发出的牌仍未知。

- 最大牌为 3072 时，从排除 6 个位置开始给奖励牌分支分配权重。从排除 13 个位置开始，在有足够搜索深度且周期还剩至少两次抽取时，估计下一张普通牌之后紧跟奖励牌的影响。进入更深搜索所用的成本收益门槛乘 1.05。
- 已有 6144、尚未重建 3072 时，提前覆盖整个可用周期。新增的低概率分支只计算一次三层估值，后续各层比较重复使用它。原本已在深算的高概率分支继续使用旧策略。已有 6144 和 3072 之后沿用父版本的策略。

见 [阶段开关](bonus-plan.h)、[根节点搜索](focus.h)、[预告分布](bonus.h)。入选方案在上述两段分别使用环境变量 `FORECAST1=6,13,1,1.05,0`、`FORECAST2=0,21,1,1,1`。五个字段依次是最早开始计算的排除数、考虑第二次抽牌的排除数、奖励牌分支权重系数、加深搜索门槛倍率、是否复用三层估值。**单独运行 bin/opt 时务必带上入选参数和环境变量。** 正式验收程序会自动传入。

## 在原项目中复核

使用 Python 3、zsh 和 Apple Clang。以下命令从本目录运行，保留此前的训练档案与 [Python 游戏](../../benchmarks/meadow-bench/meadow_bench/game.py)。不要禁用断言。复核归档只需编译裁判。正式重跑需要冻结时两个版本的原二进制，换编译器或平台可能无法复现二进制哈希。

~~~sh
mkdir -p bin work
python3 -B prepare.py
clang++ -std=c++20 -mcpu=native -O3 audit.cpp -o bin/audit
python3 -B benchmark.py --verify
python3 -B checks/analysis.py
python3 -B checks/validate.py
~~~

[冻结清单](formal/freeze.json)约束两版引擎、数据和搜索参数。[开局清单](formal/starts.json)在冻结后创建。每组 1,024 局，两版单独从头走完。标准计时另取每组前 32 局重跑。程序比对动作串、终盘、得分和原始进程 CPU 时钟。多进程 CPU 用时和单独运行用时分别列在结果中的 new、old 和 timing 字段。

若计算被中断，在同一台机器执行 `./checks/launch.sh`。它按已完成的块继续计算，归档齐全时转为校验。主日志保存在 `work/benchmark.log`，配对复核结果保存在 `work/report.log`。通过条件见 [验收协议](protocol.md)。

## 开发记录

1. [准备](prepare.py)按种子核对并分离 28,672 局训练材料与 8,192 局续玩材料。每七局中的第一局留作拟合误差检查。训练所用 8,192 局 HL-12 A 和旧档案见 [输入清单](inputs.json)。
2. [训练程序](coach.py)调用 [反事实评估](coach.h)。在同一局面内评估多个合法方向，计算三层或四层搜索与即时评分的差，尝试直接拟合、消去同局面均值和截断极端误差。拟合修正值写回原来的行、列和 2×2 表。四种候选只用于开发测试。记录在 [拟合指纹](training.json)、[初筛](experiments/screen.json)与[复测](experiments/retest.json)。
3. [阶段测试](stages.py)按原轨迹走到目标阶段后，把棋盘交给候选程序续玩。对同一步跨过两个里程碑的游戏，若没有在中间阶段做过决策，则从该项续玩比较中剔除。整局统计仍计入这些里程碑。奖励牌变体见 [策略](tactics.py)、[初筛](experiments/bonus.json)与[复测](experiments/confirm.json)。
4. [选版程序](choose.py)用 2,048 个没参加任何阶段筛选的历史开局和 1,536 个另取的开发开局排名。每种策略都从开局打到终点。按[开发胜场](experiments/development.json)选出一版并做独立速度检查。两批开发结果都不能当作最终成绩。

在同型号机器的干净副本可顺序运行 `./release.sh`、`python3 -B coach.py`、`python3 -B stages.py`、`python3 -B tactics.py`、`python3 -B calibrate.py`、`python3 -B choose.py`。开发程序会复用已有且指纹一致的记录。档案完整时请使用上方复核流程。
