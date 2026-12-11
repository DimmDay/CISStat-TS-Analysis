/** @jest-environment node */
import { proxyRequest } from "./firstPartyProxy";

test.each(["diagnostics", "lifecycle", "access-preview", "access-context"])(
  "ADMIN %s POST traverses both fixed first-party proxies with CSRF; GET is not allowed",
  async (operation) => {
    for (const origin of [
      "https://standalone.example",
      "https://embedded.example",
    ]) {
      const upstream = jest
        .fn()
        .mockResolvedValue(
          new Response("{}", {
            headers: { "content-type": "application/json" },
          }),
        );
      const config = { origin, apiUrl: "https://api.example" };
      const response = await proxyRequest(
        new Request(origin + "/api/v1/admin/resources/" + operation + "", {
          method: "POST",
          body: JSON.stringify({ self: true }),
          headers: {
            origin,
            "sec-fetch-site": "same-origin",
            cookie: "__Host-cisstat_csrf=proof; __Host-cisstat_auth=session",
            "x-csrf-token": "proof",
          },
        }),
        config,
        upstream,
      );
      expect(response.status).toBe(200);
      expect(String(upstream.mock.calls[0][0])).toBe(
        "https://api.example/v1/admin/resources/" + operation + "",
      );
      const get = await proxyRequest(
        new Request(origin + "/api/v1/admin/resources/" + operation + ""),
        config,
        upstream,
      );
      expect(get.status).toBe(405);
      expect(upstream).toHaveBeenCalledTimes(1);
    }
  },
);
