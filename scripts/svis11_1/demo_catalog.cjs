/* Reviewed server manifest of client demo bytes. --check is read-only. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),Module=require('node:module');
const root=path.resolve(__dirname,'../..'),ts=require(root+'/node_modules/typescript');
const filename=root+'/packages/ui/lib/demoDatasets.ts',mod=new Module(filename,module);
mod.filename=filename;mod.paths=module.paths;
mod._compile(ts.transpileModule(fs.readFileSync(filename,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020}}).outputText,filename);
const records=mod.exports.DEMO_DATASETS.map(d=>({id:d.id,version:mod.exports.DEMO_CATALOG_VERSION,filename:d.fileName,sha256:crypto.createHash('sha256').update(d.generateCsv()).digest('hex'),columns:d.columnDescriptions??{}}));
const outputs=new Map([[root+'/apps/api/data/demo_catalog.json',JSON.stringify({version:'cisstat.demo_catalog/1',datasets:records},null,2)+'\n']]);
for(const d of mod.exports.DEMO_DATASETS) outputs.set(root+'/tests/fixtures/svis11_1/'+d.fileName,d.generateCsv());
for(const [p,data]of outputs){if(process.argv.includes('--check')){if(!fs.existsSync(p)||fs.readFileSync(p,'utf8')!==data)throw Error('Demo catalog drift: '+path.relative(root,p));}else{fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,data);}}
console.log('demo catalog: '+records.length+' exact CSV sources '+(process.argv.includes('--check')?'verified':'written'));
