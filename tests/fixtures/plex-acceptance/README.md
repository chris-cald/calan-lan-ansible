# Proposed Plex prospective acceptance amendment (DV preparation only)

This is a public, offline proposal, **not an adopted process or a live receipt**.
The [tracked authority context](../../../backlog/wi-vgpu-talos-compatibility-spike.md)
records the kube-vip DHCP substitution, but does not itself activate this code.
No previous approval, failed review, or false MetalLB evidence is rewritten.
Tracking: `wi-plex-acceptance-contract` (parent-owned draft, dependency gated).
Its file is absent in this branch, so no relative link or shared-branch merge is
introduced. Native verifier implementation, parent adoption and new prospective
approval remain incomplete; this artifact is suitable only for draft landing.

- [historical.js](historical.js): byte-for-byte copy of the permitted parent
  public process source; do not edit this baseline to make tests pass.
- [prospective.js](prospective.js): proposed replacement process source.
- [prospective.patch](prospective.patch): exact source delta for parent review
  (63 added lines, one replaced final-predicate line).
- [Offline tests](../../test_plex_prospective_acceptance.mjs): Node standard library
  only; synthetic task results, no SDK import, shell execution, journal access,
  credential access, remote access, or Babysitter run/replay.

Historical source SHA-256:
`eb1397c289f575caf6308a65d5470e387f331e577c7bd7f74e6867506aa921e5`.

## Replay seam

All three `defineTask` declarations, their schemas, the historical `required`
array (including `metallb`), every `ctx.task` input expression, registry breakpoint,
`previous`, and history insertion remain unchanged. There is no extra task call.
The amendment is local deterministic state derived **after** an existing verify
result, never from new process inputs or an edit to old results.

Only an action named `prospective-kube-vip-dhcp-contract-v1` with a valid new
passed receipt activates the alternate final predicate. Its first valid receipt
wins; subsequent receipts cannot silently change its authority or pins. Historical
MetalLB acceptance remains the original predicate until activation. After activation,
final MetalLB evidence must remain explicitly **false**. All twelve other original
acceptance gates still require literal `true`, including GPU allocation, real
NVIDIA transcoding, guarded idempotence, and independent review.

The task-boundary tests compare inputs, definitions, histories and SHA-256 hashes
of serialized dispatch records with the frozen original, through receipt dispatch
and beyond. These are **not native SDK task hashes or an actual journal replay**;
no private historical task records were consulted. Identical dispatched objects
and definitions are the offline evidence for preserving the native hash inputs.

## New receipt contract

The existing shell verification result must contain `passed: true`, `exitCode: 0`,
a nonempty `evidence` reference, and `contractAmendment` with:

| Field | Requirement |
| --- | --- |
| `id` | `prospective-kube-vip-dhcp-contract-v1` |
| `replaces` / `replacement` | `metallb` / `kubeVipDhcp` |
| `authoritySha256` | Hash of a **new explicit** prospective contract approval receipt |
| `scopeSha256` | Hash binding the approved disposable scope |
| `sourceCommit` | Exactly `f86d86485743b3ee84626b50511495810c79839e`, fixed in the validator with no caller override |
| `imageDigest` | Immutable `sha256:` plus 64-hex image digest |
| `effectiveAfter` | Positive integer Unix epoch milliseconds of activation boundary |

The native receipt verifier must establish that the approval covers this exact
contract, scope and source/image pins, and that `effectiveAfter` is no earlier
than its fresh gate verification. It must not turn the backlog entry, an old
approval, an unfinished review, or these synthetic tests into such a receipt.
If the image or verification adapter is not ready, **do not issue the receipt**.
This contract gate grants no additional publishing, deployment or target authority.

## Final evidence contract

The amended final shell result also requires strict success/zero exit/nonempty
evidence, `acceptance.kubeVipDhcp: true`, `acceptance.metallb: false`, and
`loadBalancerProof`. The latter binds the exact authority, scope, source and image
from the activated receipt. It includes source/image-matched clear public review,
offline evidence, and six individually hashed observations:

1. **Acquisition** after `effectiveAfter`: actual DHCP lease and matching Service,
   interface and advertised address, with DHCP client, Service UID and pod/process
   instance fingerprints and lease expiration.
2. **Renewal** before the first lease expires: same identity/address, extended
   expiration, matching datapath observations.
3. **Expiry safety** after the renewed expiration: withdrawal no later than expiry;
   Service, interface and advertisement all show no address. Raw observations must
   cover the expiry/error interval, not just a late snapshot after an unsafe gap.
4. **Collision/ownership**: offered conflicting address was rejected; the foreign
   owner and pre-existing interface remain unchanged.
5. **Reacquisition** after expiry/collision: a fresh lease for a **different**
   address and matching Service/interface/advertisement, preserving client and
   Service identity. This intentionally tests the known changed-address hazard.
