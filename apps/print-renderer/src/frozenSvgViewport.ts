/** Recorded SVG viewport only: resolve responsive CSS against frozen pixels.
 * No viewBox guessing, fit-to-page scale, XML rewrite or hidden overflow.
 */
export function frozenSvgViewport(xml: string): { width: number; height: number } | null {
  const root = /^\s*(?:<\?xml[^>]*>\s*)?<svg(?=\s|>)(?:[^>"']|"[^"]*"|'[^']*')*>/.exec(xml);
  if (!root) return null;
  const attributes = new Map<string, string>();
  for (const match of root[0].matchAll(/\s([\w:.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)) {
    attributes.set(match[1], match[2] ?? match[3]);
  }
  const pixels = (value: string | undefined): number | null => {
    const text = value?.trim() ?? "";
    if (!/^(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?(?:px)?$/i.test(text)) return null;
    const result = Number(text.replace(/px$/i, ""));
    return Number.isFinite(result) && result > 0 ? result : null;
  };
  const width = pixels(attributes.get("width")), height = pixels(attributes.get("height"));
  return width !== null && height !== null ? { width, height } : null;
}
