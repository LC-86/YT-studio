from contextlib import nullcontext
from datetime import timedelta

from . import candidates, gates, infra, outbox, publication, quality, rendering, review_bridge
from .store import (BLOCKED, CHANNEL, DEFAULTS, MIN_EPISODE, PROTECTED, SCHEDULE, TERMINAL,
                    Refused, blocked, check_slug, config, database,
                    episode, flush_files, tick_lock, timestamp, transaction, wip)

LEASE_SECONDS = 300
EXIT_CODES = {0: '成功或已关闭', 1: '运行错误', 2: '参数、输入或配置错误，不计返修轮次', 3: 'MySSD 未挂载',
              4: '锁冲突或禁止推进', 13: '返修或 G_TOKEN 网络不可达', 14: '质检停机或整片次数已满', 17: '授权失效，保留成片',
              18: '频道不匹配', 19: '受保护期'}


def describe():
    return dict(schema='flywheel.v1', timezone=SCHEDULE['timezone'], defaults=DEFAULTS, push_hhmm='09:00',
                states=['PRODUCTION', 'REWORK', 'READY_PRIVATE', 'PRIVATE', 'SCHEDULED', *BLOCKED, *TERMINAL],
                candidates=['PENDING', 'VETOED', 'QUEUED', 'PICKED'], protected=PROTECTED, min_episode=MIN_EPISODE,
                channel_id=CHANNEL.data['youtube']['channel_id'], max_long_per_day=SCHEDULE['max_long_per_day'],
                gates=quality.ALL, automatic=quality.AUTOMATIC, exit_codes=EXIT_CODES, max_reworks=2, max_renders=1, lease_seconds=LEASE_SECONDS,
                infra=dict(mac_health=infra.MAC_FIELDS, windows_parity=infra.WIN_FIELDS,
                           machine_name=infra.MACHINE, font_hashes=infra.FONTS, min_ssim=infra.MIN_SSIM), covers=quality.COVERS,
                L3='publish 只私密上传并回读，停在 PRIVATE；批准可带精确授权时间，须单独执行 schedule',
                L4=f"仅开期及当前配置均为 L4 才自动排下个空闲北京 {SCHEDULE['publish_hhmm']}；退回 L3 立即禁止自动排期",
                workflow={'tick': '只推进本地确定动作；截止同刻否决优先；停机占用 WIP；默认不外发',
                          'next': 'actions[].kind: deterministic 由流程卡调用，needs_agent 按 gate 派工；rework 且 can_rerender 时可重渲，recheck 按 video_sha256 复检；blocked 不可自动推进',
                          'fence': '跨机均向 Mac 单库领租，定时/渲染前复核 epoch、stop_state、lease；旧 epoch 禁止提交',
                          'audio-precheck': 'audio-precheck --slug <slug> 或 --data <dir>：只读模拟混音；超线退出 2，看 metrics、violations、offenders',
                          'render': 'render <slug> --job-id <id> --host auto：混音等预检通过后自动领租、续租和归还；默认两张整片票，换机不另占号；--dry-run 只试渲第 0 帧，不领租、不占号；render-quota grant 每期最多追加三次',
                          'handoff': '按 source_key 读取 --handoff 或 inbox/<day>/cards.json，缺内容只生成 flywheel.pick.v1 待补全',
                          'gate': 'record 传本次输入 SHA-256 和落盘报告；run 退出 2 E_GATE_INPUT_INVALID 看 gate、missing_inputs、detail、hint，不计返修轮次；质量判退 13 按 rework_order.json 返修，第三次 14 仅 Leo 可 resume',
                          'G_SOUND_MASTER': '优先 film 或配音目录 final.wav、final.mp4；否则按 route.json 片尾起点用 ffmpeg 自动拼装正文和片尾母带为临时 final.wav，跑 S1–S5 后删除，assembled_final_wav=true；缺输入退出 2',
                          'publish': 'publish <slug> --confirm <seal_sha> [--reconcile-existing] [--dry-run]：L3 仅私享，L4 可继续自动排期；--reconcile-existing 只回读已有视频并补记 PRIVATE，任何级别均不上传、不排期',
                          'review': 'PRIVATE 后 packet 只读生成简报，posted 记录投递，approve / reject 核对 seal、video-id、Leo 和事项号；show 只读历史',
                          'schedule': 'schedule <slug> 沿用事项授权时间；另行授权用 --at <ISO+08:00> --confirmed-by Leo --item <N>，至少提前 45 分钟；仅 L4 可改用 --auto-slot',
                          'published': 'published <slug> 核对本频道视频确已公开，再从 SCHEDULED 记为 PUBLISHED',
                          'publication_dry_run': 'publish / schedule --dry-run：只做本地校验，列出 planned_actions，不联网、不落库、不占档',
                          'notification': 'event_id 去重；默认 PENDING，真实投递须显式注入已授权 sender'})


