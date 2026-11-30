const fields = {
  vm: new Set(['vmid', 'vmidentifier', 'virtualmachineid']),
  controller: new Set(['proxmoxnode', 'nodename', 'targetnode', 'pvenode']),
  disk: new Set(['disk', 'scsi0', 'virtio0', 'sata0', 'ide0']),
  nic: new Set(['macaddress', 'macaddr', 'networkinterface', 'net0']),
  qga: new Set(['qga', 'guestagent', 'qemuguestagent', 'qemuagent']),
  mdevParent: new Set(['mdevparent', 'parentpcidevice', 'parentpci', 'hostpcidevice']),
  mdevType: new Set(['mdevtype', 'vgpumdevtype']),
  mdevInstance: new Set(['mdevuuid', 'vgpumdevuuid', 'mediateddeviceuuid']),
  source: new Set(['sourcerevision', 'sourcecommit', 'sourcehash', 'sourcefingerprint', 'gitcommit', 'gitsha']),
};

function normalizeKey(key) {
  return String(key).toLowerCase().replace(/[^a-z0-9]/g, '');
}

function categoriesForKey(key) {
  const normalized = normalizeKey(key);
  return Object.entries(fields)
    .filter(([, aliases]) => aliases.has(normalized))
    .map(([category]) => category);
}

function addValue(values, category, value) {
  if (value === null || value === undefined || typeof value === 'object') return;
  const text = String(value).trim();
  if (text && text.length <= 512) values[category].add(text);
}

function inspectJson(value, values) {
  if (Array.isArray(value)) {
    for (const item of value) inspectJson(item, values);
    return;
  }
  if (!value || typeof value !== 'object') return;
  for (const [key, child] of Object.entries(value)) {
    for (const category of categoriesForKey(key)) addValue(values, category, child);
    inspectJson(child, values);
  }
}

function inspectYamlLexically(text, values) {
  for (const line of text.split(/\r?\n/)) {
    if (/^\s*#/.test(line)) continue;
    const match = line.match(/^\s*(?:-\s*)?([A-Za-z0-9_.-]+)\s*:\s*(.*?)\s*(?:#.*)?$/);
    if (!match) continue;
    for (const category of categoriesForKey(match[1])) {
      addValue(values, category, match[2].replace(/^['"]|['"]$/g, ''));
    }
  }
}

function inspectValues(text) {
  const values = Object.fromEntries(Object.keys(fields).map((key) => [key, new Set()]));
  let format = 'yaml-lexical';
  try {
    inspectJson(JSON.parse(text), values);
    format = 'json';
  } catch {
    inspectYamlLexically(text, values);
  }
  return {format, values};
}

function sanitizedDocument({format, values}) {
  return {
    format,
    schemaAware: false,
    documentBoundariesRecognized: false,
    categories: Object.fromEntries(Object.entries(values).map(([key, set]) => [key, set.size > 0])),
  };
}

function relation(left, right) {
  if (!left.size || !right.size) return 'absent';
  if (left.size !== 1 || right.size !== 1) return 'ambiguous';
  return [...left][0] === [...right][0] ? 'match' : 'mismatch';
}

/**
 * Identifies only whitelisted key/value categories. JSON is recursively
 * traversed; YAML is intentionally a non-schema-aware lexical scan. A true
 * category is neither provenance validation nor evidence of target identity.
 */
export function inspectProvenanceDocument(text) {
  return sanitizedDocument(inspectValues(text));
}

/**
 * Returns only category relation labels; raw parsed values never leave this module.
 */
export function compareProvenanceDocuments(leftText, rightText) {
  const left = inspectValues(leftText);
  const right = inspectValues(rightText);
  return {
    documents: [sanitizedDocument(left), sanitizedDocument(right)],
    crossReference: Object.fromEntries(Object.keys(fields).map((key) => [key, relation(left.values[key], right.values[key])])),
  };
}
