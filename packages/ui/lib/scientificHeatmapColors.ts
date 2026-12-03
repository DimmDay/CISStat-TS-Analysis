/** Shared source/print color policies. Domain/values are facts, not inferred. */
export function sourceHeatmapColor(value: number | null | undefined, policy: string): string {
  if (value == null || !Number.isFinite(value)) return "#E5E7EB";
  if (policy === "missing-share/1") {
    const t = Math.max(0, Math.min(1, value));
    return `rgb(${[37,99,235].map((c,i) => Math.round(c + ([239,68,68][i]-c)*t)).join(",")})`;
  }
  if (policy === "feature-correlation/1") {
    const t = Math.max(-1, Math.min(1, value));
    return t >= 0 ? `rgba(37,99,235,${.2+.7*Math.abs(t)})` : `rgba(220,38,38,${.2+.7*Math.abs(t)})`;
  }
  throw new Error("unknown source heatmap color policy");
}
