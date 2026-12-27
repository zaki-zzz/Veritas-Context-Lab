# Can we reproduce both score tables? · 能复现哪一张分数表？

```sh
python -B -m veritas.cpu_repeat history
```

The [two archived jobs](LLAMA-CALIBRATION.md) share exactly two items.
For each, every one of the ten reference log scores and all 90 conditional
log scores changed. All 945 schedules switched winners. No top ties occurred.
The prefix and KV cache digests already differ before pairing.
These jobs recorded no CPU model. Length extremes cannot estimate prevalence.

两次存档各自包含同一组长短题。每题前缀的 10 个分数和续写的 90 个分数
全部改变，前缀与缓存摘要在进入配对前已经不同。两次运行内部均无首位并列。
旧日志没有记录 CPU 型号，不能据此推断硬件成因。

## Crossed replay · 交叉复测

Under Actions → Llama 3B integration, select only `repeat`. Each of two
independent Linux jobs starts eight processes in [fixed order](SPEC.md).
Each reads the same frozen export. Download the two llama-repeat artifacts,
unzip into folders 1 and 2 and replay locally with only Python 3.11+.

```sh
python -B -m veritas.cpu_repeat verify 1/repeat.json 2/repeat.json
```

Each outcome records the zero-based adjacent winner, number of tied schedules,
worst margin and SHA-256 of the reference and sorted directed score table.
Each contrast identifies two observations by [process slot, position,
process slot, position], all zero based. Between-job rows compare lane 1
to lane 2. Winners break ties by lower choice index. The 945 schedules reuse
the same measurements. Treat them as dependent.

- **within** repeats a prompt in the same process after the other prompt.
- **process** compares matched first and second requests across processes.
- **order** holds the session setting fixed but changes process and order.
- **precision** pairs default with `session.x64quantprecision=1` at the same position.
- **between** compares identical schedules on two hosted jobs. They may have the same CPU model.

The [ORT option](https://github.com/microsoft/onnxruntime/blob/v1.32.0/include/onnxruntime/core/session/onnxruntime_session_options_config_keys.h#L264-L268)
can affect U8S8 computation on x64. In each process a separate small
integer product checks 16 outputs each at safe and high amplitudes.
The check reports wrong entries even on a valid receipt. It cannot
identify which kernel the full model used.

在工作流中只勾选 repeat。两份回执分别解压到 1 和 2 目录后，第二条命令可离线
复算。顺序比较仍跨进程，两个任务也可能拿到相同型号的 CPU。每项对照给出
两次观测的进程序号和进程内位置，均从零起算。945 套调度共用测量值。
独立小矩阵保留两种输入幅度各 16 个输出及错误数，不能替代对模型算子的追踪。
