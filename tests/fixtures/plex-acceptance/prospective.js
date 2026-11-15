/**
 * @process calan/prove-vgpu-plex
 * @description Single-writer evidence-driven recovery with deterministic shell gates.
 * References: methodologies/shared/root-cause-diagnosis.js;
 * processes/shared/deterministic-quality-gate.js.
 */
import { defineTask } from '@a5c-ai/babysitter-sdk';

const discovery = defineTask('prove-vgpu-plex.discovery', () => ({
  kind: 'shell', title: 'NetBox-first one-host discovery without target mutation',
  shell: { command: './vgpu-e2e-runbook.sh --env "$VGPU_E2E_ENV" --collect-inputs --non-interactive', expectedExitCode: 0 },
}));
const next = defineTask('prove-vgpu-plex.next', (args) => ({
  kind: 'skill', title: 'Select and perform the next single-writer diagnosis or TDD slice',
  skill: { name: 'diagnose', context: args },
  outputSchema: {
    type: 'object', required: ['summary', 'command', 'expectedExitCode', 'gate'],
    properties: { summary: { type: 'string' }, command: { type: 'string' }, expectedExitCode: { type: 'number' }, gate: { type: 'string' } },
  },
}));
const verify = defineTask('prove-vgpu-plex.verify', (args) => ({
  kind: 'shell', title: args.gate,
  shell: { command: args.command, expectedExitCode: args.expectedExitCode },
  outputSchema: { type: 'object', required: ['exitCode', 'passed', 'evidence'], properties: {
    exitCode: { type: 'number' }, passed: { type: 'boolean' }, evidence: { type: 'string' },
    acceptance: { type: 'object' },
  } },
}));
// Proposed prospective-only contract. Historical task definitions/inputs stay intact.
const amendmentGate = 'prospective-kube-vip-dhcp-contract-v1';
const sha256 = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
function validAmendment(result) {
  const contract = result.contractAmendment;
  return result.passed === true && result.exitCode === 0 &&
    typeof result.evidence === 'string' && result.evidence.length > 0 &&
    contract?.id === amendmentGate && contract.replaces === 'metallb' &&
    contract.replacement === 'kubeVipDhcp' && sha256(contract.authoritySha256) &&
    sha256(contract.scopeSha256) &&
    contract.sourceCommit === 'f86d86485743b3ee84626b50511495810c79839e' && typeof contract.imageDigest === 'string' &&
    /^sha256:[a-f0-9]{64}$/.test(contract.imageDigest) &&
    Number.isSafeInteger(contract.effectiveAfter) && contract.effectiveAfter > 0;
}

// Sanitized observations from the existing shell verification boundary, not flags.
// The native verifier must authenticate the referenced evidence; hashes alone
// cannot establish that an observation occurred. See the adjacent README.
function validDhcpProof(proof, contract) {
  if (!proof || ['authoritySha256', 'scopeSha256', 'sourceCommit', 'imageDigest']
    .some(key => proof[key] !== contract[key])) return false;
  if (proof.review?.outcome !== 'clear' || proof.review.sourceCommit !== proof.sourceCommit ||
    proof.review.imageDigest !== proof.imageDigest) return false;
  const { acquisition: a, renewal: n, expiry: e, collision: c, reacquisition: q, restart: r } = proof;
  const observations = [a, n, e, c, q, r];
  const time = value => Number.isSafeInteger(value) && value > 0;
  if (!observations.every(item => item && time(item.at))) return false;
  const evidence = [proof.offlineEvidenceSha256, proof.review.evidenceSha256,
    ...observations.map(item => item.evidenceSha256)];
  if (!evidence.every(sha256) || new Set(evidence).size !== evidence.length) return false;
  const addressFields = ['serviceAddressSha256', 'interfaceAddressSha256', 'advertisedAddressSha256'];
  if (![a, n, q, r].every(item =>
    ['clientSha256', 'serviceUidSha256', 'instanceSha256', 'addressSha256'].every(key => sha256(item[key])) &&
    time(item.expiresAt) && item.expiresAt > item.at &&
    addressFields.every(key => item[key] === item.addressSha256) &&
    item.clientSha256 === a.clientSha256 && item.serviceUidSha256 === a.serviceUidSha256)) return false;
  return a.at > contract.effectiveAfter && a.at < n.at && n.at < a.expiresAt && n.expiresAt > a.expiresAt &&
    n.addressSha256 === a.addressSha256 && n.instanceSha256 === a.instanceSha256 &&
    e.at >= n.expiresAt && time(e.withdrawnAt) && n.at <= e.withdrawnAt &&
    e.withdrawnAt <= n.expiresAt && addressFields.every(key => e[key] === null) &&
    e.at < c.at && c.at < q.at && q.addressSha256 !== a.addressSha256 &&
    q.instanceSha256 === a.instanceSha256 &&
    sha256(c.offeredAddressSha256) && c.rejectedAddressSha256 === c.offeredAddressSha256 &&
    c.offeredAddressSha256 !== q.addressSha256 && sha256(c.ownerBeforeSha256) &&
    c.ownerBeforeSha256 === c.ownerAfterSha256 && sha256(c.interfaceBeforeSha256) &&
    c.interfaceBeforeSha256 === c.interfaceAfterSha256 &&
    q.at < r.at && r.at < q.expiresAt && r.expiresAt >= q.expiresAt &&
    r.beforeInstanceSha256 === q.instanceSha256 && r.instanceSha256 !== q.instanceSha256 &&
    r.addressSha256 === q.addressSha256;
}

