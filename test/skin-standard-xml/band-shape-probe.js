// What the check reads off a rendered page. It never names a class of the hit
// element as the answer: the shell and the page both carry ui-pagetitle, and a
// shared class name tells nobody anything. The shell's root is the one DIV the
// page does not own, because the body also holds its own script and style.
const region = document.querySelector('.pg-root');
const shellRoot = Array.prototype.find.call(
  document.body.children, e => e.tagName === 'DIV' && e !== region);
const rectOf = (e) => {
  if (!e) return null;
  const r = e.getBoundingClientRect();
  return { t: Math.round(r.top), b: Math.round(r.bottom),
           l: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height) };
};
// Every one of the shell's own menubar controls, each answered at its own point.
const controls = [];
if (shellRoot) {
  const list = shellRoot.querySelectorAll('a.ui-button');
  for (let i = 0; i < list.length; i++) {
    const btn = list[i];
    const r = btn.getBoundingClientRect();
    const x = Math.round(r.left + r.width / 2);
    const y = Math.round(r.top + r.height / 2);
    const hit = document.elementFromPoint(x, y);
    controls.push({
      index: i,
      point: { x: x, y: y },
      hit: hit ? hit.tagName + (hit.id ? '#' + hit.id : '') : null,
      // Assertion 1: this control's own point returns it, or something inside it.
      answersItsOwnPoint: !!hit && (hit === btn || btn.contains(hit))
    });
  }
}
const out = {
  viewport: { w: window.innerWidth, h: window.innerHeight },
  regionPresent: !!region,
  shellPresent: !!shellRoot,
  shellRect: rectOf(shellRoot),
  regionRect: rectOf(region),
  controlCount: controls.length,
  controls: controls,
  unanswered: controls.filter(c => !c.answersItsOwnPoint).map(c => c.index)
};
// Assertion 3: the page's region has a height above zero.
out.regionHeight = region ? out.regionRect.h : null;
// Assertion 2: the page's region starts at or below the shell band's bottom.
out.regionBelowBand = !!(region && shellRoot) && out.regionRect.t >= out.shellRect.b;

// The declaration that won, not only the value it produced. A computed size
// alone cannot say whether the case's text size arrived, or whether a sheet
// swallowed it. Reading the winner names the fault instead of hiding it.
function specificity(sel) {
  let a = 0, b = 0, c = 0;
  const s = sel.replace(/\[[^\]]*\]/g, ' .attr ').replace(/::?[a-z-]+(\([^)]*\))?/g, ' .pc ');
  for (const tok of s.split(/\s+|>/)) {
    if (!tok) continue;
    if (tok.startsWith('#')) a += 1;
    else if (tok.startsWith('.') || tok.startsWith('[') || tok.startsWith(':')) b += 1;
    else if (tok !== '*' && tok !== ',') c += 1;
  }
  return [a, b, c];
}

const arms = {};
const matches = [];
let ruleCounter = 0;

function armOf(owner) {
  return owner && owner.getAttribute && owner.getAttribute('data-arm');
}

function walk(list, label, arm) {
  for (const rule of list) {
    if (rule.style === undefined && rule.cssRules) { walk(rule.cssRules, label, arm); continue; }
    if (!rule.style) continue;
    ruleCounter += 1;
    if (arm !== null) arms[arm].rules += 1;
    const value = rule.style.getPropertyValue('font-size');
    if (!value) continue;
    let hit = false;
    try { hit = document.body.matches(rule.selectorText); } catch (e) { hit = false; }
    if (!hit) continue;
    matches.push({
      selector: rule.selectorText,
      value: value,
      important: rule.style.getPropertyPriority('font-size') === 'important',
      specificity: specificity(rule.selectorText),
      order: ruleCounter,
      from: label
    });
  }
}

for (let i = 0; i < document.styleSheets.length; i++) {
  const sheet = document.styleSheets[i];
  const owner = sheet.ownerNode;
  const arm = armOf(owner);
  const label = arm ? 'arm:' + arm
    : sheet.href ? 'href:' + sheet.href.split('/').slice(-1)[0]
    : 'inline#' + i;
  if (arm) arms[arm] = { rules: 0, parsed: true };
  let rules = null;
  try { rules = sheet.cssRules; } catch (e) {
    rules = null;
    if (arm) { arms[arm].parsed = false; arms[arm].error = String(e); }
  }
  if (!rules) continue;
  walk(rules, label, arm);
}

let winner = null;
for (const r of matches) {
  if (!winner) { winner = r; continue; }
  if (r.important !== winner.important) { if (r.important) winner = r; continue; }
  const [ra, rb, rc] = r.specificity, [wa, wb, wc] = winner.specificity;
  if (ra !== wa) { if (ra > wa) winner = r; continue; }
  if (rb !== wb) { if (rb > wb) winner = r; continue; }
  if (rc > wc) { winner = r; continue; }
  if (rc === wc && r.order > winner.order) winner = r;
}

out.bodyFontSize = getComputedStyle(document.body).fontSize;
out.cascade = { winner: winner, matches: matches, arms: arms };
return out;
