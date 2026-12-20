const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const code=fs.readFileSync(require('node:path').join(__dirname,'../assets/app.js'),'utf8');
const fn=code.slice(code.indexOf('function engine('),code.indexOf('function newWorker()'));
const ctx=vm.createContext({Math});vm.runInContext(fn,ctx);
function sim(r,c,detail=false){let out;const port={postMessage:m=>{if(m.out)out=m.out[0]}};ctx.engine(port);port.onmessage({data:{items:[r],c,detail}});return out}
const c={seed:123,iterations:400,weight:40,rho:30,personalSD:0,admin:100,pass:100,uncertainty:20,late:50,multiple:3,mu:365,mb:350,twk:100,tiu:150,tkp:200,skb:380,gt:65,gi:80,gk:166,sd:45,sb:45,risk:50};
const r={id:7,n:100,q:10};let base=sim(r,c,true);
for(const k of ['p','p10','p25','p50','p75','p90','robust','worst','tail','stage','pg'])assert.ok(Number.isFinite(base[k])&&base[k]>=0&&base[k]<=1,k);
assert.equal(sim(r,c).p,base.p,'seed reproducible');
assert.ok(sim({...r,q:20},c).p>=base.p-1e-10,'quota monotonic');
assert.ok(sim({...r,n:200},c).p<=base.p+1e-10,'competitor monotonic');
assert.ok(sim(r,{...c,tiu:160}).p>=base.p-1e-10,'personal score monotonic');
assert.equal(sim({...r,n:1,q:1},c).p,1,'no competitors and pass');
assert.equal(sim(r,{...c,twk:40}).p,0,'fails gate');
assert.ok(sim({...r,n:25000,q:1000},c).p>=0,'large case stable');
console.log('PASS: bounded, reproducible, monotonic samples, zero competitor, passing gate, large pool.');
