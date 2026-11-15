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
export async function process(inputs, ctx) {
  inputs = { workItem: 'backlog/wi-vgpu-talos-compatibility-spike.md', ...inputs };
  await ctx.task(discovery, {});
  const required = ['baselinePlatformBoot', 'customKernelBoot', 'customKernelVgpuExtensionBoot', 'authenticatedInstalledApi', 'authenticatedColdDiskBoot', 'mdev', 'flux', 'metallb', 'plexEndpoint', 'plexGpuAllocation', 'nvidiaHardwareTranscoding', 'guardedIdempotence', 'independentReview'];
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
    if (action.gate === 'final-acceptance' && previous.passed && required.every(key => previous.acceptance?.[key] === true)) {
      return { success: true, workItem: inputs.workItem, acceptance: previous.acceptance, evidence: previous.evidence };
    }
  }
}
