/** Safe URL segment for current and legacy server-owned research IDs.
 * Ownership is always checked by the server, independently of this syntax.
 */
export const runId = (x: unknown): x is string =>
  typeof x === "string" && /^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/.test(x);
