import catalog from '../../../config/modeling_print_scenes.json';
/** Shared Python/TS catalog; historical modeling_scene/1 remains separate. */
export function modelingReportScene(view:unknown, selection:Record<string,unknown>) {
 return catalog.reports.find(s=>s.view_id===view &&
  (s.selection_key==null || s.tab==='*' && typeof selection[s.selection_key]==='string' && Boolean(selection[s.selection_key]) || selection[s.selection_key]===s.tab));
}
