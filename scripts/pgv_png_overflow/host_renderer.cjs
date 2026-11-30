/* Test-only host browser launcher. Production HTTP/SSR/cleanup/overflow code stays real.
   This is not a final-image/sandbox/UDS certificate; never start on a public address. */
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..');
const {chromium}=require(root+'/node_modules/playwright-core');
const browserPath=process.env.CISSTAT_TEST_CHROMIUM_PATH;
if(!browserPath||!fs.existsSync(browserPath))throw Error('A local test browser is required');
process.env.CISSTAT_PRINT_RENDERER_BROWSER_PATH=browserPath;
const {PrintRenderWorker}=require(root+'/apps/print-renderer/dist/apps/print-renderer/src/renderWorker.js');
PrintRenderWorker.prototype.ensureBrowser=async function(remaining,setServer){
 const server=await chromium.launchServer({executablePath:browserPath,headless:true,chromiumSandbox:false,timeout:remaining(),args:['--no-sandbox','--disable-dev-shm-usage']});
 setServer(server);return chromium.connect(server.wsEndpoint(),{timeout:remaining()});
};
const {createRendererServer}=require(root+'/apps/print-renderer/dist/apps/print-renderer/src/server.js');
const server=createRendererServer();server.listen(0,'127.0.0.1',()=>fs.writeFileSync(process.argv[2],String(server.address().port)));
process.on('SIGTERM',()=>{server.close();server.closeAllConnections();setTimeout(()=>process.exit(0),100).unref();});
