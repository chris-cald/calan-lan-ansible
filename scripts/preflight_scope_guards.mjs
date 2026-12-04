const SSH_POLICY_DIRECTIVES = new Set([
  'host',
  'hostname',
  'user',
  'port',
  'identityfile',
  'identityagent',
  'userknownhostsfile',
  'identitiesonly',
  'preferredauthentications',
  'passwordauthentication',
  'kbdinteractiveauthentication',
  'batchmode',
  'stricthostkeychecking',
  'updatehostkeys',
  'forwardagent',
  'clearallforwardings',
  'requesttty',
  'addkeystoagent',
  'canonicaldomains',
  'canonicalizehostname',
  'hostkeyalgorithms',
  'ignoreunknown',
  'kexalgorithms',
  'pubkeyacceptedalgorithms',
  'remoteforward',
  'usekeychain',
]);

const RUNTIME_OVERRIDE_DIRECTIVES = new Set([
  'addkeystoagent',
  'canonicaldomains',
  'canonicalizehostname',
  'remoteforward',
  'usekeychain',
]);

/** Matches one positive, static OpenSSH Host wildcard pattern only. */
export function matchesStaticHostPattern(pattern, hostname) {
  if (typeof pattern !== 'string' || typeof hostname !== 'string' || !pattern || pattern.startsWith('!')) return false;
  const expression = [...pattern].map((character) => {
    if (character === '*') return '.*';
    if (character === '?') return '.';
    return /[|\\{}()[\]^$+.]/.test(character) ? `\\${character}` : character;
  }).join('');
  return new RegExp(`^${expression}$`, 'i').test(hostname);
}

/** Rejects every multi-pattern or negated Host stanza before identity selection. */
export function matchesStaticHostStanza(patterns, hostname) {
  if (typeof patterns !== 'string') return false;
  const tokens = patterns.trim().split(/\s+/).filter(Boolean);
  return tokens.length === 1 && matchesStaticHostPattern(tokens[0], hostname);
}

function canonicalVmId(value) {
  if (typeof value === 'string' && /^[1-9][0-9]*$/.test(value)) {
    return value;
  }
  if (typeof value === 'number' && Number.isSafeInteger(value) && value > 0) {
    return String(value);
  }
  throw new TypeError('expected a positive scalar VM identifier');
}

function sha256(value) {
  if (typeof value !== 'string' || !/^[a-f0-9]{64}$/i.test(value)) {
    throw new TypeError('expected a SHA-256 hex digest');
  }
  return value.toLowerCase();
}

function canonicalSelectedVmId(value) {
  return typeof value === 'string' && canonicalVmId(value) === value;
}

/**
 * Positively recognizes a limited, non-secret SSH client-policy grammar.
 * A client policy may name a private key but must not contain key material;
 * the referenced key still needs its own strict guard.
 */
