import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { PersonalAccountRuns } from "./PersonalAccountRuns";
import * as runs from "../lib/personalAccountRuns";
import { restoreResearchRun } from "../lib/researchOwnership";
import fixture from "../../../tests/fixtures/pa03/mono.json";
jest.mock("../lib/personalAccountRuns", () => ({
  ...jest.requireActual("../lib/personalAccountRuns"),
  personalAccountRuns: jest.fn(),
  researchWorkspaceCommand: jest.fn(),
  workingRun: jest.fn(),
  resumePersonalRun: jest.fn(),
  navigateResearch: jest.fn(),
  readRunHistory: jest.fn(),
}));
jest.mock("../lib/researchOwnership", () => ({
  restoreResearchRun: jest.fn(),
}));
const read = runs.personalAccountRuns as jest.Mock,
  current = runs.workingRun as jest.Mock,
  restore = restoreResearchRun as jest.Mock;
const row = (changes: any = {}) => ({
  run_id: "RUN-00000001",
  dataset_name: "saved.csv",
  target_column: "value",
  status: "paused",
  author: "psx-safe",
  created_at: "2026-12-24T09:00:00Z",
  last_active_at: "2026-12-24T09:01:00Z",
  working_data: "raw_available",
  availability: [
    { action: "open", state: "unknown", reasons: ["session_pointer_unknown"] },
    {
      action: "resume",
      state: "unknown",
      reasons: ["session_pointer_unknown"],
    },
    { action: "restore", state: "allowed", reasons: [] },
    { action: "view", state: "allowed", reasons: [] },
  ],
  ...changes,
});
const page = (rows = [row()], changes: any = {}) => ({
  schema_version: "personal_account.runs/1",
  account_id: fixture.session.account_id,
  tenant_id: fixture.overview.context.tenant_id,
  history_mode: "saved_history",
  filters: { status: null },
  rows,
  next_cursor: null,
  observed_at: "2026-12-24T09:01:00Z",
  server_now: "2026-12-24T09:01:00Z",
  ...changes,
});
const mount = () =>
  render(
    <PersonalAccountRuns
      session={fixture.session as any}
      snapshot={fixture.overview as any}
    />,
  );
