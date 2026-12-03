/* Compare actual compiled base and candidate, not reimplemented legacy HTML. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const root=path.resolve(__dirname,'../..'),base=path.resolve(process.argv[2]);
const rel='/apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js';
const old=require(base+rel),next=require(root+rel),results=[];
for(const name of ['legacy','timeseries','table','heatmap','multi','p01','p02']){
 const p=JSON.parse(fs.readFileSync(root+'/scripts/svis10/protocols/fixtures/'+name+'.json'));
 assert.equal(p.snapshot.print.layout_version,undefined);
 const a=old.buildPrintHtml(p,1,1),b=next.buildPrintHtml(p,1,1);
 assert.equal(b,a,'immutable historical SSR changed: '+name);
 results.push({name,bytes:Buffer.byteLength(a),sha256:createHash('sha256').update(a).digest('hex'),identical:true});
}
fs.writeFileSync(root+'/scripts/svis11/protocols/legacy-parity.json',JSON.stringify({base:'e37a3227ab992061b60d8332937716ced9638deb',results},null,2)+'\n');
console.log(JSON.stringify(results));
