import assert from 'node:assert/strict';
import test from 'node:test';

import { inspectQemuHostPci } from '../scripts/qemu_config_constraint_reader.mjs';

test('mapping-only hostpci leaves physical parent unobservable and mdev as profile type', () => {
  const result = inspectQemuHostPci('hostpci0: mapping=vgpu,mdev=nvidia-profile,pcie=1\n');
  assert.equal(result.parentPciObservable, false);
  assert.equal(result.mdevProfileTypePresent, true);
  assert.equal(result.runtimeMdevUuidObservable, false);
});
