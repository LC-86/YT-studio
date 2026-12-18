"""The control plane is always authenticated SSH. No shell interpolation of paths from jobs."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

HOST = '3K-20261218RQCL'
ROOT = r'E:\Runtime\raychui-render'
SSH = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', 'windows-render']


def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def inputs(package):
    manifest = package / 'manifest.sha256'
    files = {'manifest.sha256': digest(manifest)}
    for line in manifest.read_text().splitlines():
        sha, name = line.split('  ', 1)
        if not re.fullmatch(r'[a-f0-9]{64}', sha) or '..' in Path(name).parts or re.search(r'[:\\]|^/', name):
            raise ValueError('非法任务清单')
        files[name] = sha
    return files


def publish(part, dest, sha):
    if digest(part) != sha:
        raise ValueError(f'{dest.name} sha256 不符')
    part.replace(dest)


class MockTransport:
    """本地双目录；完整跑同一个 Node agent，不伪造视频或完成记录。"""
    def __init__(self, root):
        self.root = Path(root)

    def probe(self, parity):
        return {'machine_name': HOST, 'node': 24, 'browser': True, 'writable': True,
                'free_bytes': 100 << 30, 'clock_ms': time.time() * 1000}

    def bind(self, job_id):
        self.dir = self.root / job_id
        self.dir.mkdir(parents=True, exist_ok=True)

    def push(self, package):
        sent = []
        for name, sha in inputs(package).items():
            out = self.dir / name
            if out.exists() and digest(out) == sha:
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            part = out.with_name(out.name + '.part')
            shutil.copyfile(package / name, part)
            publish(part, out, sha)
            sent.append(name)
        return sent

    def control(self, name, value):
        part = self.dir / f'{name}.{secrets.token_hex(5)}.part'
        part.write_text(json.dumps(value))
        part.replace(self.dir / name)

    def status(self):
        f = self.dir / 'status.json'
        return json.loads(f.read_text()) if f.exists() else {}

    def start(self, token, log, stage):
        return subprocess.Popen(['node', self.dir / 'remote-agent.ts', self.dir, token], cwd=self.dir,
                                stdout=log, stderr=log, env={**os.environ, 'NODE_PATH': str(stage / 'node_modules')})

    def pull(self, package, name, sha=None):
        part = package / (name + '.part')
        src = self.dir / name
        shutil.copyfile(src, part)
        publish(part, package / name, sha or digest(src))


COMMON = r"""
const fs = require('fs'), path = require('path'), cp = require('child_process');
const root = 'E:\\Runtime\\raychui-render';
const sha = file => require('crypto').createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const print = x => console.log(JSON.stringify(x));
const read = file => JSON.parse(fs.readFileSync(file, 'utf8'));
// Windows OpenSSH does not reliably close stdin on EOF. Read exactly the advertised bytes.
function input(size) {
  const buf = Buffer.alloc(size);
  for(let off=0; off<size;) {
    const n = fs.readSync(0, buf, off, Math.min(size-off, 65536), null);
    if(!n) throw Error('SSH short read');
    off += n;
  }
  return buf;
}
"""
UNPACK = r"""
const scratch = fs.mkdtempSync('push-');
try {
  cp.execFileSync('tar.exe', ['-xf', path.resolve(archive), '-C', scratch]);
  const files = read(path.join(scratch, 'chunk.json'));
  for (const [name, hash] of Object.entries(files)) {
    const src = path.join(scratch, name + '.part');
    if (sha(src) !== hash) throw Error('sha256 mismatch: ' + name);
    fs.mkdirSync(path.dirname(name), {recursive:true});
    fs.renameSync(src, name);
  }
} finally {
  fs.rmSync(scratch, {recursive:true, force:true});
  fs.rmSync(archive, {force:true});
}
"""


class OpenSSHTransport:
    def __init__(self):
        self.job_id = None

    def bind(self, job_id):
        if not re.fullmatch('[a-z0-9_-]{1,80}', job_id):
            raise ValueError('非法 job_id')
        self.job_id = job_id

    def command(self, script):
        setup = ''
        if self.job_id:
            setup = f"""
const dir = path.join(root, 'jobs', '{self.job_id}');
fs.mkdirSync(dir, {{recursive:true}});
if (fs.realpathSync.native(dir).toLowerCase() !== dir.toLowerCase()) throw Error('unsafe job path');
process.chdir(dir);
"""
        code = base64.b64encode((COMMON + setup + script).encode()).decode()
        return [*SSH, f'''node -e "eval(Buffer.from('{code}','base64').toString())"''']

    def execute(self, script, *, data=None, timeout=9, stdin=None, stdout=subprocess.PIPE):
        size = os.fstat(stdin.fileno()).st_size if stdin else len(data or b'')
        script = f'const payload = () => input({size});\n' + script
        proc = subprocess.run(self.command(script), input=data, timeout=timeout, stdin=stdin,
                              stdout=stdout, stderr=subprocess.PIPE)
        if proc.returncode:
            raise OSError(proc.stderr.decode(errors='replace').strip()[-1600:] or f'ssh exit {proc.returncode}')
        return proc.stdout

    def probe(self, parity):
        return json.loads(self.execute(r"""
