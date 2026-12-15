import catalog from '../../../config/preprocessing_print_scenes.json';
import {visualSourceIdentityFromHeaders,type VisualSourceIdentity} from './visualExports';
export type PreprocessingResponseIdentity={visualIdentity?:VisualSourceIdentity|null};
export function preprocessingScene(stop:string,tab:string){
  const scene=catalog.scenes.find(s=>s.stop===stop&&s.tab===tab);
  if(!scene)throw new Error(`Unknown preprocessing scene ${stop}/${tab}`);
  return scene;
}
/** Identity belongs to the same body, including cached expanded responses. */
export async function readPreprocessingResponse<T>(response:Response):Promise<T&PreprocessingResponseIdentity>{
  const body=await response.json();
  const identity=visualSourceIdentityFromHeaders(response.headers);
  return identity?{...body,visualIdentity:identity}:body;
}
