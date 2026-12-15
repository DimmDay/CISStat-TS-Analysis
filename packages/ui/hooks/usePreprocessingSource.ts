import {useEffect,useLayoutEffect,useState} from 'react';
import {apiFetch} from '../lib/browserTransport';
import {sessionApiUrl} from '../lib/apiClient';
import {readPreprocessingResponse,type PreprocessingResponseIdentity} from '../lib/preprocessingScenes';
import type {VisualSourceIdentity} from '../lib/visualExports';
export type PreprocessingIdentityCallback=(identity:VisualSourceIdentity|null)=>void;
export function usePreprocessingSource<T>(path:string|null,onIdentity?:PreprocessingIdentityCallback){
  const [state,setState]=useState<{path:string|null;data:(T&PreprocessingResponseIdentity)|null;loading:boolean;error:string|null}>({path:null,data:null,loading:!!path,error:null});
  const current=state.path===path?state:{path,data:null,loading:!!path,error:null};
  useLayoutEffect(()=>{onIdentity?.(current.loading||current.error?null:current.data?.visualIdentity??null);},[onIdentity,current.loading,current.error,current.data]);
  useEffect(()=>{
    let active=true;
    if(!path){setState({path,data:null,loading:false,error:null});return;}
    setState({path,data:null,loading:true,error:null});
    void(async()=>{try{
      const response=await apiFetch(sessionApiUrl(path),{credentials:'include'});
      if(!response.ok){const error=await response.json().catch(()=>null);throw new Error(typeof error?.detail==='string'?error.detail:`HTTP ${response.status}`);}
      const data=await readPreprocessingResponse<T>(response);
      if(active)setState({path,data,loading:false,error:null});
    }catch(error){if(active)setState({path,data:null,loading:false,error:error instanceof Error?error.message:'Не удалось загрузить визуализацию'});}})();
    return()=>{active=false;};
  },[path]);
  return current;
}
