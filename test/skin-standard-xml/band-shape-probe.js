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
return out;
