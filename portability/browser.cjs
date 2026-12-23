// Local packaged serve.py only. Keep the same origin and profile across browser exits.
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process');
const pw=require(process.env.PLAYWRIGHT_MODULE);
const [name,folder,out]=process.argv.slice(2);
if(!['chromium','firefox'].includes(name))throw Error('browser');
const dir=path.resolve(out);
fs.mkdirSync(dir);
const server=spawn('python3',['-Bu','serve.py','--port','0'],{cwd:path.resolve(folder)});
server.stderr.pipe(process.stderr);
const ready=new Promise((ok,no)=>{
 const stream=require('node:readline').createInterface({input:server.stdout});
 stream.on('line',s=>{const url=s.match(/http:\/\/127\.0\.0\.1:\d+/);if(url)ok(url[0]);});
 server.on('exit',code=>no(Error('server exit '+code)));
});
async function main(){
 const url=await ready;
 for(const phase of ['first','reload']){
  const context=await pw[name].launchPersistentContext(path.join(dir,'profile'),{
   executablePath:process.env.BROWSER_EXE,headless:false,
   args:name==='chromium'?['--enable-unsafe-swiftshader','--disable-dev-shm-usage','--no-first-run']:[],
   viewport:{width:1024,height:720}});
  try{
   const page=context.pages()[0]||await context.newPage();
   const file=path.join(dir,phase+'.log');
   const log=s=>fs.appendFileSync(file,s+'\n');
   log(context.browser().version());
   page.on('console',m=>log(m.text()));
   page.on('pageerror',e=>log('ERROR '+e.message));
   await page.goto(url,{timeout:60000});
   await page.locator('#play').click({timeout:65000});
   const deadline=Date.now()+60000;
   let captured=false;
   while(Date.now()<deadline){
    const text=fs.readFileSync(file,'utf8');
    if(/ERROR |Uncaught RuntimeError|Game stopped:/.test(text))throw Error('page error');
    if(!captured && text.includes('JS: PT [150,')){
     await page.screenshot({path:path.join(dir,phase+'.png')});
     captured=true;
    }
    if(text.includes('JS: PT [600,'))break;
    await page.waitForTimeout(120);
   }
   if(!fs.readFileSync(file,'utf8').includes('JS: PT [600,'))throw Error('incomplete route');
   console.log(name,phase,'complete');
  }finally{await context.close();}
 }
}
main().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>server.kill());