6. **Restart** before that lease expires: a genuinely different instance, bound to
   the prior instance, preserving DHCP client, Service UID and address and a valid
   lease. This is restart identity evidence, not a ready-pod boolean.

All observation times use the same epoch-millisecond time base. Evidence hashes
must be distinct SHA-256 values for the canonical individual observation records,
not a single summary hash copied into every slot. Identity/address fingerprints
must be scope-bound opaque digests, not raw protected identities or endpoint
addresses. Use protected scope-salted fingerprints in a real producer to avoid
publishing enumerable address hashes. See the synthetic `proof()` fixture in the
[test](../../test_plex_prospective_acceptance.mjs) for the exact field names.

**Trust boundary:** these deterministic checks reject missing, boolean-only,
stale, misbound and inconsistent evidence; they cannot authenticate arbitrary JSON
or prove a DHCP event occurred. A separately reviewed native shell verifier must
read and integrity-check actual protected observations, approved pins and authority;
verify raw DHCP/Service/datapath/ownership/restart evidence; bind every observation
to the same scope; and only then emit this sanitized result. Hash-shaped strings
are not proof of artifact existence. Building/adopting that verifier and obtaining
real evidence are dependent DV work, not completed by this proposal. The unchanged
SDK output schema permits extra result properties; the parent must confirm that
its actual output adapter preserves them without changing historical task schemas.

## Exact parent adoption step (not performed here)

1. Have the independent public-only reviewer review this delta and tests; let the
   parent/doc worker record the DV dependencies. Do not start or replay Babysitter
   as part of this offline item.
2. In the parent checkout, compare `.a5c/processes/prove-vgpu-plex.js` byte-for-byte
   with `historical.js` and verify the SHA above. On any drift, **stop**; preserve
   both versions and review a new delta, never overwrite a collision.
3. Once parent adoption is authorized, preserve that original public process in a
   new exclusive backup and apply **only** the `historical.js` → `prospective.js`
   delta to the parent's `.a5c/processes/prove-vgpu-plex.js`. Do not change old task
   inputs, `required`, schemas, run inputs, results, journals or acceptance flags.
4. Only in a separately authorized normal continuation, after the native verifier
   and source/image/approval dependencies are ready, select a **new** existing
   `next`/`verify` task pair with the exact amendment gate name. Its fresh verified
   receipt activates the amendment prospectively. Do not edit or reinterpret a
   previously dispatched action, manufacture approval, or resume a run here.
5. Collect separately authorized real lifecycle evidence; only a subsequent
   `final-acceptance` satisfying every original non-MetalLB gate and this new
   contract may complete. No deployment or completion is claimed by this fixture.

## Red/green validation

Command: `node --test tests/test_plex_prospective_acceptance.mjs`

| Slice | Observed red | Observed green |
| --- | --- | --- |
| Prospective activation with MetalLB false | 1 pass / 1 fail | 2 pass |
| Reject boolean-only evidence | 2 pass / 1 fail | 3 pass |
| Validate lease lifecycle and bindings | 3 pass / 52 fail | 55 pass |
| Pins, strict final result, immutable first receipt; all other gates | 108 pass / 5 fail | 113 pass |
| Reject pre-amendment observations and absent boundary | 113 pass / 3 fail | 116 pass |
| Reject a self-consistent but wrong valid source SHA | 116 pass / 1 fail | 117 pass |

Independent review reported **CHANGES_REQUIRED (high)**: accepting any 40-hex
source value allowed a wrong source to pass when the receipt, proof and review
agreed with one another. The new regression reproduced actual completion for that
synthetic wrong-source result. The minimal fix compares the receipt source to the
literal full pin above, rather than validating only its shape. Existing proof and
review bindings then inherit that fixed pin. The successful fixture uses the
required public source commit, but its approval, image and observations are still
synthetic and convey no actual authority. The original failed review is not
reclassified as clearance; the corrected delta remains for draft landing only.

Relevant unchanged broader checks also passed: `test_vgpu_e2e_stack.py`,
`test_vgpu_talos_lifecycle.py` (24 tests),
`test_talos_vgpu_builder_and_flux.py`, `test_vgpu_e2e_runbook.py` (9 tests),
and `test_talos_foundation.py`. The final public-source hash check confirmed
that the parent process still exactly matches the frozen historical baseline.
Patch dry-run, new-file whitespace, JavaScript syntax and documentation links
also passed. Proposed source SHA-256:
`b186e315488cea612f4495863f92a9b5dae0fc7e26092b6c6394681d3518db2f`.

After the exact-pin correction, all 117 focused tests and the stack, lifecycle
(24 tests), builder/Flux and foundation checks were rerun and passed. The prior
runbook result (9 tests) is retained; its source and the historical fixture are
unchanged.

Root `README.md` and `CONTRIBUTING.md`
referenced by repository instructions are absent in this checkout; validation
commands were selected from the existing offline matrix. Historical source tests
were not edited. Except for the required public source commit, all test approvals,
hashes, identities and observations are synthetic; none is operational evidence.
