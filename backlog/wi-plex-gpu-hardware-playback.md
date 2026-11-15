---
$schema: schemas/plex-work-item.json
id: wi-plex-gpu-hardware-playback
title: Prove actual Plex GPU allocation and hardware-transcoded playback
summary: Prove actual Plex GPU allocation and hardware-transcoded playback without expanding approved scope.
type: work-item
subtype: task
lifecycle: draft
status: draft
status_reason: awaiting-approval
priority: high
owner: parent-session
tags:
  - hitl
  - plex
  - vgpu
links:
  depends_on:
    - '[[wi-plex-flux-nvidia-plex-storage]]'
  reference:
    - '[[wi-plex-completion]]'
---

# Prove actual Plex GPU allocation and hardware-transcoded playback

## Goal

Demonstrate the running Plex pod receives its intended GPU and performs a real
hardware-transcoded playback session, with contemporaneous client, Plex and
NVIDIA evidence. Reachability, a synthetic smoke Job and direct play are not enough.

## Approval gate and delegation

Parent approves the bounded playback/claim operation, selected test media and
resource impact. Obtain a fresh claim only when ready for the approved Plex Pass
account through private intake; no token, account identity, license material or
private media/path in Git. Agents inspect evidence/targets read-only.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

No real-transcode checker currently exists. Implement a bounded evidence checker
with offline red-green tests that rejects smoke-only `nvidia-smi`, direct play,
software fallback and mismatched pod/session evidence. Its tests are not live
hardware proof; actual playback remains mandatory.

## Tasks

- [ ] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Bind the actual Plex pod/container, node and image digest to its explicit GPU request/limit and allocated device. Show the assigned GPU is usable inside Plex, not merely node allocatable.
- [ ] Claim/authenticate only through fresh protected intake and verify approved Plex Pass capability without recording secrets, account identities or license material in public evidence.
- [ ] Force a real playback conversion rather than direct play/stream copy; prove the required hardware decode/encode path using Plex transcode-session facts and simultaneous NVIDIA process/engine activity for that pod.
- [ ] Correlate actual client playback continuity and successful output with GPU-backed Plex activity and the accepted service address; rule out software fallback or a different workload generating the GPU metrics.
- [ ] Preserve failed/partial sessions, exact exits and sanitized measurements; recheck full native health and retained data. A smoke test, dashboard hardware label alone or successful HTTP response cannot close this item.

## Relationships

- `part_of`: wi-plex-completion

## Evidence

No completion evidence is asserted by this item. Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.
