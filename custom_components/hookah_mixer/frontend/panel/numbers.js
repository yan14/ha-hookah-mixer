// Shares and grams: plain calculations.

// Taking one tobacco out: the others keep their proportions and fill up to 100
export function dropShare(shares, index) {
  const rest = shares.filter((_, i) => i !== index), sum = rest.reduce((a, b) => a + b, 0);
  if (rest.length < 2 || sum <= 0) return null;
  const out = rest.map((x) => Math.round((x / sum) * 1000) / 10);
  const top = out.indexOf(Math.max(...out));
  out[top] = Math.round((out[top] + 100 - out.reduce((a, b) => a + b, 0)) * 10) / 10;
  return out;
}

// Changing one share moves the others by the same total, in proportion to their current shares; the sum stays
// exactly 100 (steps of 0.1, the rounding rest goes to the biggest of the others).
export function rebalanceShares(shares, index, value) {
  const n = shares.length;
  if (n < 2) return [100];
  const tenth = (x) => Math.round(x * 10);
  const v = Math.max(0, Math.min(1000, tenth(value)));
  const rest = 1000 - v;
  const others = shares.map((x, i) => (i === index ? 0 : Math.max(0, x)));
  const sum = others.reduce((a, b) => a + b, 0);
  const raw = shares.map((_, i) => (i === index ? v : sum > 0 ? (others[i] / sum) * rest : rest / (n - 1)));
  const out = raw.map((x) => Math.floor(x));
  let diff = 1000 - out.reduce((a, b) => a + b, 0);
  // largest remainder first
  const order = raw.map((_, i) => i).filter((i) => i !== index).sort((a, b) => (raw[b] - out[b]) - (raw[a] - out[a]) || a - b);
  for (let k = 0; diff > 0; k = (k + 1) % order.length) { out[order[k]] += 1; diff -= 1; }
  return out.map((x) => x / 10);
}

// Grams of one round: grams per piece of a head profile times the number of pieces (two identical pods = 24 g).
export function roundGrams(head, count) {
  if (!head) return 0;
  const n = Math.max(1, Math.min(10, Math.round(Number(count) || 1)));
  return Math.round(Number(head.grams) * n * 10) / 10;
}

// How many bowls or pods that is. An amount typed by hand is one bowl, whatever profile was chosen before.
export function bowlsOf(rounds) {
  return rounds.reduce((a, r) => a + (r.headId ? Number(r.count) || 1 : 1), 0);
}

// All rounds of a session added up, within what the server accepts (1 to 500 g).
export function sessionGrams(rounds) {
  const sum = rounds.reduce((a, r) => a + (Number(r.g) || 0), 0);
  return Math.max(1, Math.min(500, Math.round(sum * 10) / 10));
}
