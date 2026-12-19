"""No sender is enabled in the CLI. An authorized coordinator may inject one."""
import json
import subprocess

from .store import CHANNEL, transaction

TARGET = CHANNEL.data['ops']['notify_target']


def enqueue(db, event_id, subject, body, now):
    db.execute('''INSERT INTO outbox(event_id,target,subject,body,created_at_bj) VALUES(?,?,?,?,?)
                  ON CONFLICT(event_id) DO NOTHING''', (event_id, TARGET, subject, body, now.isoformat()))


def orca_sender(event):
    result = subprocess.run(['orca', 'orchestration', 'send', '--to', 'bot:' + event['target'],
                             '--type', 'handoff', '--subject', event['subject'], '--body-file', '-', '--json'],
                            input=event['body'], text=True, capture_output=True, check=True, timeout=30)
    receipt = json.loads(result.stdout)
    record = receipt.get('result', receipt)
    return record.get('messageId') or record.get('message_id') or record.get('id')


def deliver(db, now, sender):
    """Claim before I/O. An ambiguous receipt needs reconciliation, not a blind resend."""
    events = db.execute("SELECT * FROM outbox WHERE status='PENDING' ORDER BY rowid").fetchall()
    sent = []
    if sender is not None:
        for event in events:
            key = event['event_id']
            with transaction(db):
                if not db.execute("""UPDATE outbox SET status='SENDING', attempts=attempts+1
                                     WHERE event_id=? AND status='PENDING'""", (key,)).rowcount:
                    continue
            try:
                message_id = sender(dict(event))
            except (OSError, ValueError, subprocess.SubprocessError):
                message_id = None
            with transaction(db):
                if message_id:
                    db.execute("UPDATE outbox SET status='SENT',message_id=?,sent_at_bj=? WHERE event_id=?",
                               (message_id, now.isoformat(), key))
                    sent.append(key)
                else:
                    db.execute("UPDATE outbox SET status='UNCERTAIN' WHERE event_id=?", (key,))
    pending = [dict(r) for r in db.execute("SELECT event_id,status FROM outbox WHERE status!='SENT'")]
    return dict(mock=sender is None, sent=sent, unsent=pending)
