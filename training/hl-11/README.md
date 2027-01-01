# HL-11　三张大牌齐备后的专项评分

> **[后续 16,384 局独立扩测](extended/README.md)** 实测 15.34%（95% 区间 14.79%～15.90%），未复现 17% 的目标。新表在相同开局下比旧表多赢 102 局。下文保留首测记录。

[完整实验报告](../../RL-HL-11.md) · [验收标准](protocol.md) · [训练摘要](training.json) · [入选参数](selection.json) · [正式结果](formal/results.json) · [配对对照](matched/results.json)

## 策略

沿用 [HL-10 第二版](../hl-10/focused/formal/results.json) 的六份表、公开牌袋信息和搜索参数。第七份表 [bridge.dat](bridge.dat) 只在当前棋盘上同时存在 6144、3072 和 1536，且还没有两张 3072 时启用。条件见 [stage.h](stage.h)。根局面选择评分表后，该步的整棵搜索树使用同一份表。换表时清空局面缓存。做出第二张 3072 后切回原评分。该策略属于允许学习参数的 Open 组。未引入外部 TD、神经网络或付费模型。

入选方案保留旧版搜索深度，只替换评分。部署版从当前目录加载模型。使用同一台 Mac 和 Apple Clang 可运行以下命令。最后一条以 123500001 为起始种子复现开发校时的 256 局，耗时随机器和负载变化。

~~~sh
./release.sh
python3 -B - <<'PY'
import subprocess, trial
subprocess.run(['bin/opt','256','123500001',*trial.args],check=True,env=trial.clean())
PY
~~~

## 评分表怎样学出来

1. [数据准备](data.py)逐一检查 HL-7 至 HL-9 的自玩轨迹，核对[输入指纹](inputs.json)，同一开局不会被分到不同集合。所有训练记录以完整对局切分，每五局留出一局选择拟合轮数。每个样本记录滑动完成、未知牌尚未落下时的棋盘。已经做出第二张 3072 的终点只作标签，未混入预测样本。
2. [离线训练](learn.cpp)将牌面总值按 56 分档，旧表分值按 36 分档。用训练局估计各档到达第二张 3072 的概率，样本少的档向相同总牌值的平均值收缩。考虑四个预测信号，包括最终是否成功、两个不同时间尺度的未来成功概率，以及未来局面相对于同进度棋盘的好坏。
3. 入选的 near 信号从阶段终点的成功或失败（1 或 0）开始，按时间倒序计算。每往前一步，给下一局面的估计概率 12% 权重，较远的预测保留 88% 权重。用这份未来估计减去当前局面的估计，除以带下限的伯努利方差后截断到 ±4。这是训练时的平滑，实战不查看实际未来牌序。
4. 用四格外行、内行和角落、边缘、中心的 2×2 局部图案拟合差值。在行列方向、棋盘对称和 1、2 互换下共享参数。每轮按各类图案的平均残差和样本量调整查表值。用[留出结果](experiments/holdout.log)选择各信号的轮数。near 在第三轮的误差最低。将其修正量乘 270，加到 HL-10 的 climb.dat，生成同为 1.25 MiB 的新表。实战没有多一次在线拟合。
5. 在独立的旧残局上对比 [5 种新表和旧表](experiments/sweep.log)，取前两名做[第二次筛选](experiments/confirm.log)。用另一组到达相同阶段的旧局测试[搜索预算](experiments/budget.log)。开发和测速不计入正式结果。[筛选方式](experiments/plan.md)和[全局校时](experiments/calibration-0.json)均归档。

## 如何复核

在原项目中保留历史 HL-7 至 HL-10 和 [Meadow 游戏环境](../../benchmarks/meadow-bench/meadow_bench/game.py)。使用 Python 3、zsh 与 Apple Clang，开启断言，在本目录依次执行。下列命令检查归档、重训表格、逐步核对轨迹，尽量复用已存结果。

~~~sh
mkdir -p bin work
clang++ -std=c++20 -O3 audit.cpp -o bin/audit
python3 -B data.py
python3 -B checks/labels.py
python3 -B checks/rebuild.py
python3 -B checks/screen-check.py
python3 -B trial.py formal --verify
python3 -B checks/supplement.py
python3 -B checks/stages.py
python3 -B checks/control.py
python3 -B checks/validation.py
python3 -B checks/report.py
~~~

- [标签核对](checks/labels.py)用独立的数组棋盘重放所有训练局，逐项对照事件计数。[重训](checks/rebuild.py)在独立目录从原始动作串恢复训练数据并逐字节比对新表。若需生成所有候选表，可在本目录运行 `./learn.sh` 和 `python3 -B mix.py`，中间文件保存在 work 下。
- 正式成绩按普通开局计算，首次合成 12288 或没有合法滑动时停止。[独立裁判](audit.cpp)回放全部正式动作，原 Python 环境另抽检 72 局。每 64 局记录一次进程 CPU 时间。指标为总 CPU 时间除以合法滑动次数，包含开局、清缓存、决策、游戏推进和内存记录，排除固定初始化、预热、文件写入、编译、训练及回放。
- [配对对照](checks/control.py)保留每局第一次到达目标阶段之前的动作。两种策略此前完全相同。回放恢复棋盘、牌袋与随机状态，把新表换回旧表后续玩至终点。没有到达该阶段的对局两版结果相同。独立裁判核对重建的全局动作，控制组不增加正式分母，续玩耗时也不用于比较整局速度。配对差的近似 95% 区间按每局胜负差的样本标准误计算，双侧精确 McNemar 检验只使用胜负不同的对局。
- 同一平台可执行 `./release.sh`、`python3 -B checks/clean-build.py` 和 `python3 -B checks/usage.py`。干净目录编译出的程序须与冻结程序哈希相同，另对每 16 局中的一局重算全部走法。记录深度的诊断版也逐步核对同一批走法。
