# Plex proof overlay

This overlay is an **offline, suspended proof template**. It is not referenced by
the active application composition and must not be reconciled until a later
parent-only guarded gate authorizes it.

`../../plex-proof.yaml` is intentionally `suspend: true` and `prune: false`.
It uses the separate `plex-proof-source` GitRepository name so it cannot silently
follow the normal production source. A later reviewed Flux source object must pin
an approved isolated revision; this repository does not create it.

## Protected bindings

Flux must receive a non-optional target-side `flux-system/plex-proof-bindings`
ConfigMap through `postBuild.substituteFrom`. It is supplied only at the later
protected preflight/apply gate. Never commit, log, or infer its values.

Required bindings:

- `PLEX_PROOF_PV_PATH` and `PLEX_PROOF_NODE_NAME` for the owned, existing local
  volume and its node affinity;
- `PLEX_PROOF_NODE_NAME` is also the exact `kubernetes.io/hostname` selector
  for both workloads; the four `PLEX_PROOF_TOLERATION_*` values provide the
  approved original-node scheduling scope;
- `PLEX_PROOF_RUNTIME_CLASS`, `PLEX_PROOF_IMAGE`, and
  `PLEX_PROOF_NVIDIA_DEVICE_PLUGIN_IMAGE`. The runtime class is shared by both
  Plex and the NVIDIA device-plugin DaemonSet; the two image values must be
  exact immutable `@sha256:` references validated before use.

The protected ConfigMap is a parameter transport, not resource ownership,
identity, image provenance, or target-health proof.

## Runtime and admission constraints

The proof creates only its protected runtime-class name with the verified fixed
`nvidia` handler. Both workloads use it. Its isolated namespace is labelled for
privileged Pod Security Admission because the scoped device-plugin DaemonSet is
privileged; no cluster or machine policy is changed. Plex explicitly requests
`compute,video,utility` NVIDIA capabilities and does not override device-plugin
allocation with `NVIDIA_VISIBLE_DEVICES`.

## Storage and workload constraints

The overlay declares one retained 10Gi local PV/PVC pair with explicit
`volumeName` and node affinity. It must bind a uniquely owned existing volume;
it must not format, delete, reuse, or provision storage. The device plugin and
Plex are identically node-scoped. Plex requests and limits one GPU and requires a
non-optional private claim Secret at live time. The generic LoadBalancer Service
contains no MetalLB-specific behavior; its desired state selects the
`plex-proof-dhcp` class and declares the DHCP sentinel plus owned macvlan name.
Kube-vip owns runtime `hwaddr`, `requestedIP`, `vipHost`, and status fields; Flux
must not manage them so the same Service UID is adopted rather than recreated.
kube-vip/DHCP remains a separate guarded rollout and requires its complete lease
lifecycle evidence.

## Offline validation

```sh
node --test tests/test_plex_proof_overlay.mjs
kubectl kustomize kubernetes/clusters/talos/apps/plex-proof
```

These checks validate public structure only. They do not authorize or prove Flux
reconciliation, protected bindings, resource ownership, GPU allocation, service
reachability, DHCP behavior, Plex playback, or hardware transcoding.
