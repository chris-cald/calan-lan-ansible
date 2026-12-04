import path from 'node:path';

function absolutePath(value, label) {
  if (typeof value !== 'string' || !path.isAbsolute(value) || /[\r\n\0]/.test(value)) {
    throw new TypeError(`expected one absolute ${label} path`);
  }
  return value;
}

function staticHost(value) {
  if (typeof value !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9.-]*$/.test(value)) {
    throw new TypeError('expected one static host name');
  }
  return value;
}

/**
 * Builds the fixed, non-interactive SSH policy for a prevalidated static route.
 * It does not invoke SSH, parse a config, load a key, or create forwarding.
 */
export function buildForcedReadOnlySshArgs({ config, knownHosts, host }) {
  const configPath = absolutePath(config, 'SSH config');
  const knownHostsPath = absolutePath(knownHosts, 'known-hosts');
  staticHost(host);
  return [
    '-F', configPath,
    '-o', 'BatchMode=yes',
    '-o', 'StrictHostKeyChecking=yes',
    '-o', `UserKnownHostsFile=${knownHostsPath}`,
    '-o', 'GlobalKnownHostsFile=/dev/null',
    '-o', 'UpdateHostKeys=no',
    '-o', 'ClearAllForwardings=yes',
    '-o', 'ForwardAgent=no',
    '-o', 'AddKeysToAgent=no',
    '-o', 'CanonicalizeHostname=no',
    '-o', 'PasswordAuthentication=no',
    '-o', 'KbdInteractiveAuthentication=no',
    '-o', 'RequestTTY=no',
  ];
}

/**
 * Binds one validated host to one approved safe-sudo read command. Callers
 * cannot substitute a shell fragment, a different host, or an unlisted action.
 */
/**
 * Splits a complete approved SSH invocation into spawn command and argv.
 * Callers must not pass the complete invocation as argv to another `ssh`.
 */
export function splitSshInvocation(invocation) {
  if (!Array.isArray(invocation) || invocation[0] !== 'ssh') {
    throw new TypeError('expected a complete ssh invocation');
  }
  return { command: 'ssh', args: invocation.slice(1) };
}

/**
 * Builds the fixture-or-explicit-exception-only native effective-config argv.
 * It retains any declared IdentityAgent reference but disables authentication,
 * execution, multiplexing, canonicalization, forwarding, and local commands.
 */
export function buildNativeEffectiveConfigArgs({ config, knownHosts, host }) {
  return [
    '-G',
    ...buildForcedReadOnlySshArgs({ config, knownHosts, host }),
    '-o', 'PubkeyAuthentication=no',
    '-o', 'RemoteCommand=none',
    '-o', 'PermitLocalCommand=no',
    '-o', 'ControlMaster=no',
    '-o', 'ControlPersist=no',
  ];
}

export function buildApprovedSafeSudoReadInvocation({ config, knownHosts, host, subcommand, vmId }) {
  const hostname = staticHost(host);
  if (!['qm-get-config', 'qm-guest-agent-network'].includes(subcommand)) {
    throw new TypeError('expected an approved safe-sudo read subcommand');
  }
  if (typeof vmId !== 'string' || !/^[1-9][0-9]*$/.test(vmId)) {
    throw new TypeError('expected a positive VM identifier');
  }
  return [
    'ssh',
    ...buildForcedReadOnlySshArgs({ config, knownHosts, host: hostname }),
    hostname,
    'sudo', '-n', '/usr/local/sbin/safe-sudo', subcommand, vmId,
  ];
}
