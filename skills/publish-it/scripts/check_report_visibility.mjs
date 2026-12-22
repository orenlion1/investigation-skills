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
  const results = [];
  for (const {tab, toggle, content} of plan) {
    if (!content?.length || !toggle) throw new Error('Expected a subsection and source content');
    if (tab) {
      const control = single(tab);
      if (!visible(control)) throw new Error('Hidden tab: ' + tab);
      control.click();
      await settle();
      if (control.getAttribute('aria-selected') !== 'true') throw new Error('Inactive tab: ' + tab);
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
    if (!expanded()) { button.click(); await settle(); }
    if (!expanded()) throw new Error('Did not expand: ' + toggle);
    const counts = inspect();
    button.click();
    await settle();
    if (expanded() || content.some(({selector}) => [...document.querySelectorAll(selector)].some(visible))) {
      throw new Error('Did not collapse: ' + toggle);
    }
    button.click();
    await settle();
    if (!expanded()) throw new Error('Did not reopen: ' + toggle);
    inspect();
    inventory();
    results.push({toggle, counts});
  }
  return results;
}
