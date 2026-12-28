import { runId as validRunId } from "./researchRunId";
import { apiFetch } from "./browserTransport";
import { progressApiUrl } from "./apiClient";

/** AUTH-09 transport for history clients. Named restore requires a CSRF POST. */
export async function restoreResearchRun(runId: string): Promise<unknown> {
  if (!validRunId(runId))
    throw new Error("Некорректный ID исследования");
  const response = await apiFetch(progressApiUrl(`/runs/${runId}/restore`), {
    method: "POST",
    cache: "no-store",
  });
  if (!response.ok)
    throw Object.assign(
      new Error(`Восстановление недоступно (${response.status})`),
      { status: response.status },
    );
  return response.json();
}