def lease(db, args, health, now, *, rerender=False):
    ep = episode(db, args.slug)
    row = db.execute('SELECT * FROM render_lease').fetchone()
    owner = (args.slug, args.host, args.job_id)
    if not args.job_id.strip():
        raise ValueError('空任务 ID')
    if args.op == 'release':
        if not row or (row['slug'], row['host'], row['job_id']) != owner:
            raise Refused(4, '非租约所有者')
        db.execute('DELETE FROM render_lease')
        return dict(released=True)
    if blocked(ep) or ep['phase'] not in ('PRODUCTION', 'REWORK'):
        raise Refused(4, '期已阻断或已封片')
    at = now.isoformat()
    expires = (now + timedelta(seconds=LEASE_SECONDS)).isoformat()
    if args.op == 'acquire':
        if (ep['phase'] == 'REWORK' and quality.next_gate(db, args.slug) != 'full_render'
                and not (rerender and quality.render_gate(db, ep) in quality.FILM_DEPENDENT_REWORK_GATES)):
            raise Refused(4, '须先处理返修')
        if row and timestamp(row['lease_expires_at_bj']) > now:
            raise Refused(4, '已有整片租约')
        if args.host == 'windows' and not health['windows_allowed']:
            raise Refused(4, '回退 Mac：' + health['reason'])
        db.execute('INSERT OR REPLACE INTO render_lease VALUES(1,?,?,?,?,?,?,?)',
                   (*owner, ep['epoch'], at, at, expires))
    elif not db.execute('''UPDATE render_lease SET heartbeat_at_bj=?,lease_expires_at_bj=?
                           WHERE slug=? AND host=? AND job_id=? AND epoch=? AND lease_expires_at_bj>?
                           AND heartbeat_at_bj<=?''', (at, expires, *owner, ep['epoch'], at, at)).rowcount:
        raise Refused(4, '心跳不匹配或租约已过期')
    return dict(db.execute('SELECT * FROM render_lease').fetchone())


def blockers(active):
    return [dict(slug=ep['slug'], state=state, epoch=ep['epoch']) for ep in active
            for state in BLOCKED if state in (ep['phase'], ep['stop_state'])]


def status(db, slug, health, disabled):
    selected = [episode(db, slug)] if slug else [dict(r) for r in db.execute('SELECT * FROM episodes ORDER BY episode_num')]
    active = wip(db)
    row = db.execute('SELECT * FROM render_lease').fetchone()
    def rows(query):
        return [dict(r) for r in db.execute(query) if not slug or r['slug'] == slug]
    return dict(config=config(db), disabled=disabled, episodes=selected, wip=[ep['slug'] for ep in active],
                blocked=blockers(active), render_lease=dict(row) if row else None, infra=health,
                halts=rows('SELECT * FROM halts'), gates=rows('SELECT * FROM gate_runs WHERE valid=1'),
                outbox=rows('SELECT event_id,status,attempts,message_id FROM outbox') if not slug else None,
                candidates=[dict(r) for r in db.execute('''SELECT day_bj,card_id,source_key,title,status,veto_reason,
                       pushed_at_bj,deadline_bj,handoff_path,episode_slug FROM candidates ORDER BY rowid''')
                            if not slug or r['episode_slug'] == slug])


