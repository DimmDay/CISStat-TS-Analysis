import catalog from '../../../config/eda_print_scenes.json';
export function edaScene(stop:string,tab:string){
 const scene=catalog.scenes.find(s=>s.stop===stop&&s.tab===tab);
 if(!scene)throw new Error(`Unknown EDA scene ${stop}/${tab}`);
 return scene;
}
