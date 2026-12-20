const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const root=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const elements=new Map();let heading='';
class E{
  constructor(id){this.id=id;this.value='';this.hidden=false;this.checked=false;this.textContent='';this._html='';this.selectedOptions=[{textContent:'Test dataset'}];this.classList={toggle(){}};this.files=[]}
  set innerHTML(v){this._html=String(v);if(this.id==='fields'){for(const m of v.matchAll(/id="(cfg_\w+)"[^>]*value="([^"]+)"/g)){const e=get(m[1]);e.value=m[2]}}}
  get innerHTML(){return this._html}
  checkValidity(){return true}
  addEventListener(){}
}
function get(id){if(!elements.has(id))elements.set(id,new E(id));return elements.get(id)}
for(const m of html.matchAll(/id="([^"]+)"/g))get(m[1]);
get('dataset').value='kimia';get('sort').value='robust';get('histStage').value='skd';get('histMetric').value='skd';get('categoryFilter').value='Umum';
const doc={getElementById:id=>elements.get(id)||null,querySelectorAll(s){if(s==='#fields input')return [...elements].filter(([k])=>k.startsWith('cfg_')).map(([k,v])=>v);return []},body:{classList:{add(){}}}};
const localStorage={getItem(){return null},setItem(){}};
const context=vm.createContext({console,document:doc,localStorage,innerWidth:390,Math,URL,Blob,Worker:undefined,setTimeout,clearTimeout});
for(const f of ['data/formations.js','data/history.js','assets/research.js','assets/workspace.js','assets/app.js'])vm.runInContext(fs.readFileSync(path.join(root,f),'utf8'),context,{filename:f});
assert.equal(vm.runInContext('rows.length',context),1281);
get('firstTWK').value='100';get('firstTIU').value='150';get('firstTKP').value='200';
get('cfg_iterations').value='100';
vm.runInContext('startScore()',context);
const until=()=>new Promise((resolve,reject)=>{let tries=0;let t=setInterval(()=>{if(get('status').textContent.startsWith('Selesai')){clearInterval(t);resolve()}else if(get('status').textContent.startsWith('Simulasi gagal')||++tries>400){clearInterval(t);reject(Error(get('status').textContent))}},50)});
(async()=>{await until();assert.equal(vm.runInContext('results.length',context),245);assert.ok(get('ranking').innerHTML.includes('<tr'));assert.ok(get('detail').innerHTML.includes('Historical calibration'));vm.runInContext("show('historical')",context);assert.ok(get('historyCards').innerHTML.includes('Dokumen diperiksa'));vm.runInContext("show('analytics');visuals()",context);assert.ok(get('viz').innerHTML.includes('Efficient frontier'));get('dataset').value='workbook';vm.runInContext("switchDataset('workbook')",context);await until();assert.equal(vm.runInContext('results.length',context),23);get('dataset').value='kementan';get('eduFilter').value='KIMIA';vm.runInContext("dataset='kementan';refreshData();run()",context);await until();assert.ok(vm.runInContext('results.length',context)>0);console.log('PASS: initialization, SKD onboarding, JS fallback, charts, workbook, Kementan prodi filter.');vm.runInContext('cancelRun()',context)})().catch(e=>{console.error(e);process.exit(1)});
