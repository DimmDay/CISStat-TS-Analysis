"use client";
import {useCallback,useState} from 'react';
import {VisualExportButton} from './VisualExportButton';
import {preprocessingScene} from '../lib/preprocessingScenes';
import type {VisualSourceIdentity} from '../lib/visualExports';
export function PreprocessingTabExport({stop,tab,sourceIdentity}:{stop:string;tab:string;sourceIdentity?:VisualSourceIdentity|null}){
  const scene=preprocessingScene(stop,tab),ready=!!sourceIdentity?.result_ref&&!!sourceIdentity.context_id&&sourceIdentity.data_revision!=null;
  return <VisualExportButton key={`${stop}:${tab}:${sourceIdentity?.result_ref||''}`} viewId={scene.view_id} label={`Скачать PNG: ${scene.label}`} compact selection={{preprocessing_tab:tab}} sourceIdentity={sourceIdentity} disabled={!ready} disabledReason={ready?null:'Дождитесь загрузки представления с зафиксированным результатом.'}/>;
}
/** A late response from a previous tab cannot enable the current button. */
export function usePreprocessingTabIdentity(key:string){
  const [state,setState]=useState<{key:string;identity:VisualSourceIdentity|null}|null>(null);
  const onExportIdentity=useCallback((identity:VisualSourceIdentity|null)=>setState({key,identity}),[key]);
  return {sourceIdentity:state?.key===key?state.identity:null,onExportIdentity};
}
