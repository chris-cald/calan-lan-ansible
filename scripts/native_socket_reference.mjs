import crypto from 'node:crypto';
import fs from 'node:fs';

function endpointType(stat) {
  if (stat.isSocket()) return 'socket';
  if (stat.isSymbolicLink()) return 'symlink';
  if (stat.isFile()) return 'regular';
  if (stat.isDirectory()) return 'directory';
  return 'other';
}

/**
 * Resolves every link with Node's native realpath implementation, then reports
 * metadata only. It never connects to the endpoint or reads key material.
 */
export function resolveOwnedUnixSocketReference({ reference, uid }) {
  if (typeof reference !== 'string' || typeof uid !== 'number') {
    throw new TypeError('expected a reference and numeric uid');
  }
  const declared = fs.lstatSync(reference);
  const canonical = fs.realpathSync.native(reference);
  const endpoint = fs.lstatSync(canonical);
  return {
    declaredType: endpointType(declared),
    endpointType: endpointType(endpoint),
    endpointCurrentUser: endpoint.uid === uid,
    endpointDev: String(endpoint.dev),
    endpointInode: String(endpoint.ino),
    canonicalPathSha256: crypto.createHash('sha256').update(canonical).digest('hex'),
  };
}
