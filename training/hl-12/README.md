# HL-12　分阶段学习与并行验收

[实验报告](../../RL-HL-12.md) · [验收约定](protocol.md) · [入选配置](selection.json) · [冻结清单](formal/freeze.json) · [完整结果](formal/results.json) · [同开局对照](formal/paired.json)

HL-12 在 16,384 个新开局中赢了 2,876 局（17.55%）。单独运行的 512 局计时为每步 89.86 微秒。它沿用 [HL-11](../hl-11/README.md) 的游戏环境和基础表，属于允许学习参数的 Open 组。程序只接收公开牌面、预告及可推断的牌袋信息。无需外部 TD 教师或付费模型。

## 复核

在原项目内使用 Python 3、zsh、Apple Clang 与同一 Apple Silicon 工具链。所有命令都从本目录执行。保留 HL-7 至 HL-11 的训练和测试档案及 [Meadow 游戏环境](../../benchmarks/meadow-bench/meadow_bench/game.py)。校验依赖 Python 断言。

~~~sh
mkdir -p bin work
clang++ -std=c++20 -mcpu=native -O3 audit.cpp -o bin/audit
python3 -B benchmark.py --verify
python3 -B checks/analysis.py
python3 -B checks/validate.py
~~~

- [benchmark.py](benchmark.py)核对 [16 组种子](formal/starts.json)、程序和表的冻结指纹、原始时钟及全程动作记录。每组只有一批开局，HL-11 原程序与 HL-12 分别从同一个种子重新开始，未共用任何中途决策。测试集排除了 6,038,161 个历史、开发、训练及预热种子。
- [独立裁判](audit.cpp)使用数组棋盘，逐步检查滑动、发牌、终局及算分。[阶段分析](checks/analysis.py)再检查里程碑，并用 [Python 原游戏](replay.py)每版抽 64 局加 32 局胜负不同的配对。单侧下限通过反解二项分布的上尾得到。配对差以同一种子的胜负差为单位计算样本标准误。到达各阶段的棋盘不完全相同，条件转化率只作描述。
- [单核计时](formal/single/timing.clock)是从每组预取 32 局后单独重算得到的。操作系统分配物理核心，单线程进程没有手动绑核。主成绩在 [results.json](formal/results.json) 的 timing 字段。new 和 old 中的步时为多进程并行时的 CPU 记录，不直接用于单核预算。
- [启动脚本](checks/launch.sh)从已经记录的完整组继续，已有正式归档时优先复核。若在同一台机器上重建可执行文件及诊断结果，可按以下顺序执行。版本检查要求二进制指纹相同，其他机器编译结果可能不同。

~~~sh
./release.sh
python3 -B prepare.py
python3 -B checks/reproduce.py
python3 -B checks/usage.py
python3 -B checks/validate.py
~~~

## 训练与淘汰

[准备程序](prepare.py)对所有自玩轨迹核对指纹和开局互斥性。[输入清单](inputs.json)包括 63,488 局训练来源、8,192 局阶段筛选来源和 2,048 局旧开局整局复测。每五局留出一局选择拟合轮数。训练阶段从 1536、3072、6144、6144 与 3072、三张大牌齐备开始，以到达下一阶段为成功。只给滑动后、尚未补牌的棋盘打标签。总牌值与旧表分数相近的样本提供基准成功率，按时间倒序平滑，学习未来估计与当前基准的差异。

[局部拟合](learn.cpp)比较四种时间尺度与目标，训练行列和 2×2 形状的修正值。入选的 3072 阶段采用近期变化分量，乘 270 后合入本来按总牌值分开的两套评分。对应数据在 [part-1.dat](part-1.dat)。[额外图案](patches.cpp)在基础局部修正之后拟合剩余误差。通过[方向编码](geometry.h)把每个角落的两个 2×3 方向映射到 18 位索引，每格压成八类。入选的 [zone-2.dat](zone-2.dat) 和 [zone-3.dat](zone-3.dat) 使用近期概率分量，乘 390。zone-1.dat 和 zone-4.dat 的空文件表示该阶段关闭额外图案。

[首轮筛选](experiments/stage.log)取每个阶段前两名与原配置复测。额外的 [2×3 评分筛选](experiments/zones.log)和[搜索参数比较](experiments/tactics.log)使用同阶段不同开局。各阶段分母不同，不能直接拼成整局胜率。最后比较 [四个完整策略](candidates.py)，按两批开发开局的胜场总数选择，详见[筛选约定](experiments/plan.md)。

| 候选 | 1,536 局新开发开局 | 2,048 局旧开局 | 合计胜场 |
|---|---:|---:|---:|
| 仅更新 3072 阶段评分 | 243 | 307 | 550 |
| 更新评分并调整搜索 | 238 | 365 | 603 |
| 更新评分、三段额外图案和收尾搜索 | 249 | 346 | 595 |
| 两段额外图案和完整搜索调整 | 276 | 352 | **628** |

[开发成绩](experiments/opening.json)与[旧开局复测](experiments/historical.json)只用于选版。[256 局校时](experiments/solo-both-0.json)只用于预算预检。正式版本在第一档就达到校时要求，无需收窄搜索。若只想使用正式策略，完成编译后可按以下示例运行 16 局，种子取自开发区间。

~~~sh
python3 -B - <<'PY'
import subprocess
from benchmark import env,read
a=read('selection.json')['args']
subprocess.run(['bin/opt','16','133500022',*a],env=env(),check=True)
PY
~~~
