// Run in a fresh browser page or iframe using frame.evaluate(checkReportVisibility, plan).
// The caller supplies non-sensitive selectors and expected values from the approved source.
export async function checkReportVisibility(plan) {
  const visible = node => node.checkVisibility({visibilityProperty: true, opacityProperty: true})
    && node.getClientRects().length > 0;
  const single = selector => {
    const nodes = document.querySelectorAll(selector);
    if (nodes.length !== 1) throw new Error('Missing or ambiguous target: ' + selector);
    return nodes[0];
  };
  const settle = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  if (!Array.isArray(plan) || !plan.length) throw new Error('Missing report visibility plan');
  const controls = 'details > summary, button[aria-expanded], [role="button"][aria-expanded]';
  const planned = new Set(plan.map(entry => single(entry.toggle)));
  const inventory = () => {
    const actual = [...document.querySelectorAll(controls)];
    if (planned.size !== plan.length || actual.length !== planned.size ||
        actual.some(node => !planned.has(node))) throw new Error('Incomplete disclosure coverage');
  };
  inventory();
  // Keep this inside the exported function: frame.evaluate serializes only its body.
  const checkSpacing = (button, toggle) => {
    const heading = button.closest('summary,h1,h2,h3,h4,h5,h6,[role="heading"]') || button.parentElement;
    const links = heading.querySelectorAll('a.section-link, a.heading-permalink, a.section-permalink');
    // A chart switch without a title is a control, not a report subsection.
    if (!links.length && heading.matches('details.timeline-chart > summary')) return;
    if (links.length !== 1 || !visible(links[0])) throw new Error('Missing or ambiguous permalink: ' + toggle);
    const link = links[0];
    const range = document.createRange();
    range.selectNodeContents(heading);
    range.setEndBefore(link);
    const title = [...range.getClientRects()].filter(rect => rect.width > 0).at(-1);
    const anchor = link.getClientRects()[0];
    const style = getComputedStyle(link);
    const gap = title && anchor && (style.direction === 'rtl'
      ? title.left - anchor.right + Number.parseFloat(style.paddingRight)
      : anchor.left - title.right + Number.parseFloat(style.paddingLeft));
    if (!Number.isFinite(gap) || Math.abs(gap - 8) > 0.5 ||
        anchor.top >= title.bottom || anchor.bottom <= title.top) {
      throw new Error('Expected 8px permalink gap on final title line: ' + toggle + ' (got ' + gap + ')');
    }
  };
  if (document.fonts) await document.fonts.ready;
  const results = [];
  for (const {tab, toggle, content} of plan) {
    if (!content?.length || !toggle) throw new Error('Expected a subsection and source content');
    if (tab) {
      const control = single(tab);
      if (!visible(control)) throw new Error('Hidden tab: ' + tab);
      control.click();
      await settle();
      // Script-free HTML exports select their panel through a fragment link.
      const active = control.matches('a[href^="#"]')
        ? control.hash && control.hash === location.hash
        : control.getAttribute('aria-selected') === 'true';
      if (!active) throw new Error('Inactive tab: ' + tab);
    }
    const button = single(toggle);
    if (!visible(button)) throw new Error('Hidden control: ' + toggle);
    const expanded = () => button.matches('summary')
      ? button.parentElement.open : button.getAttribute('aria-expanded') === 'true';
    const inspect = () => content.map(({selector, count, text, href}) => {
      if (!Number.isInteger(count) || count < 1) throw new Error('Expected a positive source count');
      const nodes = [...document.querySelectorAll(selector)].filter(visible);
      const chrome = 'summary, h1, h2, h3, h4, h5, h6, [role="heading"], [aria-expanded]';
      if (nodes.some(n => n.closest(chrome) || n.querySelector(controls))) {
        throw new Error('Expected body content, not disclosure controls: ' + selector);
      }
      if (nodes.length !== count || (text && !nodes.some(n => n.innerText?.includes(text)))
          || (href && !nodes.some(n => n.getAttribute('href') === href))) {
        throw new Error('Visible content mismatch: ' + toggle + ' / ' + selector);
      }
      return nodes.length;
    });
    checkSpacing(button, toggle);
    if (!expanded()) { button.click(); await settle(); }
    if (!expanded()) throw new Error('Did not expand: ' + toggle);
    checkSpacing(button, toggle);
    const counts = inspect();
    button.click();
    await settle();
    checkSpacing(button, toggle);
    if (expanded() || content.some(({selector}) => [...document.querySelectorAll(selector)].some(visible))) {
      throw new Error('Did not collapse: ' + toggle);
    }
    button.click();
    await settle();
    if (!expanded()) throw new Error('Did not reopen: ' + toggle);
    checkSpacing(button, toggle);
    inspect();
    inventory();
    results.push({toggle, counts});
  }
  return results;
}
