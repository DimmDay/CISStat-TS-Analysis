import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { AdminResearchScreen } from "./AdminResearchScreen";
import { AdminHome } from "./AdminHome";
import { useAuth } from "../context/AuthContext";
import { personalAccountOverview } from "../lib/personalAccount";
import * as runs from "../lib/personalAccountRuns";
import Standalone from "../../../apps/standalone/app/admin/research/page";
import Embedded from "../../../apps/embedded/app/admin/research/page";
import { AdminGate } from "./AdminGate";
import { safeReturnTo } from "../lib/authClient";
import fixture from "../../../tests/fixtures/pa03/mono.json";
jest.mock("../context/AuthContext", () => ({ useAuth: jest.fn() }));
jest.mock("../lib/personalAccount", () => ({
  ...jest.requireActual("../lib/personalAccount"), personalAccountOverview: jest.fn(),
}));
jest.mock("../lib/personalAccountRuns", () => ({
  ...jest.requireActual("../lib/personalAccountRuns"),
  personalAccountRuns: jest.fn(), workingRun: jest.fn(), researchWorkspaceCommand: jest.fn(),
}));
const auth = useAuth as jest.Mock, read = personalAccountOverview as jest.Mock;
const session = { ...fixture.session, role: "admin", account_plan: "internal", mfa_verified_at: fixture.session.auth_time } as any;
const overview = { ...fixture.overview, context: { ...fixture.overview.context, plan: "internal" },
  capabilities: { ...fixture.overview.capabilities, can_save_history: true } };
beforeEach(() => {
  jest.clearAllMocks();
  auth.mockReturnValue({status:"authenticated", session, refresh:jest.fn()});
  read.mockResolvedValue(overview);
  (runs.personalAccountRuns as jest.Mock).mockResolvedValue({
    schema_version:"personal_account.runs/1",account_id:session.account_id,tenant_id:session.tenant_id,
    history_mode:"saved_history",filters:{status:null},rows:[],next_cursor:null,
    server_now:overview.server_now,observed_at:overview.observed_at,
  });
  (runs.workingRun as jest.Mock).mockResolvedValue({run_id:null,has_dataset:false,last_active_stage:null});
});
test("six useful cards form two rows of three on desktop", () => {
  render(<AdminHome />);
  expect(screen.getAllByRole("link")).toHaveLength(6);
  expect(screen.getByRole("list")).toHaveClass("md:grid-cols-3");
  expect(screen.getByRole("link",{name:/Исследования админа/})).toHaveAttribute("href","/admin/research");
  expect(screen.getByRole("link",{name:/Аккаунт и команда/})).toHaveAttribute("href","/account");
});
test("admin gets resources, session clocks and the shared scoped research list", async () => {
  render(<AdminResearchScreen />);
  await screen.findByRole("heading",{name:"Исследования аккаунта"});
  expect(screen.getByRole("heading",{name:"Сроки доступа и сессии"})).toBeInTheDocument();
  expect(screen.getByRole("table",{name:"Ресурсы аккаунта"})).toBeInTheDocument();
  expect(screen.getByRole("link",{name:"Новое исследование"})).toHaveAttribute("href","/upload");
  expect(read).toHaveBeenCalledWith(session,expect.any(AbortSignal));
  expect(runs.personalAccountRuns).toHaveBeenCalledWith(session,expect.any(Object),expect.any(AbortSignal));
  expect(runs.researchWorkspaceCommand).not.toHaveBeenCalled();
});
test.each(["anonymous","loading","unavailable","external_user"])("no private reads for %s", status => {
  auth.mockReturnValue({status:status==="external_user"?"authenticated":status,
    session:status==="external_user"?{...session,role:"external_user"}:null,refresh:jest.fn()});
  render(<AdminResearchScreen />);
  expect(read).not.toHaveBeenCalled();
  expect(runs.personalAccountRuns).not.toHaveBeenCalled();
});
test("refresh removes stale data and exposes retry on failure", async () => {
  render(<AdminResearchScreen />);
  await screen.findByRole("table",{name:"Ресурсы аккаунта"});
  read.mockRejectedValueOnce(new Error("offline"));
  fireEvent.click(screen.getByRole("button",{name:"Обновить данные"}));
  await screen.findByRole("alert");
  expect(screen.queryByRole("table",{name:"Ресурсы аккаунта"})).not.toBeInTheDocument();
  expect(screen.queryByRole("heading",{name:"Исследования аккаунта"})).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button",{name:"Повторить"}));
  await screen.findByRole("table",{name:"Ресурсы аккаунта"});
});
test("late old-account snapshot cannot appear after switching context", async () => {
  let resolve!: (v:any)=>void;
  read.mockReturnValueOnce(new Promise(r=>resolve=r));
  const {rerender}=render(<AdminResearchScreen />);
  const other={...session,account_id:"other"};
  auth.mockReturnValue({status:"authenticated",session:other});
  read.mockResolvedValueOnce({...overview,context:{...overview.context,account_id:"other"}});
  rerender(<AdminResearchScreen />);
  await waitFor(()=>expect(read).toHaveBeenLastCalledWith(other,expect.any(AbortSignal)));
  await act(async()=>resolve({...overview,access_origin:{...overview.access_origin,source_label:"STALE SOURCE"}}));
  expect(screen.queryByText("STALE SOURCE")).not.toBeInTheDocument();
});
test("focus refresh has no timer-based network polling; unmount aborts the request", async () => {
  let signal!:AbortSignal;
  read.mockImplementationOnce((_s,s)=>{signal=s;return new Promise(()=>{});});
  const {unmount}=render(<AdminResearchScreen />);
  fireEvent(window,new Event("focus"));
  expect(read).toHaveBeenCalledTimes(1);
  unmount();
  expect(signal.aborted).toBe(true);
});

