"""验证时间、证据保存及复用，不把识别文本当作准确率测试。"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/interview-recording-review/scripts/recording.py'
SPEC = importlib.util.spec_from_file_location('recording_under_test', SCRIPT)
recording = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recording)


@dataclass
class Segment:
    start: float
    end: float
    text: str
    avg_logprob: float = -0.2
    no_speech_prob: float = 0.1
    compression_ratio: float = 1.2


class Tests(unittest.TestCase):
    def test_original_timeline_and_clamp(self):
        row = recording.normalize_segment(Segment(-0.1, 3, '合成文本'), 910, 2)
        self.assertEqual((row['start'], row['end']), (910, 912))
        self.assertIn('timestamp_clamped', row['quality_flags'])
        self.assertEqual(recording.timestamp(row['start'], True), '00:15:10,000')
        self.assertIsNone(recording.normalize_segment(Segment(3, 4, '幻觉'), 910, 2))

    def test_finite_selection_and_prepare_offset(self):
        self.assertEqual(recording.selection(280, 900, 400, 500), (400, 500))
        for start, end in [(0, 500), (500, 500), (300, 901), (float('nan'), 500)]:
            with self.assertRaises(ValueError):
                recording.selection(280, 900, start, end)

    def test_low_confidence_is_flagged_not_silently_deleted(self):
        row = recording.normalize_segment(Segment(0, 1, '待核对', -1.2, 0.7, 3), 0, 2)
        self.assertEqual(row['text'], '待核对')
        self.assertEqual(set(row['quality_flags']),
                         {'possible_repetition', 'possible_non_speech', 'low_model_confidence'})

    def test_non_text_fields_do_not_turn_into_transcript_quotes(self):
        for value in [None, False, 42, [], {"text": "placeholder"}]:
            with self.subTest(value=value):
                self.assertIsNone(recording.normalize_segment(dict(start=0, end=1, text=value), 60, 5))
        segment = recording.normalize_segment(dict(start=0, end=1, text="42"), 60, 5)
        self.assertEqual(segment['text'], "42")

    def setup_work(self, path):
        audio = path / 'audio.flac'
        audio.write_bytes(b'synthetic-fixture-not-real-audio')
        recording.save_json(path / 'metadata.json', {
            'audio': 'audio.flac', 'audio_sha256': recording.fingerprint(audio),
            'selection_start': 280, 'selection_end': 282,
        })
        return recording.parser().parse_args(['transcribe', '--work-dir', str(path)])

    def fake_runtime(self, failing=False):
        module = types.ModuleType('faster_whisper')

        class FakeModel:
            def __init__(self, *args, **kwargs):
                pass

            def transcribe(self, *args, **kwargs):
                def stream():
                    yield Segment(0, 1, '合成一句')
                    if failing:
                        raise RuntimeError('模拟生成中途失败')
                    yield Segment(1, 2, '合成二句')
                return stream(), {'duration': 2}

        module.WhisperModel = FakeModel
        module.BatchedInferencePipeline = object
        return module

    def test_blank_lines_do_not_split_cues_or_destroy_raw_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            text = '第一行\r\n\r\n第二行'
            recording.write_results([Segment(0, 1, text)], output, 0, 2, {}, output / 'run.json')
            self.assertEqual(json.loads((output / 'segments.jsonl').read_text(encoding='utf-8'))['text'], text)
            cue = (output / 'transcript.srt').read_text(encoding='utf-8')
            self.assertEqual(cue, '1\n00:00:00,000 --> 00:00:01,000\n第一行 第二行\n\n')
            self.assertEqual(len((output / 'transcript.txt').read_text(encoding='utf-8').splitlines()), 1)

    def test_midstream_failure_preserves_partial_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            args = self.setup_work(path)
            with patch.dict(sys.modules, {'faster_whisper': self.fake_runtime(failing=True)}):
                with self.assertRaisesRegex(RuntimeError, '中途失败'):
                    recording.transcribe(args)
            output = path / 'runs/primary'
            state = json.loads((output / 'run.json').read_text(encoding='utf-8'))
            self.assertEqual(state['status'], 'failed')
            self.assertEqual(state['segments_written'], 1)
            self.assertIn('00:04:40', (output / 'transcript.txt').read_text(encoding='utf-8'))
            with self.assertRaises(FileExistsError):
                recording.transcribe(args)

    def test_completed_results_are_reused(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            args = self.setup_work(path)
            with patch.dict(sys.modules, {'faster_whisper': self.fake_runtime()}):
                recording.transcribe(args)
            output = path / 'runs/primary'
            before = (output / 'segments.jsonl').stat().st_mtime_ns
            recording.transcribe(args)
            self.assertEqual((output / 'segments.jsonl').stat().st_mtime_ns, before)
            state = json.loads((output / 'run.json').read_text(encoding='utf-8'))
            self.assertEqual(state['status'], 'complete')
            self.assertEqual(state['processed_original_range'], [280, 282])

    def test_run_without_state_preserves_existing_evidence(self):
        for name in (*recording.RESULT_FILES, 'clip.flac'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                args = self.setup_work(work)
                output = work / 'runs/primary'
                output.mkdir(parents=True)
                (output / name).write_bytes(b'previous run')
                with patch.dict(sys.modules, {'faster_whisper': self.fake_runtime()}):
                    with self.assertRaises(FileExistsError):
                        recording.transcribe(args)
                self.assertEqual((output / name).read_bytes(), b'previous run')
                self.assertFalse((output / 'run.json').exists())

    def test_save_json_does_not_claim_an_unrelated_temporary_file(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            previous = work / 'run.json.tmp'
            previous.write_bytes(b'previous run')
            recording.save_json(work / 'run.json', {'status': 'complete'})
            self.assertEqual(previous.read_bytes(), b'previous run')

    def prepare_fixture(self, work, *args):
        source = work / 'source.mkv'
        source.write_bytes(b'synthetic')
        stream = types.SimpleNamespace(index=0, type='audio', codec_context=types.SimpleNamespace(name='flac'))
        streams = type('Streams', (list,), {'audio': [stream], 'video': [object()]})([stream])
        av = types.SimpleNamespace(time_base=1, open=lambda _: nullcontext(
            types.SimpleNamespace(streams=streams, duration=2)))
        def audio(executable, source, destination, start, duration):
            destination.write_bytes(b'new audio')
        options = recording.parser().parse_args([
            'prepare', str(source), '--work-dir', str(work), '--frame-every', '1', *args])
        with patch.dict(sys.modules, {'av': av}), patch.object(recording, 'ffmpeg_executable'), \
                patch.object(recording, 'extract_audio', side_effect=audio):
            recording.prepare(options)

    def test_prepare_protects_orphans_even_without_metadata(self):
        for name in ('audio.flac', 'frames/frame-0000000000.jpg'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                target = work / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(b'keep me')
                with patch.object(recording.subprocess, 'run'), self.assertRaises(FileExistsError):
                    self.prepare_fixture(work)
                self.assertEqual(target.read_bytes(), b'keep me')
                self.assertFalse((work / 'metadata.json').exists())
                if name.startswith('frames/'):
                    self.assertFalse((work / 'audio.flac').exists())

    def test_failed_frame_extraction_keeps_last_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            self.setup_work(work)
            old = {path.name: path.read_bytes() for path in work.iterdir()}
            with patch.object(recording.subprocess, 'run', side_effect=RuntimeError('frame')), \
                    self.assertRaisesRegex(RuntimeError, 'frame'):
                self.prepare_fixture(work, '--force')
            for name, value in old.items():
                self.assertEqual((work / name).read_bytes(), value)

    def test_locked_metadata_rolls_back_audio_and_reference_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            self.setup_work(work)
            (work / 'frames').mkdir()
            prior = work / 'frames/frame-0000000000.jpg'
            prior.write_bytes(b'old frame')
            old = {file: file.read_bytes() for file in work.rglob('*') if file.is_file()}
            publish = recording.publish
            def fail_last(staged, destination, overwrite):
                if destination == work / 'metadata.json':
                    raise PermissionError('index locked')
                publish(staged, destination, overwrite)
            def make_frame(command, **kwargs):
                Path(command[-1]).write_bytes(b'fresh image')
            with patch.object(recording, 'publish', side_effect=fail_last), \
                    patch.object(recording.subprocess, 'run', side_effect=make_frame), \
                    self.assertRaisesRegex(PermissionError, 'index locked'):
                self.prepare_fixture(work, '--force')
            for file, value in old.items():
                self.assertEqual(file.read_bytes(), value)
            self.assertFalse((work / 'frames/frame-0000001000.jpg').exists())

    def test_missing_frame_does_not_reuse_a_stale_image(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            old = work / 'frames/frame-0000000000.jpg'
            old.parent.mkdir()
            old.write_bytes(b'old image')
            with patch.object(recording.subprocess, 'run'):
                self.prepare_fixture(work, '--force')
            meta = json.loads((work / 'metadata.json').read_text(encoding='utf-8'))
            self.assertEqual(meta['frames'], [])
            self.assertEqual(old.read_bytes(), b'old image')

    def test_changing_source_aborts_before_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            def append_source(*args, **kwargs):
                with (work / 'source.mkv').open('ab') as stream:
                    stream.write(b'still recording')
            with patch.object(recording.subprocess, 'run', side_effect=append_source):
                with self.assertRaisesRegex(ValueError, '输入媒体发生变化'):
                    self.prepare_fixture(work)
            self.assertFalse((work / 'audio.flac').exists())
            self.assertFalse((work / 'metadata.json').exists())

    def test_recovery_copy_survives_a_rollback_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            original = work / 'audio.flac'
            original.write_bytes(b'old audio')
            staging = work / 'staging'
            staging.mkdir()
            (staging / 'audio.flac').write_bytes(b'new audio')
            (staging / 'metadata.json').write_bytes(b'new metadata')
            replace = Path.replace
            def fail_after_audio(path, target):
                if path == staging / 'audio.flac':
                    return replace(path, target)
                raise PermissionError('locked')
            with patch.object(Path, 'replace', fail_after_audio), self.assertRaisesRegex(RuntimeError, '备份'):
                recording.publish_preparation(staging, work, [], True)
            backups = list(work.glob('.prepare-backup-*/audio.flac'))
            self.assertEqual([p.read_bytes() for p in backups], [b'old audio'])

    def test_frame_step_cannot_reuse_millisecond_filenames(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(recording.subprocess, 'run'):
            with self.assertRaisesRegex(ValueError, 'frame-every'):
                self.prepare_fixture(Path(directory), '--frame-every', '0.0009')

    def test_header_only_audio_is_rejected_but_silence_with_samples_is_valid(self):
        frames = []
        container = types.SimpleNamespace(streams=types.SimpleNamespace(audio=[object()]),
                                          decode=lambda **kwargs: iter(frames))
        av = types.SimpleNamespace(open=lambda _: nullcontext(container))
        with patch.dict(sys.modules, {'av': av}), patch.object(recording.subprocess, 'run'):
            with self.assertRaisesRegex(ValueError, '采样'):
                recording.extract_audio('ffmpeg', 'input.mkv', Path('test.flac'), 2, 1)
            frames.append(types.SimpleNamespace(samples=16000))
            recording.extract_audio('ffmpeg', 'input.mkv', Path('test.flac'), 0, 1)

    def test_new_state_cannot_replace_a_concurrent_run(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.json'
            recording.save_json(path, {'status': 'running'}, overwrite=False)
            with self.assertRaises(FileExistsError):
                recording.save_json(path, {'status': 'complete'}, overwrite=False)
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'status': 'running'})

    def test_real_clip_keeps_audio_offset_and_packet_gaps(self):
        try:
            import av
            ffmpeg = recording.ffmpeg_executable(os.environ.get('IMAGEIO_FFMPEG_EXE'))
        except (ImportError, RuntimeError):
            self.skipTest('需要 PyAV 和 FFmpeg')
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.mkv'
            dest = Path(directory) / 'clip.flac'
            # The picture starts at zero. Sound starts at 0.5 s with a 50 ms gap at 1 s.
            subprocess.run([
                ffmpeg, '-v', 'error', '-nostdin', '-f', 'lavfi', '-i', 'color=size=64x48:duration=2',
                '-f', 'lavfi', '-i', 'sine=frequency=500:sample_rate=16000:duration=2',
                '-af', "asetnsamples=n=160,aselect='between(t,0.5,0.99)+gte(t,1.05)'",
                '-c:v', 'ffv1', '-c:a', 'pcm_s16le', str(source)
            ], check=True, timeout=30)
            recording.extract_audio(ffmpeg, source, dest, 0.25, 1.5)
            with av.open(str(dest)) as audio:
                pcm = b''.join(bytes(frame.planes[0])[:frame.samples * 2]
                               for frame in audio.decode(audio=0))
            self.assertEqual(len(pcm), 48000)
            self.assertFalse(any(pcm[:8000]))
            self.assertTrue(any(pcm[8000:24000]))
            self.assertFalse(any(pcm[24000:25600]))
            self.assertTrue(any(pcm[25600:]))

    def test_modified_output_cannot_be_reused_or_marked_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            args = self.setup_work(path)
            with patch.dict(sys.modules, {'faster_whisper': self.fake_runtime()}):
                recording.transcribe(args)
            output = path / 'runs/primary'
            (output / 'transcript.srt').write_text('edited', encoding='utf-8')
            with self.assertRaisesRegex(FileExistsError, 'transcript.srt'):
                recording.transcribe(args)
            with self.assertRaisesRegex(ValueError, 'transcript.srt'):
                recording.audit_run(output)
            self.assertEqual((output / 'transcript.srt').read_text(encoding='utf-8'), 'edited')

    def test_audit_lists_only_flagged_original_ranges_without_speech(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            state = {'status': 'complete'}
            rows = [Segment(0, 1, '保密内容'), Segment(1, 2, '复核文本', avg_logprob=-2)]
            recording.write_results(rows, output, 280, 2, state, output / 'run.json')
            recording.save_json(output / 'run.json', state)
            audit = recording.audit_run(output)
            self.assertFalse(audit['verified'])
            self.assertEqual(audit['segments'], 2)
            self.assertEqual(audit['flagged'], [
                {'line': 2, 'start': 281, 'end': 282, 'flags': ['low_model_confidence']}])
            self.assertNotIn('复核文本', json.dumps(audit, ensure_ascii=False))

    def test_merged_relisten_window_does_not_cross_selected_range(self):
        rows = [dict(start=104, end=105, flags=['b']), dict(start=101, end=103, flags=['a'])]
        self.assertEqual(recording.relisten_windows(rows, 100, 6),
                         [dict(start=100, end=106, flags=['a', 'b'])])
        with self.assertRaises(ValueError):
            recording.normalize_segment(dict(start=1, end=2, text='ok', no_speech_prob=1.2), 0, 3)

    def test_changed_audio_does_not_reuse_old_result(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            args = self.setup_work(path)
            with patch.dict(sys.modules, {'faster_whisper': self.fake_runtime()}):
                recording.transcribe(args)
            (path / 'audio.flac').write_bytes(b'changed-audio')
            with self.assertRaisesRegex(ValueError, '已变动'):
                recording.transcribe(args)


if __name__ == '__main__':
    unittest.main()