def actions(db, now, health, disabled):
    active = wip(db)
    result = dict(disabled=disabled, infra=health, blocked=blockers(active), actions=[])
    if disabled or health['paused']:
        return result
    if all(ep['phase'] == 'SCHEDULED' and not blocked(ep) for ep in active):
        card = candidates.due(db, now)
        if card:
            result['actions'].append(dict(kind='deterministic', action='tick', source_key=card['source_key']))
    for ep in active:
        if blocked(ep):
            continue
        slug = ep['slug']
        if ep['phase'] in ('PRODUCTION', 'REWORK'):
            gate = quality.next_gate(db, slug)
            plan = dict(kind='needs_agent', action='rework' if ep['phase'] == 'REWORK' else 'produce', gate=gate)
            if ep['phase'] == 'REWORK' and gate in quality.FILM_DEPENDENT_REWORK_GATES:
                plan['can_rerender'] = quality.render_gate(db, ep) == gate
                sha = quality.recheck_sha(db, quality.active_gate(db, slug))
                if sha:
                    plan.update(action='recheck', video_sha256=sha)
            if gate == 'brief' and ep['phase'] != 'REWORK':
                card = db.execute('''SELECT handoff_path,json_extract(source_json,'$.schema') AS schema
                                     FROM candidates WHERE episode_slug=?''', (slug,)).fetchone()
                if card:
                    plan.update(handoff_path=card['handoff_path'])
                    if card['schema'] == 'radar.handoff.v1':
                        plan.update(kind='deterministic', action='studio_b_init')
                    else:
                        plan.update(action='complete_handoff')
            if gate == 'full_render' and ep['phase'] != 'REWORK':
                row = db.execute('SELECT * FROM render_lease').fetchone()
                if row and timestamp(row['lease_expires_at_bj']) > now:
                    plan.update(kind='deterministic', action='wait_render_lease', job_id=row['job_id'])
                else:
                    plan.update(kind='deterministic', action='render', host='auto', preferred_host=health['render_host'])
            if gate in quality.AUTOMATIC and ep['phase'] != 'REWORK':
                plan.update(kind='deterministic', action='run_gate')
            if gate == 'covers':
                plan.update(covers=quality.COVERS)
        else:
            plan = dict(kind='deterministic', **quality.publish_plan(db, ep, now))
            if plan['action'] in ('rework_after_review', 'post_review_packet', 'wait_leo_review', 'wait_leo_schedule'):
                plan.update(kind='needs_agent')
        result['actions'].append(dict(plan, slug=slug, epoch=ep['epoch'], rev=ep['rev']))
    return result


def tick(db, root, now, health, disabled, dry):
    active = wip(db)
    result = dict(disabled=disabled, dry_run=dry, blocked=blockers(active), infra=health, opened=None)
    if disabled:
        return result
    if dry:
        result.update(actions(db, now, health, disabled))
        return result
    if health['paused']:
        if not db.execute("SELECT 1 FROM config WHERE key='mac_alert'").fetchone():
            outbox.enqueue(db, 'mac-health:' + now.isoformat(), 'Mac 基建异常', health['reason'], now)
            db.execute("INSERT INTO config VALUES('mac_alert','paused')")
    else:
        db.execute("DELETE FROM config WHERE key='mac_alert'")
        result['opened'] = candidates.open_due(db, root, now)
    result['expired_leases'] = db.execute('DELETE FROM render_lease WHERE lease_expires_at_bj<=?', (now.isoformat(),)).rowcount
    return result


def dispatch(db, root, args, now, health, disabled):
    cmd = args.command
    if cmd == 'status':
        return status(db, args.slug, health, disabled)
    if cmd == 'next':
        return actions(db, now, health, disabled)
    if cmd == 'tick':
        return tick(db, root, now, health, disabled, args.dry_run)
    if cmd == 'stats':
        return quality.promotion(db, now)
    if (disabled or health['paused']) and (cmd in ('pick', 'gate', 'resume') or (cmd == 'lease' and args.op == 'acquire')):
        raise Refused(4, 'DISABLED' if disabled else health['reason'])
    if cmd == 'candidate':
        return candidates.add(db, root, args)
    if cmd == 'veto':
        return candidates.veto(db, args, now)
    if cmd == 'pick':
        return candidates.pick(db, root, args, now)
    if cmd == 'gate':
        return quality.record(db, args, now)
    if cmd == 'cover':
        return review_bridge.cover(db, args, now)
    if cmd == 'resume':
        return quality.resume(db, args, now)
    if cmd == 'lease':
        return lease(db, args, health, now)
    if cmd == 'kill':
        return quality.kill(db, args, now)
    if cmd == 'correction':
        if not args.text.strip():
            raise ValueError('纠偏不能为空')
        db.execute('INSERT INTO corrections(text,by_user,created_at_bj) VALUES(?,?,?)',
                   (args.text, args.by, now.isoformat()))
        return dict(created_at_bj=now.isoformat())
    if cmd == 'level':
        db.execute("UPDATE config SET value=? WHERE key='level'", (args.level,))
        return config(db)
    raise ValueError('未知操作')