beforeEach(() => {
  jest.clearAllMocks();
  read.mockReset();
  (runs.researchWorkspaceCommand as jest.Mock).mockReset();
  read.mockResolvedValue(page());
  current.mockResolvedValue({
    run_id: null,
    has_dataset: false,
    last_active_stage: null,
  });
  restore.mockResolvedValue({
    run_id: "RUN-00000001",
    status: "active",
    mode: "raw",
    last_active_stage: "validation",
  });
});
test("list is read only; durable fields and explicit raw confirmation", async () => {
  mount();
  await screen.findByText("saved.csv");
  expect(restore).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole("button", { name: "Восстановить из исходного файла" }),
  );
  await screen.findByRole("button", { name: "Подтвердить восстановление" });
  expect(restore).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole("button", { name: "Подтвердить восстановление" }),
  );
  await screen.findByText(/Восстановлен исходный файл и история/);
  expect(restore).toHaveBeenCalledTimes(1);
  expect(runs.resumePersonalRun).not.toHaveBeenCalled();
  expect(runs.navigateResearch).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole("button", { name: "Перейти к исследованию" }),
  );
  expect(runs.navigateResearch).toHaveBeenCalledWith(
    "validation",
    expect.any(Array),
  );
});
test("filter resets pagination and requests first 20 rows; next page replaces rows", async () => {
  read
    .mockResolvedValueOnce(page([row()], { next_cursor: "cursor-a" }))
    .mockResolvedValueOnce(page([row({ dataset_name: "page2.csv" })]))
    .mockResolvedValueOnce(page([], { filters: { status: "completed" } }));
  mount();
  await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button", { name: "Следующая страница" }));
  await screen.findByText("page2.csv");
  expect(screen.queryByText("saved.csv")).not.toBeInTheDocument();
  expect(read.mock.calls[1][1]).toMatchObject({
    cursor: "cursor-a",
    limit: 20,
  });
  fireEvent.change(screen.getByLabelText("Статус исследования"), {
    target: { value: "completed" },
  });
  await screen.findByText("Исследований не найдено.");
  expect(read.mock.calls[2][1]).toMatchObject({
    status: "completed",
    cursor: null,
    limit: 20,
  });
});
test("completed has history only and missing source explains re-upload", async () => {
  read.mockResolvedValue(
    page([
      row({
        status: "completed",
        working_data: "source_missing",
        availability: [
          {
            action: "restore",
            state: "blocked",
            reasons: ["run_completed", "source_missing"],
          },
          { action: "view", state: "allowed", reasons: [] },
        ],
      }),
    ]),
  );
  (runs.readRunHistory as jest.Mock).mockResolvedValue({
    run_id: "RUN-00000001",
    status: "completed",
    events_total: 1,
    events: [
      { type: "run_completed", stage: "eda", ts: "2026-12-24T09:00:00Z" },
    ],
    checkpoints: [],
    context_id: "ctx-safe",
    data_revision: 0,
  });
  mount();
  await screen.findByText("saved.csv");
  expect(
    screen.queryByRole("button", { name: "Восстановить из исходного файла" }),
  ).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Только просмотр" }));
  await screen.findByText(/run_completed/);
  expect(restore).not.toHaveBeenCalled();
});
test("current paused uses one resume without raw restore", async () => {
  read.mockResolvedValue(
    page([
      row({
        working_data: "session_pointer",
        availability: [
          { action: "resume", state: "allowed", reasons: [] },
          { action: "view", state: "allowed", reasons: [] },
        ],
      }),
    ]),
  );
  current.mockResolvedValue({
    run_id: "RUN-00000001",
    has_dataset: true,
    last_active_stage: "eda",
  });
  (runs.resumePersonalRun as jest.Mock).mockResolvedValue({
    run_id: "RUN-00000001",
    status: "active",
  });
  mount();
  await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button", { name: "Продолжить" }));
  await screen.findByRole("button", { name: "Перейти к исследованию" });
  expect(runs.resumePersonalRun).toHaveBeenCalledTimes(1);
  expect(restore).not.toHaveBeenCalled();
});
test("different run warning and double submit locked", async () => {
  current.mockResolvedValue({
    run_id: "RUN-00000002",
    has_dataset: true,
    last_active_stage: "eda",
  });
  let resolve: any;
  restore.mockReturnValue(new Promise((r) => (resolve = r)));
  mount();
  await screen.findByText("saved.csv");
  fireEvent.click(
    screen.getByRole("button", { name: "Восстановить из исходного файла" }),
  );
  await screen.findByText(/Сейчас открыто другое исследование/);
  const confirm = screen.getByRole("button", {
    name: "Подтвердить восстановление",
  });
  fireEvent.click(confirm);
  fireEvent.click(confirm);
  expect(restore).toHaveBeenCalledTimes(1);
  resolve({
    run_id: "RUN-00000001",
    status: "active",
    mode: "raw",
    last_active_stage: "upload",
  });
  await screen.findByRole("button", { name: "Перейти к исследованию" });
});
test("uncertain POST has no blind retry; explicit reconciliation rereads state", async () => {
  restore.mockRejectedValue(new TypeError("network"));
  mount();
  await screen.findByText("saved.csv");
  fireEvent.click(
    screen.getByRole("button", { name: "Восстановить из исходного файла" }),
  );
  await screen.findByRole("button", { name: "Подтвердить восстановление" });
  fireEvent.click(
    screen.getByRole("button", { name: "Подтвердить восстановление" }),
  );
  await screen.findByText(/Исход команды неизвестен/);
  expect(restore).toHaveBeenCalledTimes(1);
  current.mockResolvedValue({
    run_id: "RUN-00000001",
    has_dataset: true,
    last_active_stage: "upload",
  });
  (runs.readRunHistory as jest.Mock).mockResolvedValue({ status: "active" });
  fireEvent.click(screen.getByRole("button", { name: "Проверить состояние" }));
  await screen.findByRole("button", { name: "Перейти к исследованию" });
  expect(restore).toHaveBeenCalledTimes(1);
});
test("late list after unmount never renders old account data", async () => {
  let resolve: any;
  read.mockReturnValue(new Promise((r) => (resolve = r)));
  const view = mount();
  view.unmount();
  resolve(page());
  await Promise.resolve();
  expect(screen.queryByText("saved.csv")).not.toBeInTheDocument();
});

test("legacy server-owned IDs keep both initial buttons enabled", async () => {
  read.mockResolvedValue(page([row({run_id: "pa01-legacy-account-run"})]));
  mount();
  await screen.findByText("saved.csv");
  expect(screen.getByRole("button", {name: "Восстановить из исходного файла"})).toBeEnabled();
  expect(screen.getByRole("button", {name: "Только просмотр"})).toBeEnabled();
});

