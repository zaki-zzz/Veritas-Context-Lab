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

## Observations · 实测结果

[Run](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52111404542) · [Archive digests](evidence/cpu-run.json) · [Lane 1](evidence/cpu-repeat-1.json) · [Lane 2](evidence/cpu-repeat-2.json)

```sh
python -B -m veritas.cpu_evidence
```

16 processes × two fixed length extremes with extra repeats in slots 0 and 1.
40 score tables, 1,880 model calls. Each comparison below aligns one table
with another on the identical input. The last column counts changes across
945 paired schedules per comparison. Every row includes all planned repeats.

共 16 个进程、40 张分数表、1,880 次模型调用。表中每次对照使用相同输入。
最后一列按每次对照 945 个配对方案统计首选变化。表格复用观测值。

| Job | Contrast | Comparisons | Prefix changed | Cache changed | Table changed | Adjacent winner changed | Schedule winners changed |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | within | 4 | 0 | 0 | 0 | 0 | 0/3780 |
| 1 | process | 8 | 0 | 0 | 0 | 0 | 0/7560 |
| 1 | order | 8 | 0 | 0 | 0 | 0 | 0/7560 |
| 1 | precision | 10 | 10 | 10 | 10 | 10 | 9450/9450 |
| 2 | within | 4 | 0 | 0 | 0 | 0 | 0/3780 |
| 2 | process | 8 | 0 | 0 | 0 | 0 | 0/7560 |
| 2 | order | 8 | 0 | 0 | 0 | 0 | 0/7560 |
| 2 | precision | 10 | 0 | 0 | 0 | 0 | 0/9450 |
| 1 vs 2 | between | 20 | 20 | 20 | 20 | 15 | 14175/18900 |

### Matches to the two archived runs · 逐项对照旧存档

Each cell compares the entire 100-term table against both archives.
Each letter in the winner column denotes the adjacent-pair choice.
The two jobs may share a CPU model. Their physical hosts are unknown.

逐表比对全部 100 个分量。首选列按相邻配对计数。只记录 CPU 型号和部分指令特征。

| Job | Setting and input | Earlier two-item run | Earlier 200-item run | Neither | Winner counts |
|---|---|---:|---:|---:|---|
| 1 | 1-L | 0 | 0 | 5 | B × 5 |
| 1 | 1-S | 0 | 0 | 5 | F × 5 |
| 1 | default-L | 5 | 0 | 0 | D × 5 |
| 1 | default-S | 5 | 0 | 0 | G × 5 |
| 2 | 1-L | 0 | 5 | 0 | B × 5 |
| 2 | 1-S | 0 | 5 | 0 | B × 5 |
| 2 | default-L | 0 | 5 | 0 | B × 5 |
| 2 | default-S | 0 | 5 | 0 | B × 5 |

- Job 1 · AMD EPYC 7763 64-Core Processor · avx, avx2, fma. Integer errors, safe 0/128, extreme 48/128. Top ties 0/18,900.
- Job 2 · Intel(R) Xeon(R) 6975P-C · amx_int8, avx, avx2, avx512_vnni, avx512bw, avx512f, avx_vnni, fma. Integer errors, safe 0/128, extreme 0/128. Top ties 0/18,900.

**Each of the 40 score tables has a strictly positive worst margin. Yet the adjacent winner differs in 15 of 20 matched comparisons across jobs.** All 945 schedules change winners in those 15 comparisons. For the other five, the long item's winner is B on both jobs with the option enabled, even though all 100 score components differ.

| Observed job | Setting | Short / long winners | Worst margins, rounded | High-input control errors per process |
|---|---|---|---|---:|
| EPYC 7763 | default | G / D | 0.546759 / 0.648268 | 12/16 |
| EPYC 7763 | 1 | F / B | 0.277215 / 0.083847 | 0/16 |
| Xeon 6975P-C | default and 1 | B / B | 0.050858 / 0.283674 | 0/16 |

Within each job, same-setting repeats, fresh processes and short order reversals preserved the measured tables. Under defaults the EPYC job reproduced both earlier smoke tables and the Xeon job reproduced both calibration tables. Each of these matches covers ten reference and 90 conditional scores. The historical jobs lack CPU metadata.

A post-run [integer check](tests/test_cpu_repeat.py) found that all four EPYC default high-input vectors matched simulated signed 16-bit saturation of adjacent product sums. The other twelve vectors matched exact integer products. This is consistent with [a documented ORT behavior](https://onnxruntime.ai/docs/performance/quantization.html) on the small control graph. The setting removed the control errors while the two jobs still disagreed on the short input. No kernel trace was collected. There is one job per CPU model and only two distinct inputs.

**40 张表各自都通过最坏配对检验，跨任务的 20 组对照仍有 15 组首选不同。** 这 15 组中，每组的 945 套调度均改变首选。另五组都在开启精度选项的长题上，两边都选 B，但每张表的 100 个分量全部不同。两份任务内的同设置重复、进程切换和短序列换序均未改变分数。

默认模式下，EPYC 任务复现了此前两题短测的全部分数，Xeon 任务复现了两题校准分数。事后核对发现，EPYC 默认设置下的四次高幅度整数对照均与相邻乘积之和的 16 位饱和模拟相符。打开选项后小矩阵算对了，两份任务在短题上仍然不同。每种处理器只有一份任务，旧记录没有 CPU 型号，也没有模型执行内核跟踪。固定表上的稳定性结论不能外推到另一次运行。
