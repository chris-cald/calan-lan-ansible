import assert from 'node:assert/strict';
import test from 'node:test';

import {
  classifySshClientPolicy,
  evaluateFoundationPreflightGuards,
  resolveOriginalVmScope,
} from '../scripts/preflight_scope_guards.mjs';

test('allows a non-secret 0644 SSH client policy while preserving strict key privacy', () => {
  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: 'Host pve-836-01.invalid\n  IdentityFile ~/.ssh/id_ed25519\n',
  }), { status: 'nonsecret-policy-acceptable' });

  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: '-----BEGIN OPENSSH PRIVATE KEY-----\n',
  }), { status: 'secret-material-requires-private-mode' });

  assert.deepEqual(classifySshClientPolicy({
    mode: 0o664,
    content: 'Host pve-836-01.invalid\n  IdentityFile ~/.ssh/id_ed25519\n',
  }), { status: 'group-or-world-writable-policy-rejected' });
});

test('uses explicit operator scope only when metadata marks the conflicting TFVars default as unbound', () => {
  assert.deepEqual(resolveOriginalVmScope({
    operatorConfirmedVmId: '128',
    tfvarsVmId: '100',
    tfvarsAuthority: 'unbound-canonical-default',
  }), {
    status: 'operator-confirmed-scope-overrides-unbound-default',
    selectedVmId: '128',
  });

  assert.deepEqual(resolveOriginalVmScope({
    operatorConfirmedVmId: '128',
    tfvarsVmId: '100',
    tfvarsAuthority: 'authoritative-original-binding',
  }), { status: 'authoritative-binding-conflict' });

  assert.deepEqual(resolveOriginalVmScope({
    operatorConfirmedVmId: '128',
    tfvarsVmId: '100',
    tfvarsAuthority: 'unknown',
  }), { status: 'authoritative-binding-conflict' });
});

test('canonicalizes supported scalar VM identifiers and rejects non-scalars', () => {
  assert.deepEqual(resolveOriginalVmScope({
    operatorConfirmedVmId: '128',
    tfvarsVmId: 128,
    tfvarsAuthority: 'authoritative-original-binding',
  }), {
    status: 'confirmed-scope-matches-tfvars',
    selectedVmId: '128',
  });

  assert.throws(() => resolveOriginalVmScope({
    operatorConfirmedVmId: ['128'],
    tfvarsVmId: '100',
    tfvarsAuthority: 'unbound-canonical-default',
  }), TypeError);
});

test('does not give unknown content a nonsecret SSH-policy exemption', () => {
  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: 'PuTTY-User-Key-File-3: ssh-ed25519\nEncryption: none\nPrivate-Lines: 1\nsynthetic-fixture-only\n',
  }), { status: 'unrecognized-content-no-nonsecret-exemption' });
});

test('composes only applicable foundation guards before any network attempt', () => {
  const scope = resolveOriginalVmScope({
    operatorConfirmedVmId: '128',
    tfvarsVmId: '100',
    tfvarsAuthority: 'unbound-canonical-default',
  });
  const sshPolicy = classifySshClientPolicy({
    mode: 0o644,
    content: 'Host pve-836-01.invalid\n  IdentityFile ~/.ssh/id_ed25519\n',
  });

  assert.deepEqual(evaluateFoundationPreflightGuards({
    scope,
    sshPolicy,
    referencedIdentityFilePrivate: true,
    dynamicRoute: false,
    knownHostBinding: true,
    coreReferencesPrivate: true,
    netboxReadBoundary: true,
  }), { status: 'foundation-ready-before-netbox' });

  assert.deepEqual(evaluateFoundationPreflightGuards({
    scope: resolveOriginalVmScope({
      operatorConfirmedVmId: '128',
      tfvarsVmId: '100',
      tfvarsAuthority: 'unknown',
    }),
    sshPolicy,
    referencedIdentityFilePrivate: true,
    dynamicRoute: false,
    knownHostBinding: true,
    coreReferencesPrivate: true,
    netboxReadBoundary: true,
  }), { status: 'refused-before-network', blockers: ['original-vm-scope'] });

  assert.deepEqual(evaluateFoundationPreflightGuards({
    scope,
    sshPolicy,
    referencedIdentityFilePrivate: false,
    dynamicRoute: true,
    knownHostBinding: false,
    coreReferencesPrivate: false,
    netboxReadBoundary: false,
  }), {
    status: 'refused-before-network',
    blockers: ['core-private-references', 'dynamic-ssh-route', 'referenced-identity-file', 'known-host-binding', 'netbox-read-boundary'],
  });
});