export function classifySshClientPolicy({ mode, content }) {
  if (!Number.isInteger(mode) || typeof content !== 'string') {
    throw new TypeError('expected numeric mode and policy text');
  }
  if ((mode & 0o022) !== 0) {
    return { status: 'group-or-world-writable-policy-rejected' };
  }
  if (/-----BEGIN(?: [A-Z0-9]+)? PRIVATE KEY-----/i.test(content)) {
    return { status: 'secret-material-requires-private-mode' };
  }

  let requiresRuntimeOverrides = false;
  for (const rawLine of content.split(/\r?\n/)) {
    if (rawLine.trimStart().startsWith('#')) continue;
    const line = rawLine.replace(/\s+#.*$/, '').trim();
    if (!line) continue;
    const match = /^([A-Za-z][A-Za-z0-9]*)\s+(.+)$/.exec(line);
    const directive = match?.[1].toLowerCase();
    if (!match || !SSH_POLICY_DIRECTIVES.has(directive)) {
      return { status: 'unrecognized-content-no-nonsecret-exemption' };
    }
    if (RUNTIME_OVERRIDE_DIRECTIVES.has(directive)) requiresRuntimeOverrides = true;
  }
  return { status: requiresRuntimeOverrides ? 'nonsecret-policy-requires-runtime-overrides' : 'nonsecret-policy-acceptable' };
}

/**
 * Selects a confirmed original VM only when positive metadata explicitly says
 * a differing TFVars value is an unbound default. Unknown and authoritative
 * mismatches remain conflicts. This never edits either source or proves live
 * target provenance.
 */
export function resolveOriginalVmScope({ operatorConfirmedVmId, tfvarsVmId, tfvarsAuthority }) {
  const confirmedVmId = canonicalVmId(operatorConfirmedVmId);
  const canonicalTfvarsVmId = canonicalVmId(tfvarsVmId);
  if (confirmedVmId === canonicalTfvarsVmId) {
    return { status: 'confirmed-scope-matches-tfvars', selectedVmId: confirmedVmId };
  }
  if (tfvarsAuthority === 'unbound-canonical-default') {
    return {
      status: 'operator-confirmed-scope-overrides-unbound-default',
      selectedVmId: confirmedVmId,
    };
  }
  return { status: 'authoritative-binding-conflict' };
}

/**
 * Adapts direct current operator scope to the separate, prospective foundation
 * observation stage. Both caller-verified authority hashes are retained so
 * this cannot be confused with a TFVars provenance finding or original action.
 */
export function createOperatorScopeObservation({
  operatorConfirmedVmId,
  scopeConfirmationSha256,
  continuationAuthoritySha256,
}) {
  return {
    status: 'operator-confirmed-observation-only',
    selectedVmId: canonicalVmId(operatorConfirmedVmId),
    scopeConfirmationSha256: sha256(scopeConfirmationSha256),
    continuationAuthoritySha256: sha256(continuationAuthoritySha256),
  };
}

/**
 * Classifies a complete NetBox discovery result. Only one exact active,
 * approved match correlates the scope; only zero allows the documented original
 * fallback. Every transport, completeness, or ambiguity failure refuses.
 */
export function classifyNetboxDiscovery({ httpStatus, completeResult, exactActiveApprovedMatches }) {
  if (httpStatus !== 200 || completeResult !== true || !Number.isInteger(exactActiveApprovedMatches) || exactActiveApprovedMatches < 0) {
    return 'refuse';
  }
  if (exactActiveApprovedMatches === 1) return 'correlate-confirmed-scope';
  if (exactActiveApprovedMatches === 0) return 'original-fallback-eligible';
  return 'refuse';
}

/**
 * The frozen, synthetic foundation-preflight composition. Flux and Plex
 * storage are deliberately not inputs: they are downstream stage prerequisites
 * and cannot waive any identity, privacy, NetBox, or route guard here.
 */
export function evaluateFoundationPreflightGuards({
  scope,
  sshPolicy,
  referencedIdentityFilePrivate,
  dynamicRoute,
  knownHostBinding,
  coreReferencesPrivate,
  netboxReadBoundary,
  clientSideEffectsDisabled,
}) {
  const blockers = [];
  if (coreReferencesPrivate !== true) blockers.push('core-private-references');
  const scopeStatusAccepted = ['confirmed-scope-matches-tfvars', 'operator-confirmed-scope-overrides-unbound-default'].includes(scope?.status);
  const operatorObservationScope = scope?.status === 'operator-confirmed-observation-only';
  let hashBoundOperatorScope = false;
  try {
    hashBoundOperatorScope = operatorObservationScope
      && sha256(scope.scopeConfirmationSha256) === scope.scopeConfirmationSha256
      && sha256(scope.continuationAuthoritySha256) === scope.continuationAuthoritySha256;
  } catch {
    hashBoundOperatorScope = false;
  }
  let selectedVmIsScalar = false;
  try {
    selectedVmIsScalar = canonicalSelectedVmId(scope?.selectedVmId);
  } catch {
    selectedVmIsScalar = false;
  }
  if ((!scopeStatusAccepted && !hashBoundOperatorScope) || !selectedVmIsScalar) blockers.push('original-vm-scope');
  const sshPolicyAccepted = ['nonsecret-policy-acceptable', 'nonsecret-policy-requires-runtime-overrides'].includes(sshPolicy?.status);
  if (!sshPolicyAccepted) blockers.push('ssh-client-policy');
  if (sshPolicyAccepted && clientSideEffectsDisabled !== true) blockers.push('client-side-overrides');
  if (dynamicRoute !== false) blockers.push('dynamic-ssh-route');
  if (referencedIdentityFilePrivate !== true) blockers.push('referenced-identity-file');
  if (knownHostBinding !== true) blockers.push('known-host-binding');
  if (netboxReadBoundary !== true) blockers.push('netbox-read-boundary');
  return blockers.length === 0
    ? { status: 'foundation-ready-before-netbox' }
    : { status: 'refused-before-network', blockers };
}