test("long list opens a visible focused confirmation and cancellation unlocks rows", async () => {
  read.mockResolvedValue(page(Array.from({length: 15}, (_, i) => row({run_id: `RUN-${String(i).padStart(8, "0")}`}))));
  mount();
  await screen.findAllByText("saved.csv");
  fireEvent.click(screen.getAllByRole("button", {name: "Восстановить из исходного файла"})[0]);
  const dialog = await screen.findByRole("dialog", {name: "Подтверждение восстановления"});
  expect(dialog).toContainElement(document.activeElement as HTMLElement);
  fireEvent.click(screen.getByRole("button", {name: "Отмена"}));
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getAllByRole("button", {name: "Только просмотр"})[14]).toBeEnabled();
});

test("delete is explicit, confirmed, refreshes the list and never restores", async () => {
  (runs.researchWorkspaceCommand as jest.Mock).mockResolvedValue({run_id: "RUN-00000001", deleted: true});
  mount();
  await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button", {name: "Удалить исследование"}));
  await screen.findByRole("dialog", {name: "Удаление исследования"});
  expect(runs.researchWorkspaceCommand).not.toHaveBeenCalled();
  read.mockResolvedValue(page([]));
  fireEvent.click(screen.getByRole("button", {name: "Подтвердить удаление"}));
  await screen.findByText("Исследований не найдено.");
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledWith("RUN-00000001", "delete");
  expect(restore).not.toHaveBeenCalled();
});

test("continue saved work is distinct from raw restore and keeps the returned revision", async () => {
  (runs.researchWorkspaceCommand as jest.Mock).mockResolvedValue({run_id: "RUN-00000001", status: "active", mode: "workspace", data_revision: 7, last_active_stage: "modeling"});
  mount();
  await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button", {name: "Продолжить исследование"}));
  await screen.findByRole("button", {name: "Подтвердить продолжение"});
  fireEvent.click(screen.getByRole("button", {name: "Подтвердить продолжение"}));
  await screen.findByRole("button", {name: "Перейти к исследованию"});
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledWith("RUN-00000001", "continue");
  expect(restore).not.toHaveBeenCalled();
  expect(runs.resumePersonalRun).not.toHaveBeenCalled();
});

test("deleting 23 account runs crosses the 20-row page boundary and reaches empty", async () => {
  let remaining = Array.from({length:23},(_,i)=>row({run_id:`legacy-page-${i}`}));
  read.mockImplementation(async () => page(remaining.slice(0,20),{next_cursor:remaining.length>20?"next-page":null}));
  (runs.researchWorkspaceCommand as jest.Mock).mockImplementation(async (id,kind) => {
    expect(kind).toBe("delete");remaining=remaining.filter(r=>r.run_id!==id);
    return {run_id:id,deleted:true,quota_refunded:false};
  });
  mount();
  for(let n=23;n>0;n--){
    await waitFor(()=>expect(screen.getAllByRole("button",{name:"Удалить исследование"})).toHaveLength(Math.min(n,20)));
    const deleting = remaining[0].run_id;
    await screen.findByText(deleting);
    await waitFor(()=>expect(screen.getAllByRole("button",{name:"Удалить исследование"})[0]).toBeEnabled());
    fireEvent.click(screen.getAllByRole("button",{name:"Удалить исследование"})[0]);
    await screen.findByRole("dialog",{name:"Удаление исследования"});
    fireEvent.click(screen.getByRole("button",{name:"Подтвердить удаление"}));
    await waitFor(()=>expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(24-n));
    await screen.findByText("Исследование удалено. Список обновлён.");
    fireEvent.click(screen.getByRole("button",{name:"Закрыть"}));
    if (remaining.length) await screen.findByText(remaining[0].run_id);
  }
  await screen.findByText("Исследований не найдено.");
},30000);

test("a rejected delete stays in its visible confirmation with the server reason", async () => {
  read.mockResolvedValue(page(Array.from({length:20},(_,i)=>row({run_id:`legacy-blocked-${i}`}))));
  const message="Есть выполняющиеся или неподтверждённые задания.";
  (runs.researchWorkspaceCommand as jest.Mock).mockRejectedValueOnce(Object.assign(new Error(message),{status:409}));
  mount();await screen.findAllByText("saved.csv");
  fireEvent.click(screen.getAllByRole("button",{name:"Удалить исследование"})[19]);
  fireEvent.click(await screen.findByRole("button",{name:"Подтвердить удаление"}));
  const alert=await screen.findByRole("alert");
  const dialog=screen.getByRole("dialog",{name:"Удаление исследования"});
  expect(dialog).toContainElement(alert);
  expect(alert).toHaveTextContent(message);
  expect(screen.getAllByText("saved.csv")).toHaveLength(20);
});

