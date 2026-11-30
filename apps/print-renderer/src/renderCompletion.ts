/** Terminal refusal only after the renderer awaited owned-context/browser cleanup. */
import { createHash } from "node:crypto";
export function renderCompletion(
  requestId: string,
  rawRequest: Buffer,
  code: "render_content_overflow" | "export_too_large",
) {
  return {
    schema_version: "pgv.render_completion/1",
    request_id: requestId,
    payload_sha256: createHash("sha256").update(rawRequest).digest("hex"),
    stopped: true,
    outcome: "rejected",
    code,
  };
}
