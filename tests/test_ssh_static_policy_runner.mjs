import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import test from 'node:test';

import {
  buildApprovedSafeSudoReadInvocation,
  buildForcedReadOnlySshArgs,
  buildNativeEffectiveConfigArgs,
  splitSshInvocation,
} from '../scripts/ssh_static_policy_runner.mjs';

const host = 'pve.example.invalid';

test('binds the same verified host to a fixed approved safe-sudo read command', () => {
  const args = buildApprovedSafeSudoReadInvocation({
    config: '/synthetic/config',
    knownHosts: '/synthetic/known_hosts',
    host,
    subcommand: 'qm-get-config',
    vmId: '201',
  });
  const hostIndex = args.indexOf(host);
  assert.ok(hostIndex > 0);
  assert.deepEqual(args.slice(hostIndex), [
    host,
    'sudo', '-n', '/usr/local/sbin/safe-sudo', 'qm-get-config', '201',
  ]);
  assert.throws(() => buildApprovedSafeSudoReadInvocation({
    config: '/synthetic/config', knownHosts: '/synthetic/known_hosts', host,
    subcommand: 'not-approved', vmId: '201',
  }), TypeError);
});

test('splits a full approved SSH invocation without passing ssh as the host', () => {
  const invocation = buildApprovedSafeSudoReadInvocation({
    config: '/synthetic/config', knownHosts: '/synthetic/known_hosts', host,
    subcommand: 'qm-get-config', vmId: '201',
  });
  const { command, args } = splitSshInvocation(invocation);
  assert.equal(command, 'ssh');
  assert.equal(args.includes('ssh'), false);
  assert.equal(args[args.indexOf(host)], host);
});

test('proves synthetic effective-config resolution does not require agent or key access', () => {
  const dir = mkdtempSync(join(tmpdir(), 'ssh-effective-config-'));
  try {
    const config = join(dir, 'config');
    const knownHosts = join(dir, 'known_hosts');
    const absentAgent = join(dir, 'absent-agent.sock');
    const absentIdentity = join(dir, 'absent-public-selector');
    writeFileSync(config, [
      `Host pve*.invalid`,
      `  HostName ${host}`,
      `  IdentityAgent ${absentAgent}`,
      `  IdentityFile ${absentIdentity}`,
      '',
    ].join('\n'), { mode: 0o600 });
    writeFileSync(knownHosts, '', { mode: 0o600 });
    const args = buildNativeEffectiveConfigArgs({ config, knownHosts, host });
    const effective = spawnSync('ssh', [...args, host], {
      encoding: 'utf8',
      env: { ...process.env, SSH_AUTH_SOCK: absentAgent },
    });
    assert.equal(effective.status, 0);
    const values = new Map((effective.stdout || '').split(/\r?\n/).flatMap(line => {
      const [key, ...rest] = line.split(' ');
      return key && rest.length ? [[key, rest.join(' ')]] : [];
    }));
    assert.equal(values.get('hostname'), host);
    assert.equal(values.get('identityagent'), absentAgent);
    assert.equal(values.get('identityfile'), absentIdentity);
    assert.equal(values.get('canonicalizehostname'), 'false');
    assert.equal(values.get('permitlocalcommand'), 'no');
    assert.equal(values.get('controlmaster'), 'false');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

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
