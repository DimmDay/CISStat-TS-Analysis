import { render, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import { PrintDocumentsPanel } from "../../packages/ui/components/PrintDocumentsPanel";
import { listPrintDocuments } from "../../packages/ui/lib/passportDocuments";
import { getJob } from "../../packages/ui/lib/documentation";
jest.mock("../../packages/ui/lib/passportDocuments", () => ({
  listPrintDocuments: jest.fn(),
  requestPrintRendition: jest.fn(),
  passportDocumentErrorText: () => "request unavailable",
}));
jest.mock("../../packages/ui/lib/documentation", () => ({
  getJob: jest.fn(),
  renditionContentUrl: (id: string) => "/content/" + id,
}));
const list = listPrintDocuments as jest.Mock,
  poll = getJob as jest.Mock;
const job = (
  state: string,
  code: string | null = null,
  execution_state = state,
) => ({
  job_id: "job-one",
  run_id: "RUN-one",
  state,
  error_code: code,
  execution_state,
  rendition: null,
});
function response(j: unknown, ready = false) {
  return {
    ok: true,
    status: 200,
    data: {
      documents: [
        {
          document_id: "doc-one",
          run_id: "RUN-one",
          print_kind: "V01",
          family: "visuals",
          created_at: null,
          revisions: [
            {
              print_revision_id: "rev-one",
              version_no: 1,
              profile_id: "figure-landscape",
              basis_kind: "visual_print_snapshot",
              created_at: null,
              basis_artifact_ids: [],
              latest_job: j,
              renditions: ready
                ? [
                    {
                      rendition_id: "png-one",
                      format: "png",
                      state: "ready",
                      size_bytes: 1234,
                      content_sha256: "a".repeat(64),
                    },
                  ]
                : [],
            },
          ],
        },
      ],
    },
  };
}
beforeEach(() => jest.resetAllMocks());
test("navigation hydrates the producer queued job and polls to its real ready PNG", async () => {
  list
    .mockResolvedValueOnce(response(job("queued")))
    .mockResolvedValue(response(job("ready"), true));
  poll.mockResolvedValue({ ok: true, data: { job: job("ready") } });
  render(<PrintDocumentsPanel runId="RUN-one" family="visuals" />);
  expect(await screen.findByText("В очереди…")).toBeInTheDocument();
  await waitFor(() => expect(poll).toHaveBeenCalledWith("job-one"));
  expect(await screen.findByTestId("pgv15-download-main")).toHaveAttribute(
    "href",
    "/content/png-one",
  );
});
test("terminal overflow is visible immediately after opening documents", async () => {
  list.mockResolvedValue(response(job("failed", "render_content_overflow")));
  render(<PrintDocumentsPanel runId="RUN-one" family="visuals" />);
  expect(await screen.findByText(/График не помещается/)).toBeInTheDocument();
  expect(poll).not.toHaveBeenCalled();
});
test("unknown remote stop remains visible and is never presented as a finished file", async () => {
  list.mockResolvedValue(response(job("rendering", null, "uncertain")));
  render(<PrintDocumentsPanel runId="RUN-one" family="visuals" />);
  expect(
    await screen.findByText(/Остановка исполнителя не подтверждена/),
  ).toBeInTheDocument();
  expect(screen.queryByTestId("pgv15-download-main")).not.toBeInTheDocument();
  expect(poll).not.toHaveBeenCalled();
});
