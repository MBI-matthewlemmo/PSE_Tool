/** Display helpers never change decimal strings used in API requests. */
export function escapeText(value) {
  return String(value ?? '').replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
}

export function statusTone(status) {
  const key = String(status ?? '').toLowerCase();
  if (['accepted', 'resolved', 'ready', 'applied', 'active', 'verified'].includes(key)) return 'success';
  if (['blocking', 'changes_requested', 'rejected', 'error', 'failed'].includes(key)) return 'danger';
  if (['pending', 'submitted', 'recommendation', 'staged', 'unverified'].includes(key)) return 'warning';
  return 'neutral';
}

export function formatCurrency(value) {
  if (value == null || value === '' || !Number.isFinite(Number(value))) return '—';
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 2 }).format(Number(value));
}

export function formatQuantity(value) {
  if (value == null || value === '' || !Number.isFinite(Number(value))) return '—';
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 10 }).format(Number(value));
}

export const routes = ['overview', 'quantities', 'items', 'estimate', 'recommendations', 'imports', 'review', 'sources', 'releases'];
export function canReview(role) { return ['reviewer', 'administrator', 'admin'].includes(String(role ?? '').toLowerCase()); }
export function sourceAuthority(source) { return source?.verified === true ? 'verified' : 'unverified'; }
export function costPayload(values, existing) {
  const result = { label: values.label, name: values.label, category: values.category, discipline: values.discipline, method: values.method, basis_note: values.basis_note };
  if (values.method === 'percentage') Object.assign(result, { rate: values.rate, base: values.base, basis: values.basis, inclusive: values.basis === 'inclusive' });
  else result.amount = values.amount;
  if (existing?.revision) result.expected_revision = existing.revision;
  return result;
}
function decimalDifference(incoming, previous) {
  const parse = value => {
    const match = /^([+-]?)(\d+)(?:\.(\d*))?$/.exec(String(value));
    if (!match || match[2].length + (match[3]?.length || 0) > 400) return null;
    return { coefficient: BigInt(`${match[1]}${match[2]}${match[3] || ''}`), scale: (match[3] || '').length };
  };
  const next = parse(incoming); const old = parse(previous); if (!next || !old) return null;
  const scale = Math.max(next.scale, old.scale);
  const coefficient = next.coefficient * (10n ** BigInt(scale - next.scale)) - old.coefficient * (10n ** BigInt(scale - old.scale));
  const sign = coefficient < 0n ? '-' : ''; const digits = String(coefficient < 0n ? -coefficient : coefficient).padStart(scale + 1, '0');
  return scale ? `${sign}${digits.slice(0, -scale)}.${digits.slice(-scale)}`.replace(/0+$/, '').replace(/\.$/, '') : `${sign}${digits}`;
}
export function importDeltas(records, quantities, items) {
  const matches = importMatches(records, quantities, items);
  const incomingIds = new Set(records.map(record => record.source_id));
  const result = records.map(record => {
    const quantity = quantities.find(q => q.id === matches[record.source_id]);
    const incompatible = quantities.some(q => q.source_id === record.source_id);
    return { source_id: record.source_id, item_code: record.item_code, unit: record.unit, label: quantity?.label || record.description || record.item_code, quantity_id: quantity?.id || null, previous: quantity?.calculated_quantity ?? null, incoming: record.quantity, delta: quantity ? decimalDifference(record.quantity, quantity.calculated_quantity) : null, status: quantity ? 'matched' : incompatible || record.source_id?.startsWith('row:') ? 'unmatched' : 'new', design_revision: quantity?.design_revision };
  });
  for (const quantity of quantities) {
    if (!quantity.source_id || incomingIds.has(quantity.source_id) || !(quantity.source_import_id || quantity.import_id) || quantity.active === false || quantity.active === 0) continue;
    result.push({ source_id: quantity.source_id, item_code: items.find(i => i.id === quantity.item_id)?.item_code, unit: quantity.unit, label: quantity.label, quantity_id: quantity.id, previous: quantity.calculated_quantity, incoming: null, delta: null, status: 'preserved', design_revision: quantity.design_revision });
  }
  return result;
}
export function importMatches(records, quantities, items) {
  const matches = {};
  for (const record of records) {
    if (!record.source_id || record.source_id.startsWith('row:')) continue;
    const candidates = quantities.filter(q => q.active !== false && q.active !== 0 && !q.synthetic_source_id && q.source_id === record.source_id && q.unit === record.unit && items.find(i => i.id === q.item_id)?.item_code === record.item_code);
    if (candidates.length === 1) matches[record.source_id] = candidates[0].id;
  }
  return matches;
}
export function routeFromHash(hash) {
  const route = String(hash ?? '').replace(/^#\/?/, '').split('?')[0];
  return routes.includes(route) ? route : 'overview';
}

export function quantityFields(method) {
  const fields = {
    manual: [{ key: 'quantity', label: 'Measured quantity' }],
    count: [{ key: 'count', label: 'Number of units (whole number)' }],
    length: [{ key: 'length', label: 'Length' }],
    area: [{ key: 'length', label: 'Length' }, { key: 'width', label: 'Width' }],
    volume: [{ key: 'length', label: 'Length' }, { key: 'width', label: 'Width' }, { key: 'depth', label: 'Depth' }],
    asphalt_tonnage: [{ key: 'length', label: 'Length' }, { key: 'width', label: 'Width' }, { key: 'thickness', label: 'Thickness' }, { key: 'density_lb_ft3', label: 'Density (lb/ft³)' }],
  };
  return fields[method] ?? fields.manual;
}

export function reviewPrerequisite(kind, subjectId, detail) {
  if (kind === 'item') {
    const quantities = (detail.quantities ?? []).filter(q => q.item_id === subjectId && q.active !== false && q.active !== 0);
    if (!quantities.length) return 'Add quantity evidence before item review.';
    if (quantities.some(q => q.review_status !== 'accepted')) return 'Accept all current quantity evidence before item review.';
    if ((detail.findings ?? []).some(f => f.item_id === subjectId && f.status !== 'resolved')) return 'Resolve current item findings before item review.';
  }
  if (kind === 'discipline') {
    const items = (detail.items ?? []).filter(item => item.discipline === subjectId);
    const costs = (detail.cost_components ?? []).filter(cost => cost.discipline === subjectId);
    if (!items.length && !costs.length || items.some(item => item.review_status !== 'accepted')) return 'Accept all pay items in this discipline first.';
    if (costs.some(cost => cost.review_status !== 'accepted')) return 'Accept the cost components in this discipline first.';
  }
  return '';
}
