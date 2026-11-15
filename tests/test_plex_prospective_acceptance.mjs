// Offline process-boundary tests. No SDK, commands, runtime files or targets.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import vm from 'node:vm';
import test from 'node:test';

const fixture = new URL('./fixtures/plex-acceptance/', import.meta.url);
const historical = readFileSync(new URL('historical.js', fixture), 'utf8');
const proposed = readFileSync(new URL('prospective.js', fixture), 'utf8');
const sha = value => createHash('sha256').update(value).digest('hex');
const clone = value => JSON.parse(JSON.stringify(value));
const required = ['baselinePlatformBoot', 'customKernelBoot', 'customKernelVgpuExtensionBoot',
  'authenticatedInstalledApi', 'authenticatedColdDiskBoot', 'mdev', 'flux', 'metallb',
  'plexEndpoint', 'plexGpuAllocation', 'nvidiaHardwareTranscoding', 'guardedIdempotence', 'independentReview'];
const gate = 'prospective-kube-vip-dhcp-contract-v1';
const digest = label => sha(`SYNTHETIC ONLY: ${label}`);
const amendment = () => ({
  id: gate, replaces: 'metallb', replacement: 'kubeVipDhcp', effectiveAfter: 50,
  authoritySha256: digest('new explicit prospective authority'),
  scopeSha256: digest('approved disposable scope'),
  // Real required public source pin; approval and all proof remain synthetic.
  sourceCommit: 'f86d86485743b3ee84626b50511495810c79839e',
  imageDigest: `sha256:${digest('reviewed image')}`,
});
const receipt = () => ({ exitCode: 0, passed: true, evidence: 'synthetic-amendment',
  contractAmendment: amendment() });
function proof() {
  const lease = (label, at, expiresAt, address, instance) => ({
    evidenceSha256: digest(label), at, expiresAt,
    clientSha256: digest('DHCP client'), serviceUidSha256: digest('service UID'),
    instanceSha256: digest(instance), addressSha256: digest(address),
    serviceAddressSha256: digest(address), interfaceAddressSha256: digest(address),
    advertisedAddressSha256: digest(address),
  });
  return {
    authoritySha256: amendment().authoritySha256, scopeSha256: amendment().scopeSha256,
    sourceCommit: amendment().sourceCommit, imageDigest: amendment().imageDigest,
    offlineEvidenceSha256: digest('offline checks'),
    review: { outcome: 'clear', evidenceSha256: digest('public-only review'),
      sourceCommit: amendment().sourceCommit, imageDigest: amendment().imageDigest },
    acquisition: lease('acquisition', 100, 200, 'first lease', 'first pod'),
    renewal: lease('renewal', 150, 300, 'first lease', 'first pod'),
    expiry: { evidenceSha256: digest('expiry safety'), at: 300, withdrawnAt: 300,
      serviceAddressSha256: null, interfaceAddressSha256: null, advertisedAddressSha256: null },
    collision: { evidenceSha256: digest('collision and ownership'), at: 310,
      offeredAddressSha256: digest('conflict'), rejectedAddressSha256: digest('conflict'),
      ownerBeforeSha256: digest('other owner'), ownerAfterSha256: digest('other owner'),
      interfaceBeforeSha256: digest('pre-existing interface'), interfaceAfterSha256: digest('pre-existing interface') },
    reacquisition: lease('reacquisition and changed datapath', 320, 500, 'second lease', 'first pod'),
    restart: { ...lease('restart', 350, 500, 'second lease', 'replacement pod'),
      beforeInstanceSha256: digest('first pod') },
  };
}
const final = () => ({ exitCode: 0, passed: true, evidence: 'synthetic-final',
  acceptance: { ...Object.fromEntries(required.map(key => [key, true])), metallb: false, kubeVipDhcp: true },
  loadBalancerProof: proof() });
const step = (gate, result) => ({ gate, result });

async function run(source, script) {
  // Replace only the external SDK registration boundary, never process logic.
  const context = vm.createContext({});
  vm.runInContext(source.replace("import { defineTask } from '@a5c-ai/babysitter-sdk';",
    'const defineTask = (id, build) => ({ id, build });')
    .replace('export async function process', 'async function process') + '\nthis.entry = process;', context);
  const calls = [];
  let index = 0;
  const stop = new Error('synthetic input exhausted');
  const ctx = {
    async task(task, args) {
      calls.push(clone({ id: task.id, args, definition: task.build(args) }));
      if (task.id.endsWith('.discovery')) return {};
      if (task.id.endsWith('.next')) {
        if (index === script.length) throw stop;
        return { summary: 'synthetic', command: 'NOT EXECUTED', expectedExitCode: 0, gate: script[index].gate };
      }
      return clone(script[index++].result);
    },
    async breakpoint(args) { calls.push(clone({ breakpoint: args })); },
  };
  try { return { result: clone(await context.entry({}, ctx)), calls }; }
  catch (error) {
    if (error !== stop) throw error;
    return { result: null, calls };
  }
}