test.each([Standalone,Embedded])("both wrappers require AdminGate and keep the login destination", Page => {
  const element=Page();
  expect(element.type).toBe(AdminGate);
  expect(element.props.returnTo).toBe("/admin/research");
  expect(element.props.children.type).toBe(AdminResearchScreen);
  expect(safeReturnTo("/admin/research")).toBe("/admin/research");
  expect(safeReturnTo("//foreign.example/admin/research")).toBe("/");
});

const deletionRow = {
  run_id:"RUN-PA09-DELETE",dataset_name:"admin-delete.csv",target_column:"value",status:"paused",
  author:"p",created_at:"2026-12-24T09:00:00Z",last_active_at:"2026-12-24T09:01:00Z",
  working_data:"unknown",availability:[{action:"view",state:"allowed",reasons:[]}],
};
function deletionPage(rows:any[]) {
  return {schema_version:"personal_account.runs/1",account_id:session.account_id,tenant_id:session.tenant_id,
    history_mode:"saved_history",filters:{status:null},rows,next_cursor:null,
    server_now:overview.server_now,observed_at:overview.observed_at};
}
test("same-account focus refresh preserves the delete confirmation", async () => {
  (runs.personalAccountRuns as jest.Mock).mockResolvedValue(deletionPage([deletionRow]));
  const {rerender}=render(<AdminResearchScreen />);
  fireEvent.click(await screen.findByRole("button",{name:"Удалить исследование"}));
  await screen.findByRole("dialog",{name:"Удаление исследования"});
  auth.mockReturnValue({status:"authenticated",session:{...session},refresh:jest.fn()});
  fireEvent(window,new Event("focus"));
  rerender(<AdminResearchScreen />);
  await waitFor(()=>expect(read).toHaveBeenCalledTimes(2));
  await screen.findByRole("table",{name:"Ресурсы аккаунта"});
  expect(screen.getByRole("dialog",{name:"Удаление исследования"})).toBeInTheDocument();
  expect(runs.researchWorkspaceCommand).not.toHaveBeenCalled();
});
test("a delete completing during same-account refresh still refreshes the list", async () => {
  let finish!:(v:any)=>void;
  let remaining=[deletionRow];
  (runs.personalAccountRuns as jest.Mock).mockImplementation(async()=>deletionPage([...remaining]));
  (runs.researchWorkspaceCommand as jest.Mock).mockReturnValueOnce(new Promise(r=>finish=r));
  const {rerender}=render(<AdminResearchScreen />);
  fireEvent.click(await screen.findByRole("button",{name:"Удалить исследование"}));
  fireEvent.click(await screen.findByRole("button",{name:"Подтвердить удаление"}));
  await waitFor(()=>expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(1));
  auth.mockReturnValue({status:"authenticated",session:{...session},refresh:jest.fn()});
  fireEvent(window,new Event("focus"));rerender(<AdminResearchScreen />);
  await screen.findByRole("table",{name:"Ресурсы аккаунта"});
  await act(async()=>{remaining=[];finish({run_id:deletionRow.run_id,deleted:true,quota_refunded:false});});
  await screen.findByText("Исследований не найдено.");
  expect(runs.researchWorkspaceCommand).toHaveBeenCalledTimes(1);
});
