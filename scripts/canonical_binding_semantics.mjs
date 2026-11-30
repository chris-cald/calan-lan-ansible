/**
 * Normalizes a caller-prevalidated, nonempty configuration literal only.
 * It does not validate PCI identity, provenance, ownership, or live state.
 */
export function normalizeLiteral(literal) {
  if (typeof literal !== 'string') {
    throw new TypeError('expected a prevalidated nonempty literal string');
  }

  const value = literal.trim();
  if (!value) {
    throw new TypeError('expected a prevalidated nonempty literal string');
  }

  const first = value[0];
  const last = value.at(-1);
  const startsQuoted = first === '"' || first === "'";
  const endsQuoted = last === '"' || last === "'";
  if (startsQuoted || endsQuoted) {
    if (!startsQuoted || !endsQuoted || first !== last || value.length < 3) {
      throw new TypeError('expected well-formed outer quoting');
    }
    const interior = value.slice(1, -1);
    if (!interior.trim()) {
      throw new TypeError('expected a prevalidated nonempty literal string');
    }
    if (/{{|}}|\$\{|`/.test(interior)) {
      throw new TypeError('expected a prevalidated literal, not an expression');
    }
    return interior;
  }

  if (/{{|}}|\$\{|`/.test(value)) {
    throw new TypeError('expected a prevalidated literal, not an expression');
  }
  return value;
}

/**
 * Equal only means two prevalidated literals normalize to the same text.
 * It is not validation of a PCI device or proof of provenance.
 */
export function comparePciLiteral(left, right) {
  return normalizeLiteral(left) === normalizeLiteral(right)
    ? 'equal-unvalidated-literals'
    : 'conflict';
}

/**
 * The TFVars mdev field is a profile type relation, never an instance-UUID relation.
 * A match is not validation of an active mdev or target provenance.
 */
export function relateMdevFields({ tfvarsProfileType, roleType }) {
  return normalizeLiteral(tfvarsProfileType) === normalizeLiteral(roleType)
    ? 'profile-type-match-unvalidated'
    : 'profile-type-conflict';
}