def execute(root, args, now, *, sender=None, kill_hook=None):
    cmd = args.command
    if cmd == 'calibration' or (cmd == 'review' and args.op == 'register'):
        raise ValueError('已弃用，改用 review packet / approve / reject / show；旧登记和意见仅供回看')
    if cmd == 'describe':
        return 0, describe()
    if cmd == 'infra-check':
        return 0, infra.inspect(root, now)
    if cmd == 'channel-config':
        if not CHANNEL.source or args.sha != CHANNEL.sha256 or args.item < 1 or args.now:
            raise ValueError('须显式加载配置、核对文件 SHA-256 和正整数事项号；审计时间不允许覆盖')
        with database(root, acceptance=args, now=now) as db:
            return 0, dict(db.execute('SELECT * FROM channel_config_acceptances WHERE id=last_insert_rowid()').fetchone())
    if cmd in ('render', 'render-quota') and CHANNEL.protects(args.slug):
        raise Refused(19 if cmd == 'render-quota' else 4, 'E_PROTECTED_EPISODE')
    if getattr(args, 'slug', None):
        check_slug(args.slug)
    switch = root / 'DISABLED'
    dry = cmd in ('tick', 'render', 'publish', 'schedule', 'published') and args.dry_run
    reading_review = cmd == 'review' and args.op in ('packet', 'show')
    lock = tick_lock(root) if cmd in ('on', 'off', 'tick') and not dry else nullcontext()
    with lock:
        # 外置配置首次 status 也要建基线；预演保持绝对只读。
        if CHANNEL.source and cmd in ('on', 'off'):
            with database(root):
                pass
        if cmd in ('on', 'off'):
            if cmd == 'off':
                switch.touch()
            else:
                switch.unlink(missing_ok=True)
            return 0, dict(disabled=switch.exists())
        disabled = switch.exists()
        readonly = cmd in ('status', 'stats', 'next') or dry or reading_review or (cmd == 'tick' and disabled)
        reconcile = cmd == 'publish' and args.reconcile_existing
        db_path = root / 'db.sqlite'
        readonly_copy = readonly and db_path.exists() and not db_path.stat().st_mode & 0o222
        initialize = CHANNEL.source and not dry and not readonly_copy and cmd in ('status', 'stats', 'next')
        with database(root, readonly=(readonly and not initialize) or reconcile,
                      snapshot=reading_review or readonly_copy or (dry and (reconcile or cmd == 'published'))) as db:
            if reading_review:
                with transaction(db, readonly=True):
                    if args.op == 'show':
                        return 0, review_bridge.show(db, args.slug)
                    return 0, review_bridge.packet(db, episode(db, args.slug), args.proposed_publish_at)
            health = infra.inspect(root, now)
            if cmd in ('gate', 'publish', 'schedule', 'published', 'review', 'render') and (disabled or health['paused']):
                raise Refused(4, 'DISABLED' if disabled else health['reason'])
            # 不在 SQLite 写事务中等待质检和 YouTube；叫停须能先落锁。
            if cmd == 'gate' and args.op == 'run':
                result = gates.run(db, root, args, now)
                flush_files(db, root)
                return result
            if cmd == 'render-quota':
                if disabled:
                    raise Refused(4, 'DISABLED')
                episode(db, args.slug)
                return 0, rendering.grant(root, args)
            if cmd == 'render':
                return rendering.render(db, root, args, now, lease)
            if cmd in ('publish', 'schedule'):
                return 0, publication.run(db, root, args, now)
            if cmd == 'published':
                return 0, publication.published(db, root, args, now)
            if cmd == 'review':
                with publication.writer(root):
                    return 0, review_bridge.decide(db, root, args, now)
            with transaction(db, readonly=readonly):
                result = dispatch(db, root, args, now, health, disabled)
            if not readonly:
                if cmd in ('tick', 'pick', 'gate', 'resume'):
                    flush_files(db, root)
                if cmd == 'tick':
                    result['outbox'] = outbox.deliver(db, now, sender)
                if cmd in ('cover', 'tick'):
                    review_bridge.export(db, root)
                if cmd == 'kill':
                    if kill_hook is None:
                        return publication.stop(db, root, args, now)
                    result['online_confirmed'] = kill_hook(result) is True
            return result if cmd == 'gate' else (0, result)
