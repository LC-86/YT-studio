// 复用标准库解析器，重复键检测、路径解析、契约校验都只有一个实现。
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export function loadChannel(channelConfig) {
  const args = ['show', '--json'];
  if (channelConfig !== undefined) args.push('--channel-config', channelConfig);
  const cli = fileURLToPath(new URL('./channel', import.meta.url));
  const result = spawnSync(cli, args, { encoding: 'utf8' });
  if (result.error) throw result.error;
  if (result.status !== 0) {
    throw Object.assign(new Error(result.stderr.trim()), { code: 'E_CHANNEL_CONFIG_INVALID', exitCode: 2 });
  }
  if (result.stderr) process.stderr.write(result.stderr);
  return JSON.parse(result.stdout);
}
