import assert from 'node:assert/strict';
import test from 'node:test';

import { comparePciLiteral, relateMdevFields } from '../scripts/canonical_binding_semantics.mjs';

test('compares only prevalidated PCI literals without treating equality as provenance', () => {
  assert.equal(comparePciLiteral('"0000:01:00.0"', '0000:01:00.0'), 'equal-unvalidated-literals');
  assert.equal(comparePciLiteral('"0000:01:00.0 "', '0000:01:00.0'), 'conflict');
  assert.equal(comparePciLiteral("'0000:01:00.0'", '0000:02:00.0'), 'conflict');
  assert.throws(() => comparePciLiteral('', '0000:01:00.0'), /prevalidated nonempty literal/);
  assert.throws(() => comparePciLiteral('"0000:01:00.0', '0000:01:00.0'), /well-formed outer quoting/);
});

test('maps only prevalidated TFVars profile type to role type, not role instance UUID', () => {
  assert.equal(relateMdevFields({
    tfvarsProfileType: 'nvidia-123',
    roleType: 'nvidia-123',
    roleInstanceUuid: '00000000-0000-0000-0000-000000000001',
  }), 'profile-type-match-unvalidated');
});
