# Interview Recording Review

**English** · [简体中文](README.zh-CN.md) · [Read a full review](examples/synthetic-review.md) · [Install the Skill](#install-and-use-the-skill) · [Local transcription setup](skills/interview-recording-review/references/local-runtime.md)

**“Why eight threads?” At 02:10, you answered “Traffic was low.”**

Preparing for a second technical interview in Chinese? This Codex skill turns a recording or transcript into timestamped questions, gaps in your answers and a new question you can rehearse.

[![From 02:10 to 02:45 in a synthetic interview, the candidate guesses eight threads. The practice question asks how two extra calls per request would affect that choice. The waveform is illustrative.](docs/relisten.svg)](examples/synthetic-review.md)

**Try this [mock interview](examples/synthetic-review.md).** Each request now makes two extra service calls. Are eight threads enough? State the request rate, wait time and downstream concurrency limits you would need to measure.

<a id="install-and-use-the-skill"></a>

## Quick start

**Paste into Codex.** Audio setup downloads the model on first use. For an existing transcript, install just the skill and skip the speech runtime.

```text
Install the skill from https://github.com/wind127/interview-recording-review without replacing an existing copy, transcribe only the synthetic practice clip locally and report its first timestamp, segment count and audit result.
```

**First practice.** After restarting Codex, try this fictional exchange before opening a recording.

```text
$interview-recording-review Review this exchange in Chinese and suggest one follow-up question. 02:10–02:45 问：为什么配 8 个线程？答：请求量不多，8 个应该够用。
```

Check that the review keeps **02:10–02:45** and marks capacity as **unverified**.

### Installation and checks

1. Use `skill-installer` to install [skills/interview-recording-review](skills/interview-recording-review) or copy the entire folder to the Codex skills directory (default `~/.codex/skills/`). Preserve any existing installation, virtual environment and configuration. Check for `SKILL.md` and `scripts/recording.py`.
2. Outside the Skill folder, create a separate Python 3.10+ virtual environment for transcription and install the dependencies in the Skill's `scripts/requirements.txt`. Start with a CPU and the multilingual `tiny` model. Choose a stable local cache directory. The first download requires a connection and usually no key. If offline or missing download permissions, ask the user to configure access locally or point to an existing model. **Working from transcripts alone?** Skip the speech environment.
3. Use a short synthetic speech clip to check the `prepare → transcribe → audit` sequence below. Confirm the transcript uses the original timestamps, `segments` is greater than 0 and `verified` is `true`. Return the paths to the Skill, Python and model cache, plus reusable commands. During installation, leave the user's recordings alone and do not search for them. If the model isn't ready, explain what remains.

Restart Codex and type `$` in a new chat to find `interview-recording-review`. Confirm that participants consent and the assistant may read the material. Replace the path below with your transcript, audio or recording. If you're in a different session from the installation, include the Python and model paths you received.

```text
$interview-recording-review Review /path/to/interview.mp4. Keep the original timestamps, group questions and answers by follow-up and suggest practice exercises.
```

### Transcribe audio or video locally

**Set up a private test folder.** Use Git, Python 3.10+ and Windows PowerShell in a new folder outside the repository. The speech example also needs a local Simplified Chinese voice. It uses no microphone or personal recordings.

```powershell
git clone https://github.com/wind127/interview-recording-review.git
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r interview-recording-review/requirements.txt
$tool = "interview-recording-review/skills/interview-recording-review/scripts/recording.py"
```

**Make a short WAV.** In the same terminal, synthesize a question about choosing eight threads and a reply about low traffic. If you have no Chinese voice installed, use a locally generated Mandarin WAV named `practice.wav` and skip this block.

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

**Transcribe and check the example** in the same terminal. Allow time for the first model download.

```powershell
.venv\Scripts\python.exe $tool prepare "practice.wav" --work-dir "practice/work"
.venv\Scripts\python.exe $tool transcribe --work-dir "practice/work" --model tiny --device cpu --language zh --model-cache "models"
.venv\Scripts\python.exe $tool audit --work-dir "practice/work" --run-id primary
```

Look for **`segments` greater than 0** and **`"verified": true`**. Open `practice/work/runs/primary/transcript.txt`, check that a nonempty line has a time range within the clip and replay it. The audit checks file integrity only. In one CPU run, `tiny` returned two segments but misheard “请求量不多” (low request volume). Listen for the phrase and check the thread count yourself.

**For your own material**, replace `practice.wav` with an authorized file and use a new `--work-dir` in all three commands. Keep results outside the repository. When trying the `small` model, use a new `--run-id` for transcription and audit. On Linux and macOS, supply a synthetic WAV, replace `.venv\Scripts\python.exe` with `.venv/bin/python` and `$tool` with the script path. See [runtime options](skills/interview-recording-review/references/local-runtime.md).

### Optional practice

```text
$interview-recording-review Review this synthetic exchange. Keep the timestamps and give me one practice question.
02:10–02:45 Interviewer — Why eight threads? Candidate — Traffic is low, so eight should be enough. Requests queue up when we exceed capacity.
```

Compare the response with the [sample report](examples/synthetic-review.md). Check that your original answer and the proposed answer appear separately.

## What you get

- A timeline and the actual questions and answers grouped by follow-up.
- A summary of what you said, supporting evidence, gaps in understanding and skills the interview never covered.
- Prioritized suggestions for stronger answers, facts to gather and questions to rehearse.
- A one-page HTML overview when the tools are available. You can use the Markdown report on its own.

The local script produces `metadata.json`, audio, reference frames and separate JSONL, TXT, SRT and status files for each run. Clips retain the source recording's timestamps. The script can reuse completed runs with matching settings. It preserves failed runs and marks partial transcription as incomplete.

If a previous run left files without a matching index, use another `--work-dir` for preparation or a new `--run-id` for transcription. Use `--force` only when you intend to replace the existing outputs. The selected range must contain audio samples. Reference frames use millisecond filenames, so `--frame-every` must be at least 0.001 seconds.

Preparation preserves delayed audio starts and gaps in the recording timeline as silence. If an earlier transcript drifts ahead of the recording, prepare the original media in a new work directory and transcribe again. Existing files keep their old timestamps.

By default, the Skill creates a folder next to the recording using its name without the extension. The report and overview go at the top level and supporting material in `work/`. For example, `面试录屏/某次面试.mp4` produces `面试录屏/某次面试/` unless you specify another location.

## Before reviewing

- Get consent from the people recorded. Remove unrelated information such as contact details. Local transcription and assistant access are separate steps. Confirm what would leave your device before using a remote model.
- Transcription can omit, mishear or invent words. Recheck numbers, technical terms and quiet passages.
- There is no automatic speaker identification. Confirm roles from the conversation and recording.
- Keep original answers, project materials, technical context and suggested answers separate.
- Avoid precise overall scores or pass probabilities without calibration. An untested skill is still an open question.
- The public Skill package includes only general procedures and synthetic examples. Real recordings and personal reviews belong with your own work.

The [local runtime guide](skills/interview-recording-review/references/local-runtime.md) covers GPUs, low VRAM, dependency compatibility and selecting clips for closer review. CPU is the default. Enable GPU support explicitly for your environment. See the [faster-whisper requirements](https://github.com/SYSTRAN/faster-whisper#requirements).

## Generate an offline listening checklist

Run this in the repository root. Replace `WORK` with your transcription directory and `primary` with the run ID you used.

```bash
python skills/interview-recording-review/scripts/recording.py audit --work-dir WORK --run-id primary
```

`flagged` lists the lines to check. `relisten` gives start and end times in seconds on the original recording and the reason for each flag, without the spoken text. The script adds two seconds at each end within the transcribed range, then merges adjacent or overlapping windows. For older jobs without a recorded range, it estimates the bounds from available timestamps. Nonfinite quality values, Boolean timestamps and out-of-range probabilities trigger a prompt to inspect model output.

Current runs record SHA-256 digests of the JSONL, text and subtitles on completion. The script checks each file before reuse or audit. If a file changes, keep the original directory and transcribe under a different run ID. You can read older runs without checksums. Their audits return `verified=false` and they are never reused automatically. Checksums establish file consistency. They cannot prove recognition accuracy or authenticity.

## Files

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

## Verification

The [offline evaluation and replay guide](evals/QUALITY.md) uses synthetic examples to test whether transcript excerpts can serve as quotations.

```powershell
python -m unittest discover -s tests -v
```

The tests cover clip offsets, out-of-range timestamps, repetition and low-confidence signals, retaining partial output after failure, reusing completed runs and rejecting modified audio. Also run a local `prepare → transcribe` smoke test with a short, authorized recording. A readable transcript can still contain errors.

[MIT license](LICENSE)

---

![privacy](https://img.shields.io/badge/privacy-local--first-007f72?style=flat-square) ![stack](https://img.shields.io/badge/stack-Agent%20Skill%20%7C%20Whisper-3265bc?style=flat-square) [![license](https://img.shields.io/badge/license-MIT-536579?style=flat-square)](LICENSE) [![Quality](https://github.com/wind127/interview-recording-review/actions/workflows/quality.yml/badge.svg)](https://github.com/wind127/interview-recording-review/actions/workflows/quality.yml)
