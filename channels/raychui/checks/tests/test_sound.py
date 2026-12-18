"""在工作盘现造 WAV 与 H.264 + AAC 文件；不依赖频道大文件库。"""
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from html.parser import HTMLParser
from pathlib import Path

import numpy as np

from checkkit.sound import silent_runs, tempo_allowed
from voice.kit.master import ffmpeg, master
from voice.kit.number_expander import expand, read_mapping, spoken_words
from voice.kit.pacing import assemble, tempo_for
from workroot import work_root

RATE = 24000


def tone(duration, db=-14):
    t = np.arange(round(duration * RATE)) / RATE
    return np.sin(2 * np.pi * 1000 * t) * 10 ** ((db + 3) / 20)


def wav(path, samples):
    with wave.open(str(path), 'wb') as f:
        f.setparams((1, 2, RATE, 0, 'NONE', ''))
        f.writeframes(np.round(samples * 32767).astype('<i2').tobytes())
    return path


class Players(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        if tag == 'audio':
            self.sources.append(dict(attrs)['src'])


class SoundTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=work_root(), prefix='sound-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.script = self.root / 'voiceover.txt'
        self.text = ' '.join(['word'] * 36)
        self.script.write_text(self.text)
        self.picks = self.root / 'picks.json'
        self.pick = dict(tempo=1, start=0, end=12, breaths=[dict(cut_sec=6)], raw_wpm=180, final_wpm=180)
        self.records = {'P01': self.pick}
        self.route = self.root / 'route.json'
        self.route.write_text(json.dumps(dict(audio=[dict(src='outro/outro.wav', at=12)])))
        sentences = []
        for a, b in [(0, 5.9), (6.1, 12), (12, 15)]:
            edges = np.linspace(a, b, 19)
            line = [dict(text='word', start=x, end=y) for x, y in zip(edges, edges[1:])]
            sentences.append(dict(lines=[line[:9], line[9:]]))
        (self.root / 'words.json').write_text(json.dumps(dict(sentences=sentences)))
        self.full = tone(15)
        self.gap = slice(round(5.96 * RATE), round(6.04 * RATE))
        self.full[self.gap] = 0
        self.audio = wav(self.root / 'final.wav', self.full)

    def movie(self):
        film = self.root / 'final.mp4'
        ffmpeg('-f', 'lavfi', '-i', 'color=size=64x64:rate=10:duration=15', '-i', self.audio,
               '-c:v', 'libx264', '-c:a', 'aac', '-b:a', '128k', film)
        return film

    def gate(self, *args, code=1, error=None):
        self.picks.write_text(json.dumps(self.records))
        proc = subprocess.run([sys.executable, '-B', '-m', 'checkkit', 'sound', '--narration', self.root, *args],
                              cwd=Path(__file__).resolve().parents[1], text=True, capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report['schema'], 'raychui.sound_gate.v1')
        if error:
            self.assertIn(error, [e['code'] for e in report['errors']])
        return report

    def test_expander(self):
        rules = self.root / '口播拼写映射表.md'
        rules.write_text('| 口播拼写 | 标准显示词 | 出现段号 |\n|---|---|---|\n| Open AI | OpenAI | P01 |\n')
        self.assertEqual(expand('OpenAI GPT-6.3 242.7% $100M', read_mapping(rules)),
                         'Open AI GPT six point three two hundred forty two point seven percent one hundred million dollars')
        self.assertEqual(expand('1998 2026 21st 2/3 1/2 3/4 2kg $0.40'),
                         'nineteen ninety eight twenty twenty six twenty first two thirds one half three quarters two kilograms forty cents')
        self.assertEqual(spoken_words(expand('242.7%')), 7)

    def test_digits_180_becomes_205_and_slow_170(self):
        self.script.write_text('78.5% 3% ' + 'word ' * 34)
        (self.root / 'synth-copy.txt').write_text('P01\t' + self.text)
        report = self.gate(error='S1_WPM_OUT_OF_RANGE')
        self.assertEqual(report['wpm'], 205)
        self.assertEqual(report['warnings'][0]['script_words'], 41)
        self.script.write_text('word ' * 34)
        self.assertEqual(self.gate(error='S1_WPM_OUT_OF_RANGE')['wpm'], 170)

    def test_wpm_segment_not_hidden_by_global(self):
        # 同样的 36 词，一段 25 词压到 5.9 秒，整片仍是 180。
        self.script.write_text('word ' * 25 + '\n\n' + 'word ' * 11)
        data = json.loads((self.root / 'words.json').read_text())
        for i, (start, end, n) in enumerate([(0, 5.9, 25), (6.1, 12, 11)]):
            edges = np.linspace(start, end, n+1)
            data['sentences'][i]['lines'] = [[dict(text='word', start=a, end=b) for a, b in zip(edges, edges[1:])]]
        self.pick['end'] = 6
        self.records['P02'] = dict(tempo=1., start=6.1, end=12)
        (self.root / 'words.json').write_text(json.dumps(data))
        report = self.gate(error='S1_WPM_OUT_OF_RANGE')
        self.assertEqual(report['wpm'], 180)
        self.assertEqual([e['segment'] for e in report['errors']], ['P01'])

    def test_single_cumulative_and_measured_tempo(self):
        for tempo in [1.08, .95, [1.02, 1.02]]:
            with self.subTest(tempo=tempo):
                self.pick['tempo'] = tempo
                self.gate(error='S2_ATEMPO_OUT_OF_RANGE')
        self.pick.update(tempo=1., take_dur=13.)
        self.gate(error='S2_ATEMPO_OUT_OF_RANGE')

    def test_boundary_inclusive_and_intermediate_tempo(self):
        self.assertTrue(tempo_allowed([.97, 1.03]))
        self.assertFalse(tempo_allowed([1.02, 1.02, .98]))
        self.assertEqual([tempo_for(wpm) for wpm in (175, 190)], [1., 1.])
        data = np.ones((11 * RATE, 2))
        data[10*RATE-24:10*RATE+24] = 0
        data[1:48] = 0
        data[100:200, 0] = 0
        self.assertEqual(list(silent_runs(data, RATE, True)), [(9.999, 10.001)])

    def test_raw_measurement_beats_self_report(self):
        wav(self.root / 'take.wav', tone(13))
        self.pick.update(take_file='take.wav', take_dur=12, tempo=1)
        report = self.gate(error='S2_ATEMPO_OUT_OF_RANGE')
        self.assertAlmostEqual(report['segments']['P01']['measured_tempo'], 13/12)

    def test_hidden_filters(self):
        (self.root / 'mix.py').write_text('x = "asetrate=25000"\ny = "rubberband=tempo=1"\nz = "atempo=1.08"')
        report = self.gate(error='S2_ATEMPO_OUT_OF_RANGE')
        self.assertEqual([e['line'] for e in report['errors'] if 'line' in e], [1, 2, 3])

    def test_pcm_and_aac_intra_sentence(self):
        self.full[2*RATE:round(2.2*RATE)] = 0
        wav(self.root / 'voice-master.wav', self.full[:12*RATE])
        wav(self.audio, self.full)
        report = self.gate('--film', self.movie(), error='S3_INTRA_SENTENCE_SILENCE')
        self.assertEqual({e['source'] for e in report['errors'] if e['code'].startswith('S3')}, {'voice-master.wav', 'final.mp4'})

    def test_valley_minus45_and_undeclared(self):
        self.full[self.gap] = 10 ** (-45/20)
        wav(self.audio, self.full)
        report = self.gate(error='S4_NOT_TRUE_VALLEY')
        self.assertIn('S4_SILENCEDETECT_MISMATCH', [e['code'] for e in report['errors']])
        self.pick['breaths'] = []
        self.full[2*RATE:round(2.04*RATE)] = .0002
        wav(self.audio, self.full)
        self.gate(error='S4_SILENCEDETECT_MISMATCH')

    def test_loudness_and_peak(self):
        self.full[12*RATE:] = tone(3, -15.2)
        wav(self.audio, self.full)
        report = self.gate(error='S5_LOUDNESS_OUT_OF_RANGE')
        self.assertIn('S5_OUTRO_DELTA_EXCEEDED', [e['code'] for e in report['errors']])
        self.assertAlmostEqual(report['delta_lu'], 1.2, delta=.11)
        self.full[12*RATE:] = tone(3)
        self.full[2*RATE] = 10 ** (-.8/20)
        wav(self.audio, self.full)
        self.gate(error='S5_TRUE_PEAK_EXCEEDED')

    def test_positive_page_clips_and_sha_windows(self):
        wav(self.root / 'voice-master.wav', self.full[:12*RATE])
        wav(self.root / 'take.wav', tone(12.12))
        self.pick.update(tempo=1.01, take_file='take.wav', take_dur=12.12)
        page = self.root / 'compare.html'
        film = self.movie()
        result = self.gate('--film', film, '--page', page, '--report', self.root, '--ref-film', film, code=0)
        self.assertEqual(result['checks'], dict.fromkeys(['S1', 'S2', 'S3', 'S4', 'S5'], True))
        self.assertEqual(result, json.loads((self.root / 'sound.json').read_text()))
        players = Players()
        players.feed(page.read_text())
        self.assertEqual(len(players.sources), 15)  # 开头、数字、转场、变速、3 个抽窗，各带参照，另有原条
        self.assertIn('盲抽 3', page.read_text())
        for src in players.sources:
            self.assertTrue(src.startswith('clips/'))
            with wave.open(str(self.root / src)) as f:
                self.assertGreater(f.getnframes(), 0)

    def test_invalid_input(self):
        self.route.write_text('{"outro_start": 100}')
        self.assertIn('input_error', self.gate(code=2))

    def test_kit_picks_and_remux(self):
        raw = wav(self.root / 'P01-a.wav', tone(12))
        picks = assemble([self.text], [[raw]], self.root)
        self.assertEqual(picks['P01']['final_wpm'], 180)
        self.assertEqual(len(picks['P01']['take_sha256']), 64)
        with self.assertRaises(ValueError):
            tempo_for(205)
        movie = self.movie()
        final = self.root / 'remux.mp4'
        levels = master(self.root / 'full.wav', wav(self.root / 'outro.wav', tone(3, -21)), final, video=movie)
        for name in ['body', 'outro']:
            self.assertAlmostEqual(levels[name]['lufs'], -14, delta=.2)
            self.assertLessEqual(levels[name]['dbtp'], -1.2)
        video = lambda path: ffmpeg('-i', path, '-map', '0:v:0', '-c:v', 'copy', '-f', 'h264', '-').stdout
        self.assertEqual(video(movie), video(final))
