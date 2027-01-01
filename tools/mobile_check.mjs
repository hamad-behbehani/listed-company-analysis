// Opens the dashboard at phone and desktop width and reports overflow, script errors and the weight test.
// Usage: node tools/mobile_check.mjs outputs/dashboard.html [screenshot folder]   (needs Google Chrome and Node 22+)
import {spawn} from 'node:child_process'; import {writeFileSync, mkdtempSync} from 'node:fs'; import {resolve, join} from 'node:path'; import {tmpdir} from 'node:os';
const file='file://'+resolve(process.argv[2]), shots=process.argv[3], port=9333;
const ch=spawn('google-chrome',['--headless=new','--no-sandbox','--disable-gpu','--user-data-dir='+mkdtempSync(join(tmpdir(),'lca-')),'--remote-debugging-port='+port,'about:blank'],{stdio:'ignore'});
const wait=ms=>new Promise(r=>setTimeout(r,ms)); let list;
for(let i=0;i<50&&!list;i++){await wait(200);try{list=await(await fetch(`http://127.0.0.1:${port}/json`)).json()}catch{}}
const ws=new WebSocket(list.find(t=>t.type=='page').webSocketDebuggerUrl); await new Promise(r=>ws.onopen=r);
let id=0,bad=0;const wait4={},errors=[];ws.onmessage=m=>{m=JSON.parse(m.data);if(m.id)wait4[m.id]?.(m.result);if(m.method=='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description)};
const send=(method,params={})=>new Promise(r=>{wait4[++id]=r;ws.send(JSON.stringify({id,method,params}))}), ev=async e=>(await send('Runtime.evaluate',{expression:e,returnByValue:true})).result.value;
await send('Runtime.enable');await send('Page.enable');
for(const [w,mobile] of [[375,true],[1200,false]]){await send('Emulation.setDeviceMetricsOverride',{width:w,height:812,deviceScaleFactor:mobile?2:1,mobile});
 await send('Emulation.setTouchEmulationEnabled',{enabled:mobile});await send('Page.navigate',{url:file});await wait(500);
 for(const p of ['compare','mawashi','almarai','agthia','tyson','enron','method']){await ev(`location.hash='${p}'`);await wait(150);
  const r=await ev(`({sw:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,bad:/NaN|undefined|Infinity/.test(document.getElementById('app').innerText),out:[...document.querySelectorAll('section')].filter(s=>s.getBoundingClientRect().right>innerWidth+1).length})`);
  const ok=r.sw<=w&&!r.bad&&!r.out;bad+=!ok;console.log(w,p,ok?'ok':'PROBLEM',JSON.stringify(r));
  if(shots){const s=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width:w,height:Math.min(r.h,5200),scale:mobile?.7:.7}});writeFileSync(`${shots}/${p}_${w}.png`,Buffer.from(s.data,'base64'))}}
 await ev(`location.hash='compare'`);await wait(150);
 console.log('weight test:',await ev(`(()=>{const q=document.querySelector('[data-a=earnings_quality]');q.value=50;q.dispatchEvent(new Event('input'));const a=document.getElementById('chg').textContent;document.getElementById('reset').click();return a+' | after reset: '+document.getElementById('chg').textContent.slice(0,30)})()`))}
console.log('script errors:',errors.length?errors:0);ws.close();ch.kill();process.exit(bad||errors.length?1:0);
