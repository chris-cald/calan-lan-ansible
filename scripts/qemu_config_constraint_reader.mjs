function isFullPci(value) {
  return /^[0-9a-f]{1,4}:[0-9a-f]{1,2}:[0-9a-f]{1,2}\.[0-7]$/i.test(value);
}

/**
 * Reads only configuration-visible hostpci facts. `mdev=` is a Proxmox profile
 * type, never an mdev instance UUID or an inferred physical-parent binding.
 */
export function inspectQemuHostPci(config) {
  if (typeof config !== 'string') throw new TypeError('expected QEMU config text');
  const line = config.split(/\r?\n/).find(value => /^hostpci\d+:/.test(value));
  if (!line) return { parentPciObservable: false, mdevProfileTypePresent: false, runtimeMdevUuidObservable: false };
  const fields = line.slice(line.indexOf(':') + 1).trim().split(',').filter(Boolean);
  const first = fields[0] ?? '';
  return {
    parentPciObservable: isFullPci(first),
    mdevProfileTypePresent: fields.some(field => field.startsWith('mdev=') && field.length > 'mdev='.length),
    runtimeMdevUuidObservable: false,
  };
}
