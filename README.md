# 面试录屏复盘 · interview-recording-review

**面试官为什么一直追问那 8 个线程？** 回到录屏里的那句话，分清当时说了什么、漏了什么、下次怎么答。

[看完整复盘](examples/synthetic-review.md) · [安装 Skill](#安装与使用) · [本地转写配置](skills/interview-recording-review/references/local-runtime.md)

![合成面试的 02:10 至 02:45，候选人凭直觉选择 8 个线程，复练时要考虑下游请求数。波形为示意。](docs/relisten.svg)

在这个[合成案例](examples/synthetic-review.md)中，“请求量不多”解释不了容量。下一次可以先讲清请求频率、每次请求要查几个服务、每次要等多久。没有测过的部分，列成待验证项。

这是给 Codex 等支持 `SKILL.md` 的助手用的中文 Skill。已有转写可以直接开始。只有录屏或音频时，附带的脚本能在本地转写，保留原时间，标出值得复听的片段。问答归并和复练建议由助手根据材料完成。

## 安装与使用

把这行发给 Codex 安装。

```text
安装这个Skill：https://github.com/wind127/interview-recording-review/tree/main/skills/interview-recording-review
```

也可以手动把 [Skill 目录](skills/interview-recording-review)完整复制到 `~/.codex/skills/` 或你配置的技能目录。

把下面的路径换成你有权处理的录屏。

```text
$interview-recording-review 整理这份面试录屏：/path/to/interview.mp4，保留时间索引并复盘。
```

也可以直接要求“整理并复盘这份面试录像”，由助手按Skill描述选择。

### 在本地转写音视频

需要 Python 3.10 或更新版本。以下命令从仓库根目录运行，使用 CPU。

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe skills/interview-recording-review/scripts/recording.py prepare "interview.mp4" --work-dir "interview/work"
.venv\Scripts\python.exe skills/interview-recording-review/scripts/recording.py transcribe --work-dir "interview/work" --model small --device cpu
```

安装后的Skill仍自带`scripts/requirements.txt`，可直接用其绝对路径安装依赖。Linux/macOS将Python入口改为`.venv/bin/python`。

## 你会得到什么

- 面试时间线与按追问链归并的真实问答。
- 当时回答摘要、支持证据、理解缺口和未覆盖能力。
- 按优先级排列的改进答法、需补事实和复练题。
- 工具可用时增加一页HTML概览；Markdown报告可独立使用。

本地脚本输出`metadata.json`、音频、参考帧，以及分次运行的JSONL/TXT/SRT和运行状态。裁片转写仍使用原录屏时间；已完成的同配置结果可复用，失败结果保留，不把部分识别宣称为完整成功。

默认在录屏旁创建同名文件夹（去掉扩展名）：报告和概览放在根目录，核对材料放在`work/`。例如`面试录屏/某次面试.mp4`的结果保存到`面试录屏/某次面试/`；用户指定位置时以其要求为准。

## 复盘前先确认

- 先征得录音参与者同意，去掉联系方式等无关信息。本地转写和助手读取材料是两个步骤，使用远程模型前请确认会发送哪些内容。

- 自动转写可能漏词、误识别或产生幻觉；重要数字、术语与轻声片段需要复核。
- 没有说话人自动识别；角色由实际语义与录音证据确认。
- 当时回答、项目材料、技术补充与建议答法分开记录。
- 不给未经校准的精确总分或通过概率，未覆盖不等于不掌握。
- Skill发布包只包含通用流程与合成示例，真实录屏和个人复盘是任务资料。

GPU、低显存、依赖兼容和重点裁片示例见[本地运行说明](skills/interview-recording-review/references/local-runtime.md)。CPU是默认路径；需要GPU时按环境显式启用。[faster-whisper官方运行要求](https://github.com/SYSTRAN/faster-whisper#requirements)

## 离线复听清单

在仓库根目录运行下方命令，将 `WORK` 换成已有转写目录。使用其他运行编号时，请一并替换 `primary`。

```bash
python skills/interview-recording-review/scripts/recording.py audit --work-dir WORK --run-id primary
```

`flagged` 列出需核对的行号。`relisten` 给出原录屏起止秒数和触发原因，不输出发言正文。脚本在两端各留两秒，限制在转写区间内，再合并相邻或重叠的窗口。旧任务缺少区间时按可用时间估算。遇到非有限质量值、布尔时间戳或越界概率会提示检查模型输出。

新版完成时记录 JSONL、文本及字幕的 SHA-256，复用或核对前逐一检查。文件改动后请保留原目录，换一个 run-id 重新转写。旧版没有校验值，可以查阅，核对输出 `verified=false`，不会自动复用。校验值只反映文件一致性，不能证明识别准确或来源真实。

## 目录

```text
skills/interview-recording-review/
  SKILL.md
  agents/openai.yaml
  scripts/recording.py
  scripts/requirements.txt
  references/local-runtime.md
  references/review.md
  references/report-template.md
examples/synthetic-review.md
tests/test_recording.py
```

## 验证

[离线评测与复跑方法](evals/QUALITY.md)使用合成样例检验转写片段能否作为引文。

```powershell
python -m unittest discover -s tests -v
```

测试涵盖裁片原时间偏移、越界时间、重复/低置信信号、生成中失败的部分结果保留、完成结果复用及变动音频拒绝。另应在本地用可访问的短音视频做`prepare → transcribe`冒烟检查；转写可读并不证明逐字准确。

采用[MIT许可证](LICENSE)。
