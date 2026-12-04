import assert from 'node:assert/strict';
import test from 'node:test';

import {
  classifyNetboxDiscovery,
  classifySshClientPolicy,
  createOperatorScopeObservation,
  evaluateFoundationPreflightGuards,
  matchesStaticHostPattern,
  matchesStaticHostStanza,
  resolveOriginalVmScope,
} from '../scripts/preflight_scope_guards.mjs';

const SYNTHETIC_HOST = 'pve.example.invalid';
const CONFIRMED_VM = '201';
const DEFAULT_VM = '200';
const POLICY = `Host ${SYNTHETIC_HOST}\n  IdentityFile ~/.ssh/id_ed25519\n`;
const SCOPE_CONFIRMATION_SHA256 = 'a'.repeat(64);
const CONTINUATION_SHA256 = 'b'.repeat(64);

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
    clientSideEffectsDisabled: true,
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

test('does not give unknown or command-capable content a nonsecret SSH-policy exemption', () => {
  for (const content of [
    'PuTTY-User-Key-File-3: ssh-ed25519\nEncryption: none\nPrivate-Lines: 1\nsynthetic-fixture-only\n',
    `Host ${SYNTHETIC_HOST}\n  RemoteCommand synthetic-command\n`,
    `Host ${SYNTHETIC_HOST}\n  PermitLocalCommand yes\n`,
    `Host ${SYNTHETIC_HOST}\n  ControlMaster auto\n`,
  ]) {
    assert.deepEqual(classifySshClientPolicy({ mode: 0o644, content }), {
      status: 'unrecognized-content-no-nonsecret-exemption',
    });
  }
});

test('classifies ordinary client-side behavior as requiring forced safe overrides', () => {
  assert.deepEqual(classifySshClientPolicy({
    mode: 0o644,
    content: `Host ${SYNTHETIC_HOST}\n  AddKeysToAgent yes\n  CanonicalizeHostname yes\n  RemoteForward 12345 localhost:22\n  IdentityFile ~/.ssh/id_ed25519\n`,
  }), { status: 'nonsecret-policy-requires-runtime-overrides' });
  assert.equal(matchesStaticHostPattern('pve*.invalid', SYNTHETIC_HOST), true);
  assert.equal(matchesStaticHostPattern('node?.example.invalid', 'node1.example.invalid'), true);
  assert.equal(matchesStaticHostPattern('node?.example.invalid', 'node12.example.invalid'), false);
  assert.equal(matchesStaticHostPattern('!pve-*.invalid', SYNTHETIC_HOST), false);
  assert.equal(matchesStaticHostStanza('pve*.invalid', SYNTHETIC_HOST), true);
  assert.equal(matchesStaticHostStanza('pve*.invalid !other.example.invalid', SYNTHETIC_HOST), false);
});

test('requires safe-runner proof for every accepted SSH policy', () => {
  const forwardingPolicy = classifySshClientPolicy({
    mode: 0o644,
    content: `Host *\n  ForwardAgent yes\n  IdentityFile ~/.ssh/id_ed25519\n`,
  });
  for (const clientSideEffectsDisabled of [false, undefined]) {
    assert.notEqual(evaluateFoundationPreflightGuards({
      ...passingFoundationInputs(),
      sshPolicy: forwardingPolicy,
      clientSideEffectsDisabled,
    }).status, 'foundation-ready-before-netbox');
  }
  assert.equal(evaluateFoundationPreflightGuards({
    ...passingFoundationInputs(),
    sshPolicy: forwardingPolicy,
    clientSideEffectsDisabled: true,
  }).status, 'foundation-ready-before-netbox');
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

test('adapts only hash-bound direct scope to a prospective observation selector', () => {
  assert.deepEqual(createOperatorScopeObservation({
    operatorConfirmedVmId: CONFIRMED_VM,
    scopeConfirmationSha256: SCOPE_CONFIRMATION_SHA256,
    continuationAuthoritySha256: CONTINUATION_SHA256,
  }), {
    status: 'operator-confirmed-observation-only',
    selectedVmId: CONFIRMED_VM,
    scopeConfirmationSha256: SCOPE_CONFIRMATION_SHA256,
    continuationAuthoritySha256: CONTINUATION_SHA256,
  });

  assert.throws(() => createOperatorScopeObservation({
    operatorConfirmedVmId: CONFIRMED_VM,
    scopeConfirmationSha256: 'not-a-hash',
    continuationAuthoritySha256: CONTINUATION_SHA256,
  }), TypeError);
});

test('uses the complete NetBox result truth table before any fallback', () => {
  assert.equal(classifyNetboxDiscovery({
    httpStatus: 200,
    completeResult: true,
    exactActiveApprovedMatches: 1,
  }), 'correlate-confirmed-scope');
  assert.equal(classifyNetboxDiscovery({
    httpStatus: 200,
    completeResult: true,
    exactActiveApprovedMatches: 0,
  }), 'original-fallback-eligible');
  for (const candidate of [
    { httpStatus: 200, completeResult: true, exactActiveApprovedMatches: 2 },
    { httpStatus: 200, completeResult: false, exactActiveApprovedMatches: 1 },
    { httpStatus: 401, completeResult: true, exactActiveApprovedMatches: 0 },
  ]) {
    assert.equal(classifyNetboxDiscovery(candidate), 'refuse');
  }
});

test('composes only applicable foundation guards before any network attempt', () => {
  assert.deepEqual(evaluateFoundationPreflightGuards(passingFoundationInputs()), {
    status: 'foundation-ready-before-netbox',
  });

  assert.deepEqual(evaluateFoundationPreflightGuards({
    ...passingFoundationInputs(),
    scope: createOperatorScopeObservation({
      operatorConfirmedVmId: CONFIRMED_VM,
      scopeConfirmationSha256: SCOPE_CONFIRMATION_SHA256,
      continuationAuthoritySha256: CONTINUATION_SHA256,
    }),
  }), { status: 'foundation-ready-before-netbox' });

  assert.notEqual(evaluateFoundationPreflightGuards({
    ...passingFoundationInputs(),
    scope: { status: 'operator-confirmed-observation-only', selectedVmId: CONFIRMED_VM },
  }).status, 'foundation-ready-before-netbox');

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
    sshPolicy: classifySshClientPolicy({
      mode: 0o644,
      content: `Host ${SYNTHETIC_HOST}\n  RemoteForward 12345 localhost:22\n  IdentityFile ~/.ssh/id_ed25519\n`,
    }),
    referencedIdentityFilePrivate: false,
    dynamicRoute: true,
    knownHostBinding: false,
    coreReferencesPrivate: false,
    netboxReadBoundary: false,
    clientSideEffectsDisabled: false,
  }), {
    status: 'refused-before-network',
    blockers: ['core-private-references', 'client-side-overrides', 'dynamic-ssh-route', 'referenced-identity-file', 'known-host-binding', 'netbox-read-boundary'],
  });

  assert.notEqual(evaluateFoundationPreflightGuards({
    ...passingFoundationInputs(),
    sshPolicy: classifySshClientPolicy({
      mode: 0o644,
      content: `Host ${SYNTHETIC_HOST}\n  AddKeysToAgent yes\n  IdentityFile ~/.ssh/id_ed25519\n`,
    }),
    clientSideEffectsDisabled: false,
  }).status, 'foundation-ready-before-netbox');
});