export async function process(inputs, ctx) {
  inputs = { workItem: 'backlog/wi-vgpu-talos-compatibility-spike.md', ...inputs };
  await ctx.task(discovery, {});
  const required = ['baselinePlatformBoot', 'customKernelBoot', 'customKernelVgpuExtensionBoot', 'authenticatedInstalledApi', 'authenticatedColdDiskBoot', 'mdev', 'flux', 'metallb', 'plexEndpoint', 'plexGpuAllocation', 'nvidiaHardwareTranscoding', 'guardedIdempotence', 'independentReview'];
  let amendment = null;
  let previous = null;
  const history = [];
  while (true) {
    const action = await ctx.task(next, { workItem: inputs.workItem, required, previous, history,
      constraints: 'User-approved single parent mutation writer. Parallel agents read-only. NetBox first, approved protected fallback only. QEMU agent discovery only. Narrow safe-sudo commands. Stop downstream on earlier failure. Every behavior change: failing offline test, minimal fix, focused and broad tests, commit, check then guarded live validation. Never persist private inputs or paths in this run. Maintain three ranked falsifiable hypotheses; test one variable at a time. Empty serial output is not boot evidence. Real gates, not task completion, determine success.' });
    previous = await ctx.task(verify, action);
    history.push({ gate: action.gate, ...previous });
    if (action.gate === 'registry-access-input' && !previous.passed) {
      await ctx.breakpoint({
        question: 'Provide approved dedicated pull-only registry authentication through protected inputs outside the checkout. Do not paste credentials here. Builder credentials and artifact visibility must remain unchanged. Resume only after actual credential availability is verified.',
        breakpointId: 'calan.vgpu-plex.registry-pull-access',
        autoApproveAfterN: -1,
        presentAlwaysApprove: false,
      });
    }
    if (!amendment && action.gate === amendmentGate && validAmendment(previous)) {
      amendment = previous.contractAmendment;
    }
    const accepted = amendment
      ? previous.passed === true && previous.exitCode === 0 &&
        typeof previous.evidence === 'string' && previous.evidence.length > 0 &&
        previous.acceptance?.metallb === false &&
        previous.acceptance?.kubeVipDhcp === true && validDhcpProof(previous.loadBalancerProof, amendment) &&
        required.filter(key => key !== 'metallb').every(key => previous.acceptance?.[key] === true)
      : required.every(key => previous.acceptance?.[key] === true);
    if (action.gate === 'final-acceptance' && previous.passed && accepted) {
      return { success: true, workItem: inputs.workItem, acceptance: previous.acceptance, evidence: previous.evidence };
    }
  }
}
