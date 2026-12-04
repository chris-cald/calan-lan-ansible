import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import net from 'node:net';
import test from 'node:test';

import { resolveOwnedUnixSocketReference } from '../scripts/native_socket_reference.mjs';

test('follows every link in a synthetic two-link Unix-socket reference', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'native-socket-reference-'));
  const socket = join(dir, 'socket');
  const linkB = join(dir, 'link-b');
  const linkA = join(dir, 'link-a');
  const server = net.createServer();
  try {
    await new Promise((resolve, reject) => {
      server.once('error', reject);
      server.listen(socket, resolve);
    });
    symlinkSync(socket, linkB);
    symlinkSync(linkB, linkA);

    const resolved = resolveOwnedUnixSocketReference({ reference: linkA, uid: process.getuid() });
    assert.equal(resolved.declaredType, 'symlink');
    assert.equal(resolved.endpointType, 'socket');
    assert.equal(resolved.endpointCurrentUser, true);
    assert.match(resolved.canonicalPathSha256, /^[a-f0-9]{64}$/);
  } finally {
    await new Promise(resolve => server.close(resolve));
    rmSync(dir, { recursive: true, force: true });
  }
});