test("deletion is independent of the current dataset probe", async () => {
  current.mockRejectedValueOnce(new Error("unavailable working pointer"));
  (runs.researchWorkspaceCommand as jest.Mock).mockResolvedValueOnce({run_id:"RUN-00000001",deleted:true});
  mount();await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button",{name:"Удалить исследование"}));
  await screen.findByRole("dialog",{name:"Удаление исследования"});
  expect(current).not.toHaveBeenCalled();
  read.mockResolvedValue(page([]));
  fireEvent.click(screen.getByRole("button",{name:"Подтвердить удаление"}));
  await screen.findByText("Исследований не найдено.");
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(1);
});
test("unknown delete outcome keeps the reason visible and blocks replay until reconciliation", async () => {
  (runs.researchWorkspaceCommand as jest.Mock).mockRejectedValueOnce(new Error("network lost"));
  mount();await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button",{name:"Удалить исследование"}));
  fireEvent.click(await screen.findByRole("button",{name:"Подтвердить удаление"}));
  await screen.findByRole("alert");
  expect(screen.getByRole("dialog",{name:"Удаление исследования"})).toContainElement(screen.getByRole("alert"));
  expect(screen.getByRole("button",{name:"Подтвердить удаление"})).toBeDisabled();
  fireEvent.click(screen.getByRole("button",{name:"Подтвердить удаление"}));
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(1);
  read.mockResolvedValue(page([]));
  fireEvent.click(screen.getByRole("button",{name:"Проверить состояние"}));
  await screen.findByText("Исследований не найдено.");
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(1);
});

test("accepted deletion stays visible until its fresh list has arrived", async () => {
  let finish!: (value: any) => void;
  read.mockResolvedValueOnce(page()).mockImplementationOnce(() => new Promise(r => finish=r));
  (runs.researchWorkspaceCommand as jest.Mock).mockResolvedValueOnce({run_id:"RUN-00000001",deleted:true});
  mount();await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button",{name:"Удалить исследование"}));
  fireEvent.click(await screen.findByRole("button",{name:"Подтвердить удаление"}));
  await waitFor(()=>expect(read).toHaveBeenCalledTimes(2));
  expect(screen.getByRole("dialog",{name:"Удаление исследования"})).toHaveTextContent("Сервер подтвердил удаление");
  expect(screen.queryByRole("button",{name:"Подтвердить удаление"})).not.toBeInTheDocument();
  await act(async()=>finish(page([])));
  await screen.findByText("Исследование удалено. Список обновлён.");
  fireEvent.click(screen.getByRole("button",{name:"Закрыть"}));
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});

test("failed refresh cannot silently dismiss an accepted delete or repeat the write", async () => {
  read.mockResolvedValueOnce(page()).mockRejectedValueOnce(new Error("offline"));
  (runs.researchWorkspaceCommand as jest.Mock).mockResolvedValueOnce({run_id:"RUN-00000001",deleted:true});
  mount();await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button",{name:"Удалить исследование"}));
  fireEvent.click(await screen.findByRole("button",{name:"Подтвердить удаление"}));
  const alert=await screen.findByRole("alert");
  expect(screen.getByRole("dialog",{name:"Удаление исследования"})).toContainElement(alert);
  expect(alert).toHaveTextContent("список не удалось обновить");
  expect(screen.queryByRole("button",{name:"Подтвердить удаление"})).not.toBeInTheDocument();
  read.mockResolvedValueOnce(page([]));
  fireEvent.click(screen.getByRole("button",{name:"Проверить список"}));
  await screen.findByText("Исследование удалено. Список обновлён.");
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(1);
});

test("stale listing after acknowledgement is an explicit discrepancy, never another DELETE", async () => {
  (runs.researchWorkspaceCommand as jest.Mock).mockResolvedValueOnce({run_id:"RUN-00000001",deleted:true});
  mount();await screen.findByText("saved.csv");
  fireEvent.click(screen.getByRole("button",{name:"Удалить исследование"}));
  fireEvent.click(await screen.findByRole("button",{name:"Подтвердить удаление"}));
  const alert=await screen.findByRole("alert");
  expect(screen.getByRole("dialog",{name:"Удаление исследования"})).toContainElement(alert);
  expect(alert).toHaveTextContent("запись ещё присутствует");
  expect(screen.queryByRole("button",{name:"Подтвердить удаление"})).not.toBeInTheDocument();
  read.mockResolvedValueOnce(page([]));
  fireEvent.click(screen.getByRole("button",{name:"Проверить список"}));
  await screen.findByText("Исследование удалено. Список обновлён.");
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(1);
});