const browser = JSON.parse(payload());
const {bavail, bsize} = fs.statfsSync(root);
fs.accessSync(root, fs.constants.W_OK);
const machine_name = require('os').hostname();
const agent = require('module').createRequire(path.join(root, 'agent', 'index.js'));
print({machine_name, node: +process.versions.node.split('.')[0], writable: true, free_bytes: bavail*bsize,
  browser: fs.statSync(browser).isFile() && process.env.REMOTION_BROWSER_EXECUTABLE === browser,
  remotion: agent('remotion/version').VERSION, renderer: !!agent.resolve('@remotion/renderer'), clock_ms: Date.now()});
""", data=json.dumps(parity['browser_executable']).encode()))

    def push(self, package):
        files = inputs(package)
        missing = json.loads(self.execute("""
const files = JSON.parse(payload());
print(Object.keys(files).filter(name => !fs.existsSync(name) || sha(name) !== files[name]));
""", data=json.dumps(files).encode(), timeout=120))
        # Each archive only carries missing files. Atomic commit is per file, not per bundle.
        pending = list(missing)
        while pending:
            with tempfile.TemporaryDirectory(dir=package.parent) as tmp:
                archive = Path(tmp) / f'{self.job_id}-{secrets.token_hex(6)}.tar'
                chunk = {}
                with tarfile.open(archive, 'w:gz', compresslevel=3) as tar:
                    while pending and tar.offset < 4 << 20:
                        name = pending.pop()
                        chunk[name] = files[name]
                        tar.add(package / name, arcname=name + '.part', recursive=False)
                    index = Path(tmp) / 'chunk.json'
                    index.write_text(json.dumps(chunk))
                    tar.add(index, arcname=index.name)
                self.send_archive(archive)
        return missing

    def send_archive(self, archive):
        with archive.open('rb') as f:
            self.execute("""
const archive = 'chunk.tar.part';
fs.writeFileSync(archive, payload());
""" + UNPACK, stdin=f, timeout=300)

    def control(self, name, value):
        if name not in ('CANCEL', 'READY'):
            raise ValueError(name)
        self.execute(f"""
const file = '{name}', tmp = file + process.pid + '.part';
fs.writeFileSync(tmp, payload());
fs.renameSync(tmp, file);
""", data=json.dumps(value).encode())

    def status(self):
        return json.loads(self.execute("print(fs.existsSync('status.json') ? read('status.json') : {});"))

    def start(self, token, log, stage):
        # Keep SSH open for diagnostics. Its exit is NOT a stop acknowledgement.
        if not re.fullmatch('[0-9a-f]{32}', token):
            raise ValueError('非法令牌')
        return subprocess.Popen(self.command(f"""
const tmp = path.join(dir, 'tmp'); fs.mkdirSync(tmp, {{recursive:true}});
const env = {{...process.env, TEMP:tmp, TMP:tmp, TMPDIR:tmp, HOME:tmp, USERPROFILE:tmp, LOCALAPPDATA:tmp, APPDATA:tmp,
  NODE_PATH:path.join(root, 'agent', 'node_modules'), RAYCHUI_TMP:tmp}};
const p = cp.spawnSync(process.execPath, ['remote-agent.ts', dir, '{token}'], {{env, stdio:'inherit', windowsHide:true}});
process.exit(p.status ?? 1);
"""), stdin=subprocess.DEVNULL, stdout=log, stderr=log)

    def pull(self, package, name, sha=None):
        part = package / (name + '.part')
        if not re.fullmatch(r'seg-\d+-\d+\.(mp4|json)', name):
            raise ValueError(name)
        if not sha:
            sha = json.loads(self.execute(f"print(sha('{name}'));"))
        with part.open('wb') as f:
            self.execute(f"fs.createReadStream('{name}').pipe(process.stdout);", stdout=f, timeout=180)
        publish(part, package / name, sha)


class TaildropTransport(OpenSSHTransport):
    """Optional Taildrop data plane. SSH still owns leases, receipts and integrity checks."""
    def send_archive(self, archive):
        subprocess.run(['tailscale', 'file', 'cp', archive, '100.109.23.9:'], check=True, timeout=180)
        self.execute(f"""
const archive = 'chunk.tar.part';
const src = path.join(require('os').homedir(), 'Downloads', '{archive.name}');
fs.copyFileSync(src, archive); fs.unlinkSync(src);
""" + UNPACK, timeout=120)

    def pull(self, package, name, sha=None):
        if not name.endswith('.mp4'):
            return super().pull(package, name, sha)
        if not re.fullmatch(r'seg-\d+-\d+\.mp4', name) or not sha:
            raise ValueError(name)
        remote = f'{self.job_id}-{secrets.token_hex(6)}-{name}'
        self.execute(f"""
const file = '{remote}';
fs.copyFileSync('{name}', file);
try {{ cp.execFileSync('tailscale', ['file','cp',file,process.env.SSH_CONNECTION.split(' ')[0]+':']); }}
finally {{ fs.unlinkSync(file); }}
""", timeout=180)
        src = Path.home() / 'Downloads' / remote
        deadline = time.monotonic() + 30
        while not src.is_file() and time.monotonic() < deadline:
            time.sleep(.2)
        part = package / (name + '.part')
        shutil.move(src, part)
        publish(part, package / name, sha)