const historicalTrace = [
  step('registry-access-input', { exitCode: 1, passed: false, evidence: 'synthetic-denial' }),
  step('mdev-reconciliation', { exitCode: 0, passed: true, evidence: 'synthetic', acceptance: { mdev: true, metallb: false } }),
  step('final-acceptance', final()),
];

test('frozen historical source and every pre-amendment task input/definition/hash are unchanged', async () => {
  assert.equal(sha(historical), 'eb1397c289f575caf6308a65d5470e387f331e577c7bd7f74e6867506aa921e5');
  const before = await run(historical, historicalTrace);
  const after = await run(proposed, historicalTrace);
  assert.deepEqual(after, before);
  assert.deepEqual(after.calls.map(call => sha(JSON.stringify(call))), before.calls.map(call => sha(JSON.stringify(call))));
  assert.equal(after.result, null);
});

test('only a new passed explicit prospective receipt switches final acceptance; historical MetalLB stays false', async () => {
  const script = [...historicalTrace, step(gate, receipt()), step('final-acceptance', final())];
  const old = await run(historical, script);
  const current = await run(proposed, script);
  assert.equal(old.result, null);
  assert.equal(current.result?.success, true);
  assert.equal(current.result.acceptance.metallb, false);
  // All dispatched task inputs, including receipt dispatch, are byte-equivalent.
  assert.deepEqual(current.calls, old.calls.slice(0, current.calls.length));
  const lastNext = current.calls.filter(call => call.id?.endsWith('.next')).at(-1);
  assert.deepEqual(lastNext.args.required, required);
  assert.equal(lastNext.args.history[1].acceptance.metallb, false);
});

test('a kube-vip boolean and passed shell result cannot substitute for lease evidence', async () => {
  const result = final();
  delete result.loadBalancerProof;
  assert.equal((await run(proposed, [step(gate, receipt()), step('final-acceptance', result)])).result, null);
});

const invalidProofs = {
  'arbitrary booleans': result => { result.loadBalancerProof = { acquisition: true, renewal: true, expiry: true, reacquisition: true, collision: true, restart: true }; },
  'wrong authority': p => { p.authoritySha256 = digest('unapproved'); },
  'wrong scope': p => { p.scopeSha256 = digest('other VM'); },
  'unapproved source': p => { p.sourceCommit = 'f'.repeat(40); },
  'unapproved image': p => { p.imageDigest = `sha256:${digest('other image')}`; },
  'missing offline checks': p => { delete p.offlineEvidenceSha256; },
  'failed public review': p => { p.review.outcome = 'changes-required'; },
  'review of different source': p => { p.review.sourceCommit = 'f'.repeat(40); },
  'review of different image': p => { p.review.imageDigest = `sha256:${digest('other image')}`; },
  'renewal after expiration': p => { p.renewal.at = 201; },
  'renewal did not extend lease': p => { p.renewal.expiresAt = 200; },
  'renewal changed identity': p => { p.renewal.clientSha256 = digest('other client'); },
  'renewal changed address': p => { p.renewal.addressSha256 = digest('other address'); },
  'expiry not observed': p => { p.expiry.at = 299; },
  'late withdrawal': p => { p.expiry.withdrawnAt = 301; },
  'expired VIP still advertised': p => { p.expiry.advertisedAddressSha256 = p.renewal.addressSha256; },
  'expired interface retained': p => { p.expiry.interfaceAddressSha256 = p.renewal.addressSha256; },
  'expired service retained': p => { p.expiry.serviceAddressSha256 = p.renewal.addressSha256; },
  'reacquisition before expiry': p => { p.reacquisition.at = 299; },
  'unchanged-address-only proof': p => { p.reacquisition.addressSha256 = p.acquisition.addressSha256; },
  'stale reacquisition datapath': p => { p.reacquisition.interfaceAddressSha256 = p.acquisition.addressSha256; },
  'stale service publication': p => { p.reacquisition.serviceAddressSha256 = p.acquisition.addressSha256; },
  'stale advertisement': p => { p.reacquisition.advertisedAddressSha256 = p.acquisition.addressSha256; },
  'collision not rejected': p => { p.collision.rejectedAddressSha256 = digest('other offer'); },
  'collision selected': p => { p.collision.offeredAddressSha256 = p.collision.rejectedAddressSha256 = p.reacquisition.addressSha256; },
  'foreign owner changed': p => { p.collision.ownerAfterSha256 = digest('stolen'); },
  'preexisting interface damaged': p => { p.collision.interfaceAfterSha256 = digest('deleted'); },
  'no actual restart': p => { p.restart.instanceSha256 = p.reacquisition.instanceSha256; },
  'restart wrong prior instance': p => { p.restart.beforeInstanceSha256 = digest('wrong pod'); },
  'restart changed DHCP identity': p => { p.restart.clientSha256 = digest('other client'); },
  'restart changed service identity': p => { p.restart.serviceUidSha256 = digest('other service'); },
  'restart reused expired lease': p => { p.restart.at = 501; },
  'restart before reacquisition': p => { p.restart.at = 319; },
  'string timestamp': p => { p.acquisition.at = '100'; },
};
for (const name of ['acquisition', 'renewal', 'expiry', 'collision', 'reacquisition', 'restart']) {
  invalidProofs[`missing ${name}`] = p => { delete p[name]; };
  invalidProofs[`missing ${name} evidence`] = p => { delete p[name].evidenceSha256; };
  invalidProofs[`reused ${name} evidence`] = p => { p[name].evidenceSha256 = p.offlineEvidenceSha256; };
}
for (const [name, mutate] of Object.entries(invalidProofs)) {
  test(`rejects incomplete or inconsistent DHCP evidence: ${name}`, async () => {
    const result = final();
    mutate(name === 'arbitrary booleans' ? result : result.loadBalancerProof);
    assert.equal((await run(proposed, [step(gate, receipt()), step('final-acceptance', result)])).result, null);
  });
}

