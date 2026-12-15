"use client";
import {VisualExportButton} from './VisualExportButton';
import {edaScene} from '../lib/edaScenes';
import type {VisualSourceIdentity} from '../lib/visualExports';
export function EdaTabExport({stop,tab,sourceIdentity,selection={}}:{stop:string;tab:string;sourceIdentity?:VisualSourceIdentity|null;selection?:Record<string,string|number|boolean|null>}){
 const scene=edaScene(stop,tab),ready=!!sourceIdentity?.result_ref&&!!sourceIdentity.context_id&&sourceIdentity.data_revision!=null;
 return <VisualExportButton key={`${stop}:${tab}:${JSON.stringify(selection)}:${sourceIdentity?.result_ref}:${sourceIdentity?.context_id}:${sourceIdentity?.data_revision}`} viewId={scene.view_id} label={`Скачать PNG: ${scene.label}`} compact selection={{eda_tab:tab,...selection}} sourceIdentity={sourceIdentity} disabled={!ready} disabledReason={ready?null:'Дождитесь загрузки представления с зафиксированным результатом.'}/>;
}
