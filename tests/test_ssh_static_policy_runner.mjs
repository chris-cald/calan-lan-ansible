import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import test from 'node:test';

import { buildForcedReadOnlySshArgs } from '../scripts/ssh_static_policy_runner.mjs';

const host = 'pve.example.invalid';

test('builds forced no-side-effect SSH args without changing approved host selection', () => {
  const dir = mkdtempSync(join(tmpdir(), 'ssh-static-policy-'));
  try {
    const config = join(dir, 'config');
    const knownHosts = join(dir, 'known_hosts');
    const identity = join(dir, 'id_synthetic');
    writeFileSync(config, [
      `Host pve*.invalid`,
      `  HostName ${host}`,
      '  User fixture-user',
      `  IdentityFile ${identity}`,
      '  AddKeysToAgent yes',
      '  CanonicalizeHostname yes',
      '  RemoteForward 12345 localhost:22',
      '',
    ].join('\n'), { mode: 0o600 });
    writeFileSync(knownHosts, '', { mode: 0o600 });

    const args = buildForcedReadOnlySshArgs({ config, knownHosts, host });
    assert.deepEqual(args.slice(0, 20), [
      '-F', config,
      '-o', 'BatchMode=yes',
      '-o', 'StrictHostKeyChecking=yes',
      '-o', `UserKnownHostsFile=${knownHosts}`,
      '-o', 'GlobalKnownHostsFile=/dev/null',
      '-o', 'UpdateHostKeys=no',
      '-o', 'ClearAllForwardings=yes',
      '-o', 'ForwardAgent=no',
      '-o', 'AddKeysToAgent=no',
      '-o', 'CanonicalizeHostname=no',
    ]);

    const effective = spawnSync('ssh', ['-G', ...args, host], { encoding: 'utf8' });
    assert.equal(effective.status, 0);
    const values = new Map((effective.stdout || '').split(/\r?\n/).flatMap(line => {
      const [key, ...rest] = line.split(' ');
      return key && rest.length ? [[key, rest.join(' ')]] : [];
    }));
    assert.equal(values.get('hostname'), host);
    assert.equal(values.get('user'), 'fixture-user');
    assert.equal(values.get('identityfile'), identity);
    assert.equal(values.get('addkeystoagent'), 'false');
    assert.equal(values.get('canonicalizehostname'), 'false');
    assert.equal(values.get('clearallforwardings'), 'yes');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