const invalidAmendments = {
  'failed gate': r => { r.passed = false; },
  'truthy passed': r => { r.passed = 'true'; },
  'nonzero exit': r => { r.exitCode = 1; },
  'absent receipt': r => { delete r.contractAmendment; },
  'absent gate evidence': r => { delete r.evidence; },
  'wrong contract': r => { r.contractAmendment.id = 'some-other-contract'; },
  'wrong replaced gate': r => { r.contractAmendment.replaces = 'independentReview'; },
  'wrong substitute': r => { r.contractAmendment.replacement = 'staticVip'; },
  'missing authority': r => { delete r.contractAmendment.authoritySha256; },
  'missing scope': r => { delete r.contractAmendment.scopeSha256; },
  'unpinned source': r => { r.contractAmendment.sourceCommit = 'main'; },
  'self-consistent wrong valid source SHA': r => { r.contractAmendment.sourceCommit = '1234567890abcdef1234567890abcdef12345678'; },
  'mutable image': r => { r.contractAmendment.imageDigest = 'latest'; },
  'missing prospective boundary': r => { delete r.contractAmendment.effectiveAfter; },
  'string prospective boundary': r => { r.contractAmendment.effectiveAfter = '50'; },
};
for (const [name, mutate] of Object.entries(invalidAmendments)) {
  test(`no prospective activation: ${name}`, async () => {
    const r = receipt();
    mutate(r);
    const result = final();
    // Even matching an invalid contract must not activate it.
    for (const key of ['sourceCommit', 'imageDigest']) {
      if (r.contractAmendment) {
        result.loadBalancerProof[key] = r.contractAmendment[key];
        result.loadBalancerProof.review[key] = r.contractAmendment[key];
      }
    }
    assert.equal((await run(proposed, [step(gate, r), step('final-acceptance', result)])).result, null);
  });
}
for (const key of required.filter(key => key !== 'metallb')) {
  for (const value of [false, undefined, 'true']) {
    test(`no completion without original ${key} gate (${value})`, async () => {
      const result = final();
      result.acceptance[key] = value;
      assert.equal((await run(proposed, [step(gate, receipt()), step('final-acceptance', result)])).result, null);
    });
  }
}
for (const [name, mutate] of Object.entries({
  'failed final': r => { r.passed = false; },
  'truthy final': r => { r.passed = 'true'; },
  'nonzero final': r => { r.exitCode = 1; },
  'missing final evidence': r => { delete r.evidence; },
  'MetalLB rewritten true': r => { r.acceptance.metallb = true; },
  'MetalLB omitted': r => { delete r.acceptance.metallb; },
  'kube-vip flag false': r => { r.acceptance.kubeVipDhcp = false; },
})) {
  test(`no completion: ${name}`, async () => {
    const result = final();
    mutate(result);
    assert.equal((await run(proposed, [step(gate, receipt()), step('final-acceptance', result)])).result, null);
  });
}

test('receipt in another task or final output is not an amendment gate', async () => {
  const result = { ...final(), contractAmendment: amendment() };
  assert.equal((await run(proposed, [step('other-gate', receipt()), step('final-acceptance', result)])).result, null);
});

test('original MetalLB acceptance remains unchanged before any amendment', async () => {
  const result = final();
  result.acceptance.metallb = true;
  assert.deepEqual(await run(proposed, [step('final-acceptance', result)]),
    await run(historical, [step('final-acceptance', result)]));
});

test('a later receipt cannot silently replace the first activated contract', async () => {
  const second = receipt();
  second.contractAmendment.authoritySha256 = digest('different authority');
  const result = final();
  result.loadBalancerProof.authoritySha256 = second.contractAmendment.authoritySha256;
  assert.equal((await run(proposed, [step(gate, receipt()), step(gate, second), step('final-acceptance', result)])).result, null);
});

test('old live observations cannot be recycled after a new prospective receipt', async () => {
  const r = receipt();
  r.contractAmendment.effectiveAfter = 100;
  assert.equal((await run(proposed, [step(gate, r), step('final-acceptance', final())])).result, null);
});
