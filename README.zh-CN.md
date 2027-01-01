# 面试录屏复盘 · interview-recording-review

[English](README.md) · **简体中文** · [看完整复盘](examples/synthetic-review.md) · [一键安装](#安装与使用) · [本地转写配置](skills/interview-recording-review/references/local-runtime.md)

**02:10，面试官问“为什么配 8 个线程？”你只答了“请求量不多”。**

准备下一轮技术面试时，用这款中文 Codex 技能从录屏、音频或转写里找回原问答，定位漏答的细节，再换一道题练习。

[![合成面试的 02:10 至 02:45，候选人凭直觉选择 8 个线程，复练时要考虑下游请求数。波形为示意。](docs/relisten.svg)](examples/synthetic-review.md)

**拿[合成案例](examples/synthetic-review.md)练一次。** 每个请求多查两个外部服务，8 个线程还够吗？先列出请求频率、每次等待时间和下游并发限制，标出还没测过的量。

<a id="安装与使用"></a>

## 快速开始

**一键安装 Prompt**　复制给 Codex。转写模型首次使用需要下载。已有文字稿时，只装技能即可。

```text
请按 https://github.com/wind127/interview-recording-review 安装技能，保留已有版本不覆盖，仅在本地转写下方合成练习音频，返回首个时间戳、片段数和核验结果。
```

**首次练习。** 重启 Codex 后先试这段虚构问答，无需打开录屏。

```text
$interview-recording-review 复盘这段问答，给一道追问题。02:10–02:45 问：为什么配 8 个线程？答：请求量不多，8 个应该够用。
```

核对复盘是否保留 **02:10–02:45**，并把容量是否合理标成**尚未验证**。

**正式安装与验收**

1. 用 `skill-installer` 安装 [skills/interview-recording-review](skills/interview-recording-review)，或将这个文件夹完整复制到 Codex 的技能目录（默认 `~/.codex/skills/`）。保留已有同名安装、虚拟环境和配置，核对 `SKILL.md` 与 `scripts/recording.py`。
2. 在技能目录外给转写单独建 Python 3.10+ 虚拟环境，安装技能自带的 `scripts/requirements.txt`。初次部署可用 CPU 和多语种 `tiny` 模型，缓存放在本地固定目录。首次下载需联网，通常无需密钥。缺下载权限或离线时，再请用户在本机配置网络或指定已有模型路径。**只处理已有转写**时可跳过语音环境。
3. 用短合成语音验证下方 `prepare → transcribe → audit`，检查文本带原始时间、`segments` 大于 0 且 `verified` 为 `true`。返回技能、Python 和模型缓存的路径及可复用的命令。安装时不要搜索或处理用户的录屏。模型未就绪时说明尚缺的步骤。

重启 Codex，在新对话用 `$` 找到 `interview-recording-review`。确认参与者同意、助手有权读取后，把下方路径换成自己的转写、音频或录屏。若安装与使用分属不同会话，附上前面返回的 Python 和模型路径。

```text
$interview-recording-review 复盘 /path/to/interview.mp4，保留原时间，按追问整理问答和复练建议。
```

### 在本地转写音视频

**准备独立的测试目录。** 需要 Git、Python 3.10+ 和 Windows PowerShell。在仓库外新建本地私有目录，打开终端。下面的语音示例还需要已安装的简体中文语音包，无需麦克风或个人录屏。

```powershell
git clone https://github.com/wind127/interview-recording-review.git
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r interview-recording-review/requirements.txt
$tool = "interview-recording-review/skills/interview-recording-review/scripts/recording.py"
```

**生成练习音频。** 在同一个终端运行下方命令，合成一段有关线程数量的普通话问答。如果没有中文语音包，可改用本机合成的普通话 WAV 文件，命名为 `practice.wav`，跳过这段命令。

```powershell
if (Test-Path -LiteralPath 'practice.wav') { throw 'Choose a fresh folder.' }
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voice.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::NotSet, [System.Speech.Synthesis.VoiceAge]::NotSet, 0, [CultureInfo]'zh-CN')
    $voice.SetOutputToWaveFile((Join-Path $PWD 'practice.wav'))
    $voice.Speak('为什么设置八个线程？因为请求量不多，我觉得八个线程应该够用。')
} finally {
    $voice.Dispose()
}
```

**转写并核对样例。** 继续在同一个终端运行，首次下载模型需要一些时间。

```powershell
.venv\Scripts\python.exe $tool prepare "practice.wav" --work-dir "practice/work"
.venv\Scripts\python.exe $tool transcribe --work-dir "practice/work" --model tiny --device cpu --language zh --model-cache "models"
.venv\Scripts\python.exe $tool audit --work-dir "practice/work" --run-id primary
```

确认 **`segments` 大于 0** 且 **`"verified": true`**。打开 `practice/work/runs/primary/transcript.txt`，找到有文字的片段，确认起止时间在音频时长内，回听对应原声。核验只检查文件完整性。一次 CPU 实测中，`tiny` 输出了两段，却听错了“请求量不多”。试着回听这句话，再核对线程数。

**使用自己的素材时**，把 `practice.wav` 换成获准处理的文件路径，并在三条命令里统一使用新的 `--work-dir`，结果保存在仓库外。换用 `small` 模型时，转写与核验命令都要改用新的 `--run-id`。Linux 和 macOS 用户请自备合成 WAV，把 `.venv\Scripts\python.exe` 换成 `.venv/bin/python`，把 `$tool` 换成脚本路径。更多选项见[运行说明](skills/interview-recording-review/references/local-runtime.md)。

### 可选练习

```text
$interview-recording-review 复盘这段合成问答，保留时间并给一道复练题。
02:10–02:45 问：为什么是 8 个线程？答：请求量不多，8 个应该够用。超过容量时会排队。
```

对照[示例报告](examples/synthetic-review.md)，检查“当时回答”和“建议答法”是否分开。

## 你会得到什么

- 面试时间线与按追问链归并的真实问答。
- 当时回答摘要、支持证据、理解缺口和未覆盖能力。
- 按优先级排列的改进答法、需补事实和复练题。
- 工具可用时增加一页 HTML 概览。Markdown 报告可独立使用。

本地脚本输出 `metadata.json`、音频、参考帧，以及分次运行的 JSONL、TXT、SRT 和运行状态。裁片转写仍使用原录屏时间；已完成的同配置结果可复用，失败结果保留，不把部分识别宣称为完整成功。

如果上次运行留下了文件却没有对应索引，准备媒体时换一个 `--work-dir`，转写时换一个 `--run-id`。仅在确实要替换原结果时使用 `--force`。选区内必须有音频采样。参考帧文件名精确到毫秒，`--frame-every` 最小为 0.001 秒。

音轨晚于画面开始或中间断音时，准备步骤会用静音保留相应的时间间隔。如果旧转写的时间戳比原声提前，请在新工作目录中从原录屏重新准备和转写。已有文件的时间戳不会自动调整。

默认在录屏旁创建同名文件夹（去掉扩展名）：报告和概览放在根目录，核对材料放在`work/`。例如`面试录屏/某次面试.mp4`的结果保存到`面试录屏/某次面试/`；用户指定位置时以其要求为准。

## 复盘前先确认

- 先征得录音参与者同意，去掉联系方式等无关信息。本地转写和助手读取材料是两个步骤，使用远程模型前请确认会发送哪些内容。
- 自动转写可能漏词、误识别或产生幻觉；重要数字、术语与轻声片段需要复核。
- 没有说话人自动识别；角色由实际语义与录音证据确认。
- 当时回答、项目材料、技术补充与建议答法分开记录。
- 不给未经校准的精确总分或通过概率，未覆盖不等于不掌握。
- Skill 发布包只包含通用流程与合成示例，真实录屏和个人复盘是任务资料。

GPU、低显存、依赖兼容和重点裁片示例见[本地运行说明](skills/interview-recording-review/references/local-runtime.md)。CPU 是默认路径。需要 GPU 时按环境显式启用。[faster-whisper官方运行要求](https://github.com/SYSTRAN/faster-whisper#requirements)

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

---

![privacy](https://img.shields.io/badge/privacy-local--first-007f72?style=flat-square) ![stack](https://img.shields.io/badge/stack-Agent%20Skill%20%7C%20Whisper-3265bc?style=flat-square) [![license](https://img.shields.io/badge/license-MIT-536579?style=flat-square)](LICENSE) [![Quality](https://github.com/wind127/interview-recording-review/actions/workflows/quality.yml/badge.svg)](https://github.com/wind127/interview-recording-review/actions/workflows/quality.yml)
