import assert from 'node:assert/strict';
import test from 'node:test';

import {
  classifySshClientPolicy,
  evaluateFoundationPreflightGuards,
  resolveOriginalVmScope,
} from '../scripts/preflight_scope_guards.mjs';

const SYNTHETIC_HOST = 'pve.example.invalid';
const CONFIRMED_VM = '201';
const DEFAULT_VM = '200';
const POLICY = `Host ${SYNTHETIC_HOST}\n  IdentityFile ~/.ssh/id_ed25519\n`;

function passingFoundationInputs() {
  return {
    scope: resolveOriginalVmScope({
      operatorConfirmedVmId: CONFIRMED_VM,
      tfvarsVmId: Number(CONFIRMED_VM),
      tfvarsAuthority: 'authoritative-original-binding',
    }),
    sshPolicy: classifySshClientPolicy({ mode: 0o644, content: POLICY }),
    referencedIdentityFilePrivate: true,
    dynamicRoute: false,
    knownHostBinding: true,
    coreReferencesPrivate: true,
    netboxReadBoundary: true,
  };
}

test('allows a non-secret 0644 SSH client policy while preserving strict key privacy', () => {
  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: POLICY,
  }), { status: 'nonsecret-policy-acceptable' });

  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: '-----BEGIN OPENSSH PRIVATE KEY-----\n',
  }), { status: 'secret-material-requires-private-mode' });

  assert.deepEqual(classifySshClientPolicy({
    mode: 0o664,
    content: POLICY,
  }), { status: 'group-or-world-writable-policy-rejected' });
});

test('uses explicit operator scope only when metadata marks the conflicting TFVars default as unbound', () => {
  assert.deepEqual(resolveOriginalVmScope({
    operatorConfirmedVmId: CONFIRMED_VM,
    tfvarsVmId: DEFAULT_VM,
    tfvarsAuthority: 'unbound-canonical-default',
  }), {
    status: 'operator-confirmed-scope-overrides-unbound-default',
    selectedVmId: CONFIRMED_VM,
  });

  for (const tfvarsAuthority of ['authoritative-original-binding', 'unknown']) {
    assert.deepEqual(resolveOriginalVmScope({
      operatorConfirmedVmId: CONFIRMED_VM,
      tfvarsVmId: DEFAULT_VM,
      tfvarsAuthority,
    }), { status: 'authoritative-binding-conflict' });
  }
});

test('canonicalizes supported scalar VM identifiers and rejects non-scalars', () => {
  assert.deepEqual(resolveOriginalVmScope({
    operatorConfirmedVmId: CONFIRMED_VM,
    tfvarsVmId: Number(CONFIRMED_VM),
    tfvarsAuthority: 'authoritative-original-binding',
  }), {
    status: 'confirmed-scope-matches-tfvars',
    selectedVmId: CONFIRMED_VM,
  });

  assert.throws(() => resolveOriginalVmScope({
    operatorConfirmedVmId: [CONFIRMED_VM],
    tfvarsVmId: DEFAULT_VM,
    tfvarsAuthority: 'unbound-canonical-default',
  }), TypeError);
});

test('does not give unknown content a nonsecret SSH-policy exemption', () => {
  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: 'PuTTY-User-Key-File-3: ssh-ed25519\nEncryption: none\nPrivate-Lines: 1\nsynthetic-fixture-only\n',
  }), { status: 'unrecognized-content-no-nonsecret-exemption' });
});

test('accepts ordinary full-line SSH comments in an otherwise supported policy', () => {
  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: `# ordinary OpenSSH comment\n${POLICY}`,
  }), { status: 'nonsecret-policy-acceptable' });
});

test('requires explicit verified booleans and a selected scalar scope before network', () => {
  const malformedEvidence = [
    ['coreReferencesPrivate', 'failed'],
    ['referencedIdentityFilePrivate', { status: 'failed' }],
    ['knownHostBinding', 'missing'],
    ['netboxReadBoundary', 'invalid'],
    ['dynamicRoute', undefined],
    ['scope', { status: 'confirmed-scope-matches-tfvars' }],
  ];

  for (const [field, value] of malformedEvidence) {
    assert.notEqual(evaluateFoundationPreflightGuards({
      ...passingFoundationInputs(),
      [field]: value,
    }).status, 'foundation-ready-before-netbox', `${field} must be explicit valid proof`);
  }
});

test('composes only applicable foundation guards before any network attempt', () => {
  assert.deepEqual(evaluateFoundationPreflightGuards(passingFoundationInputs()), {
    status: 'foundation-ready-before-netbox',
  });

  assert.deepEqual(evaluateFoundationPreflightGuards({
    ...passingFoundationInputs(),
    scope: resolveOriginalVmScope({
      operatorConfirmedVmId: CONFIRMED_VM,
      tfvarsVmId: DEFAULT_VM,
      tfvarsAuthority: 'unknown',
    }),
  }), { status: 'refused-before-network', blockers: ['original-vm-scope'] });

  assert.deepEqual(evaluateFoundationPreflightGuards({
    ...passingFoundationInputs(),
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
