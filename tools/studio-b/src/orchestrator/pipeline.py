"""File boundary for creative agents: never execute commands from a brief or manifest."""
from datetime import datetime
import hashlib
import json
from src.evidence.common import bj_time
from pathlib import Path
import subprocess

from src import clipping, evidence, factcheck
from src.quality import motion_gate, prechecks
from .gates import TREES, register
from .queue_adapter import Queue
from .state import Stop, guard, load, save


def checked(report):
    if report['exit_code']:
        raise Stop(report['exit_code'], json.dumps(report, ensure_ascii=False))
    return report


def load_verified_critic(run, slug, revision, script, *, db=None, read_only=False):
    try:
        if type(revision) is not int or revision < 1:
            raise ValueError('无效审稿版本')
        folder = run / f'v{revision}'
        receipt = folder / 'critic_report.json'
        bridge = folder / 'critic.json'
        source = folder / 'critic_dispatch.json'
        if any(p.is_symlink() for p in (run, folder, receipt, bridge, source)):
            raise ValueError('回执不可为符号链接')
        meta = load(source)
        if not isinstance(meta, dict) or (db is not None and meta != db.critic_dispatch(slug, revision)):
            raise ValueError('派发记录缺失或与数据库不一致')
        report = load(receipt)
        fields = ('writer_model', 'writer_session', 'critic_model', 'critic_session', 'critic_task_id', 'written_at')
        if not all(isinstance(meta[k], str) and meta[k].strip() for k in fields):
            raise ValueError('任务信息缺失')
        digest = hashlib.sha256(script.encode('utf8')).hexdigest()
        ok, reason = factcheck.validate_critic_report(
            report, slug=slug, revision=revision, script_sha256=digest,
            critic_model=meta['critic_model'], critic_session=meta['critic_session'],
            critic_task_id=meta['critic_task_id'],
            allowed_verdicts=('pass',) if read_only else ('pass', 'rewrite'))
        if not ok:
            raise Stop(11, f'无效独立审稿回执：{reason}')
        if (not bj_time(meta['written_at']) or meta['writer_session'].strip() == meta['critic_session'].strip()
                or factcheck.family(meta['writer_model']) == factcheck.family(meta['critic_model'])
                or type(meta['revision']) is not int or meta['revision'] != revision
                or meta['episode_slug'] != slug or meta['script_sha256'] != digest
                or datetime.fromisoformat(report['checked_at']) < datetime.fromisoformat(meta['written_at'])):
            raise ValueError('回执与稿件、版本或任务不符')
        verified = {k: meta[k] for k in fields}
        verified.update(episode_slug=slug, revision=revision, script_sha256=digest,
                        critic_dispatch_path=str(source), critic_receipt_path=str(receipt), verdict=report['verdict'])
        if any(k in obj and obj[k] != value for obj in (meta, report) for k, value in verified.items()):
            raise ValueError('审稿元数据冲突')
        if read_only or bridge.exists():
            existing = load(bridge)
            if existing != verified or type(existing['revision']) is not int:
                raise ValueError('已存审稿记录不匹配')
        else:
            save(bridge, verified)
        return verified
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        raise Stop(11, f'无效独立审稿回执：{exc}') from exc


def input_hashes(run, script_bytes):
    return dict(script_sha256=hashlib.sha256(script_bytes).hexdigest(),
                audio_sha256=hashlib.sha256((run / 'voiceover.wav').read_bytes()).hexdigest(),
                captions_sha256=hashlib.sha256((run / 'captions.json').read_bytes()).hexdigest())


def verified_script(run, folder, ep):
    try:
        record = load(folder / 'prechecks.json')
        raw = (run / 'voiceover.txt').read_bytes()
        hashes = input_hashes(run, raw)
        if (isinstance(record, dict) and record.get('schema') == 'studio_b.prechecks.v1'
                and record.get('episode_slug') == ep['episode_slug'] and record.get('passed') is True
                and type(record.get('revision')) is int and record['revision'] == ep['revision']
                and all(record.get(k) == v for k, v in hashes.items())):
            return raw.decode('utf8')
    except (OSError, ValueError):
        pass
    raise Stop(13, '稿件/配音/字幕自当前版前检后已变更，须重跑五项前检')


