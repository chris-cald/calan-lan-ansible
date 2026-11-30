import assert from 'node:assert/strict';
import test from 'node:test';

import { compareProvenanceDocuments, inspectProvenanceDocument } from '../scripts/original_vm_provenance_reader.mjs';

test('recognizes whitelisted provenance keys at arbitrary JSON nesting', () => {
  const result = inspectProvenanceDocument(JSON.stringify({
    values: { root_module: { child_modules: [{ resources: [{ values: {
      vm_id: 'fixture-vm',
      proxmox_node: 'fixture-node',
      mac_address: 'fixture-mac',
      parent_pci_device: 'fixture-host-bdf',
      mdev_uuid: 'fixture-mdev',
    } }] }] } },
  }));

  assert.equal(result.format, 'json');
  assert.equal(result.categories.vm, true);
  assert.equal(result.categories.controller, true);
  assert.equal(result.categories.nic, true);
  assert.equal(result.categories.mdevParent, true);
  assert.equal(result.categories.mdevInstance, true);
});

test('documents lexical multi-document YAML limits without treating it as schema-aware', () => {
  const result = inspectProvenanceDocument(`apiVersion: v1
kind: Config
---
machine:
  vmid: fixture-vm
  parent_pci_device: fixture-host-bdf
  mdev_uuid: fixture-mdev
  disk:
    device: fixture-disk
`);

  assert.equal(result.format, 'yaml-lexical');
  assert.equal(result.categories.vm, true);
  assert.equal(result.categories.mdevParent, true);
  assert.equal(result.categories.mdevInstance, true);
  assert.equal(result.categories.disk, false);
  assert.equal(result.schemaAware, false);
  assert.equal(result.documentBoundariesRecognized, false);
});

test('returns only sanitized cross-document category relations', () => {
  const result = compareProvenanceDocuments(
    JSON.stringify({ vm_id: 'fixture-vm', parent_pci_device: 'fixture-parent' }),
    'vmid: fixture-vm\nparent_pci_device: fixture-parent\n',
  );

  assert.equal(result.crossReference.vm, 'match');
  assert.equal(result.crossReference.mdevParent, 'match');
  assert.equal(result.crossReference.qga, 'absent');
  assert.deepEqual(Object.keys(result).sort(), ['crossReference', 'documents']);
});

test('does not mistake provider object layers for recognized provenance evidence', () => {
  const result = inspectProvenanceDocument(JSON.stringify({
    disk: [{ size: 'fixture-size' }],
    agent: { enabled: true },
    profile: { hostpci: { mdev: 'fixture-mdev' } },
  }));

  assert.equal(result.categories.disk, false);
  assert.equal(result.categories.qga, false);
  assert.equal(result.categories.mdevInstance, false);
});
