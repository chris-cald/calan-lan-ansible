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
  const hostname = staticHost(host);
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