class Pipeline:
    def __init__(self, db):
        self.db = db
        self.queue = Queue(db.root)

    def __call__(self, ep):
        guard(self.db.root)
        slug, stage = ep['episode_slug'], ep['stage']
        run = self.db.root / 'runs' / slug
        brief = json.loads(ep['brief'])
        folder = run / f"v{ep['revision']}"
        folder.mkdir(exist_ok=True)
        tree = TREES / slug
        data = tree / 'channels/raychui/episodes' / slug / 'data'
        if stage == 'evidence':
            packet = run / 'x_packet.json'
            payload = load(packet) if packet.exists() else None
            if packet.exists() and (not isinstance(payload, dict) or not payload):
                raise ValueError('E_X_MISSING_RESERVATION')
            budget = evidence.Budget(self.db.root / 'x-budget.sqlite', root=self.db.root)
            try:
                ledger = evidence.collect(brief, run, budget=budget, root=self.db.root, x_packet=payload)
            except evidence.BudgetExhausted as exc:
                raise Stop(16, 'E_X_BUDGET_EXCEEDED') from exc
            if ledger['status'] != 'ready':
                raise Stop(10, '独立来源不足，换题')
            return dict(path=str(run / 'evidence.json'))
        if stage == 'script_voice':
            raw = (run / 'voiceover.txt').read_bytes()
            if ep.get('rejected_script_sha256') == hashlib.sha256(raw).hexdigest():
                raise Stop(11, '审稿退回后尚未提交新改稿，请先修改 voiceover.txt 再恢复')
            script = raw.decode('utf8')
            hashes = input_hashes(run, raw)
            audio = run / 'voiceover.wav'  # 未加读图停顿的配音母带
            captions = load(run / 'captions.json')
            checks = [prechecks.check_script_length(script, brief['category']),
                      prechecks.check_audio_length(audio), prechecks.check_glyphs(captions),
                      prechecks.check_spelling({'script': script}, captions),
                      prechecks.check_silence(slug, audio, data, work_root=self.db.root / 'checks-work',
                                              revision=ep['revision'])]
            guard(self.db.root)
            for report in checks:
                checked(report)
            if hashes != input_hashes(run, (run / 'voiceover.txt').read_bytes()):
                raise Stop(13, '前检期间输入已变更，须重跑五项前检')
            record = dict(schema='studio_b.prechecks.v1', episode_slug=slug, revision=ep['revision'],
                          passed=True, checks=checks, **hashes)
            path = save(folder / 'prechecks.json', record)
            save(run / 'prechecks.json', record)
            return dict(path=path, audio=str(audio), script=str(run / 'voiceover.txt'))
        if tree.is_symlink() or not (tree / '.git').is_file() or not data.resolve().is_relative_to(tree):
            raise ValueError(f'需要独立期工作区：{tree}')
        if stage == 'clipping_storyboard':
            board = load(folder / 'storyboard.json')
            device = board['visual_device']
            checked(motion_gate.check_storyboard(board['beats'], board['duration_sec'], device, self.db.previous(slug)))
            manifest_path = folder / slug / 'clip_manifest.json'
            approvals = self.db.privacy_approvals(slug, ep['revision'])
            try:
                if not manifest_path.exists():
                    guard(self.db.root)
                    clipping.generate(manifest_path.parent, load(folder / 'clips.json'), root=self.db.root,
                                      strict_privacy=True, approvals=approvals, revision=ep['revision'])
                guard(self.db.root)
                manifest = load(manifest_path)
                clipping.validate_manifest_privacy(manifest, approvals=approvals, revision=ep['revision'])
            except clipping.ClipError as exc:
                raise Stop(12, str(exc)) from exc
            guard(self.db.root)
            script = verified_script(run, folder, ep)
            critic = load_verified_critic(run, slug, ep['revision'], script, db=self.db)
            if critic['verdict'] == 'rewrite':
                guard(self.db.root)
                try:
                    self.db.advance(ep, dict(critic_verdict='rewrite', critic_task_id=critic['critic_task_id'],
                                             receipt=critic['critic_receipt_path']), back='script_voice',
                                    rejected_script_sha256=critic['script_sha256'])
                except ValueError as exc:
                    raise Stop(11, '审稿判退已处理或阶段已变更') from exc
                raise Stop(11, '审稿判退 rewrite，已原子升版并退回 script_voice 待改稿重审')
            report = factcheck.check(script, load(run / 'evidence.json'), load(run / 'claim_map.json'),
                                     manifest, critic, root=self.db.root, privacy_approvals=approvals,
                                     require_dispatch_db=True)
            guard(self.db.root)
            save(folder / 'factcheck_report.json', report)
            checked(report)
            video = folder / 'sample.mp4'
            seconds = board.get('sample_seconds', 30)
            if not 30 <= seconds <= 45:
                raise ValueError('小样须 30–45 秒')
            if not video.exists():
                verified_script(run, folder, ep)
                self.queue.render(self.db, slug, data, video, seconds)
            receipt = self.review(slug, folder, tree, data, video, 'sample')
            return dict(registration=receipt, visual_device=device, manifest=str(manifest_path))
        if stage == 'full_render':
            rows = self.db.attempts(slug)
            if rows:
                latest = rows[-1]
                status = self.queue.sync(self.db, slug, latest)
                if status == 'completed' and Path(latest['output']).is_relative_to(folder) and Path(latest['output']).is_file():
                    return dict(video=latest['output'])
                if status == 'running':
                    ticket = self.db.attempts(slug)[-1]['queue_ticket_id']
                    self.queue.yield_to_owner(ticket, self.queue.poll_status())
                    raise Stop(1, '已有在途整片，等待队列对账')
            try:
                script = verified_script(run, folder, ep)
                load_verified_critic(run, slug, ep['revision'], script, db=self.db, read_only=True)
            except (Stop, OSError, ValueError) as exc:
                self.db.advance(ep, {'reason': 'full_render_input_changed'}, back='script_voice')
                raise Stop(13, '小样过审后稿件/配音/字幕或审稿记录校验失败，已阻止整片占号并退回新版 script_voice 重检') from exc
            video = folder / f'attempt-{len(rows)+1}' / 'final.mp4'
            self.queue.render(self.db, slug, data, video)
            return dict(video=str(video))
        if stage != 'final_review':
            raise ValueError(stage)
        latest = self.db.attempts(slug)[-1]
        video = Path(latest['output'])
        try:
            return dict(registration=self.review(slug, folder, tree, data, video, 'full'))
        except Stop as exc:
            if exc.code != 13:
                raise
            guard(self.db.root)
            for role in ('primary', 'secondary', 'score'):
                report = folder / f'full-{role}.json'
                if report.exists():
                    report.rename(video.parent / report.name)
            self.db.reconcile(slug, latest['attempt'], latest['queue_ticket_id'], 'failed', 'final_review_rejected')
            self.db.advance(ep, dict(reason='final_review_rejected', attempt=latest['attempt'], detail=str(exc)),
                            back='full_render')
            raise

    def review(self, slug, folder, tree, data, video, kind):
        duration = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                                  '-of', 'csv=p=0', str(video)]))
        lo, hi = (30, 45) if kind == 'sample' else (540, 900)
        if not lo <= duration <= hi:
            raise Stop(13, '实测片长不合格')
        logs = [load(folder / f'{kind}-{role}.json') for role in ('primary', 'secondary')]
        for role, log in zip(('primary', 'secondary'), logs):
            media = log.get('media_meta') if isinstance(log, dict) else None
            if (not isinstance(media, dict) or log.get('reviewer_role') != role
                    or log.get('episode_slug') != slug or log.get('stage') != kind or log.get('verdict') != 'pass'
                    or type(media.get('duration_sec')) not in (int, float) or not media['duration_sec'] > 0
                    or not isinstance(media.get('source_path'), str)
                    or Path(media['source_path']).resolve() != video.resolve()):
                raise Stop(13, '审片报告与本版本不符或未通过')
        config = load(folder / 'storyboard.json')
        actual_size = video.stat().st_size
        report = motion_gate.score_reviews(*logs, config['production_models'], duration_sec=duration,
                                           size_bytes=actual_size)
        guard(self.db.root)
        save(folder / f'{kind}-score.json', report)
        checked(report)
        files = load(folder / ('keyframes.json' if kind == 'sample' else 'packages.json'))
        guard(self.db.root)
        return register(folder, tree, data, config['ticket'], video, kind, dict(score=report, logs=logs), files)
