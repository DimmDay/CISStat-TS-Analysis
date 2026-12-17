/* Protocol fixture bridge; production assembler, controlled PNG/PDF inputs. */
const fs=require('node:fs');
const {buildModelingCollection}=require('../../apps/print-renderer/dist/apps/print-renderer/src/modelingCollection.js');
const {validateRenderPayload}=require('../../apps/print-renderer/dist/apps/print-renderer/src/rendererCore.js');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const validation=validateRenderPayload(input.payload);
if(validation.violations.length)throw Error(JSON.stringify(validation.violations));
process.stdout.write(buildModelingCollection(input.payload,input.plan,input.files.map(f=>({name:f.name,data:Buffer.from(f.data,'base64')}))).archive);
