"use strict";
// Public data contains aggregates only. No participant identifiers, names, or raw score rows.
const normalizeKey = value => String(value||'').toUpperCase().replace(/[^A-Z0-9]+/g,' ').trim();
const researchIndex = new Map();
for(const profile of HISTORY.profiles||[]){
  researchIndex.set(profile.stage+'|'+normalizeKey(profile.inst)+'|'+normalizeKey(profile.job),profile);
}
function historicalProfile(r,enabled){
  if(!enabled||(r.category&&r.category!=='Umum')) return {skd:null,final:null};
  const inst=normalizeKey(r.inst),job=normalizeKey(r.job);
  // Explicit identity only; reorganized agencies are intentionally not automatically mapped.
  const candidates=stage=>[
    {p:researchIndex.get(stage+'|'+inst+'|'+job),level:'jabatan'},
    {p:researchIndex.get(stage+'|'+inst+'|'),level:'instansi'}
  ];
  const out={skd:null,final:null};
  for(const stage of ['skd','final']){
    for(const item of candidates(stage)){
      const p=item.p,g=p?.general,min=item.level==='jabatan'?40:100;
      if(!g||g.n<min) continue;
      if(stage==='skd'){
        if(config.gt!==65||config.gi!==80||config.gk!==166||!g.qualified_skd||g.qualified_skd.n<20)continue;
      }else if(!g.skb||g.skb.n<min||g.skb.sd<=0||g.skd.sd<=0)continue;
      out[stage]={...g,level:item.level,inst:p.inst,job:p.job};
      break;
    }
  }
  return out;
}
function calibrationLabel(r){
  const h=r.history||{};
  const skd=h.skd?'SKD: '+h.skd.level+' · '+h.skd.qualified_skd.n.toLocaleString('id-ID')+' skor memenuhi ambang':'SKD: asumsi model (profil tidak cocok/kurang sampel)';
  const final=h.final?'Finalis: '+h.final.level+' · '+h.final.n.toLocaleString('id-ID')+' skor lengkap':'Finalis: asumsi model (profil tidak cocok/kurang sampel)';
  return skd+' | '+final;
}
function historyUI(){
  if(!document.getElementById('historical'))return;
  const h=HISTORY;
  const display=n=>Number(n||0).toLocaleString('id-ID');
  const summary=[['Dokumen diperiksa',display(h.documents_read)+' / '+display(h.documents_total)],['SKD valid',display(h.records.skd)],['Finalis valid',display(h.records.final)],['Profil historis',display(h.profiles.length)]];
  $('historyCards').innerHTML=summary.map(v=>'<div class="card"><small>'+v[0]+'</small><b>'+v[1]+'</b></div>').join('');
  const stage=$('histStage').value,metric=$('histMetric').value,query=normalizeKey($('histSearch').value);
  const all=h.profiles.filter(p=>p.stage===stage&&p[metric]&&(!query? !p.job : normalizeKey(p.inst+' '+p.job).includes(query))).sort((a,b)=>b[metric].n-a[metric].n);
  $('histTable').innerHTML=all.slice(0,250).map(p=>{const m=p[metric];return '<tr><td><b>'+esc(p.inst)+'</b><br><small>'+esc(p.job||'Gabungan instansi')+'</small></td>'+[m.n,m.mean,m.sd,m.p10,m.p50,m.p90].map(v=>'<td>'+Number(v).toLocaleString('id-ID',{maximumFractionDigits:2})+'</td>').join('')+'</tr>'}).join('')||'<tr><td colspan="7">Belum ada data dengan filter ini.</td></tr>';
  const max={skd:550,twk:150,tiu:175,tkp:225,skb:100}[metric],top=all.slice(0,6),x=v=>150+280*v/max;
  let chart='<svg class="chart" viewBox="0 0 460 '+(48+top.length*38)+'" role="img" aria-label="Box plot distribusi nilai historis">';
  for(let i=0;i<=5;i++){let v=max*i/5,xx=x(v);chart+='<line x1="'+xx+'" y1="12" x2="'+xx+'" y2="'+(top.length*38+15)+'" stroke="#34465a" stroke-dasharray="3 4"/><text x="'+xx+'" y="'+(top.length*38+31)+'" text-anchor="middle">'+Math.round(v)+'</text>'}
  top.forEach((p,i)=>{const m=p[metric],y=25+i*38,label=(p.job||p.inst);chart+='<g><title>'+esc(label)+' · n='+m.n+' · P10 / median / P90 '+[m.p10,m.p50,m.p90].join(' / ')+'</title><text x="3" y="'+(y+4)+'" font-size="10">'+esc(label.length>23?label.slice(0,21)+'…':label)+'</text><line x1="'+x(m.p10)+'" x2="'+x(m.p90)+'" y1="'+y+'" y2="'+y+'" stroke="#55d6bc" stroke-width="2"/><rect x="'+x(m.p25)+'" y="'+(y-9)+'" width="'+Math.max(1,x(m.p75)-x(m.p25))+'" height="18" fill="#28655e" stroke="#55d6bc"/><line x1="'+x(m.p50)+'" x2="'+x(m.p50)+'" y1="'+(y-12)+'" y2="'+(y+12)+'" stroke="#fff" stroke-width="2"/></g>'});
  chart+='</svg>';
  $('histViz').innerHTML=top.length?'<small>Kelompok · skor '+esc(metric.toUpperCase())+' · sampel empiris 2024</small>'+chart+'<small>Garis: P10–P90 · kotak: P25–P75 · putih: median · hingga 6 kelompok terbesar.</small>':'<p class="muted">Belum tersedia distribusi yang memenuhi batas minimum sampel.</p>';
  const g=$('sourceGroup').value,docs=h.documents.filter(d=>!g||String(d.group)===g);
  $('sourceTable').innerHTML=docs.map(d=>'<tr><td>'+esc(d.title)+'</td><td>'+esc(d.kind)+'</td><td>'+display(d.pages)+'</td><td>'+display(d.records)+'</td><td class="source-status">'+(d.error?'Gagal: '+esc(d.error):d.duplicate?'Duplikat SHA-256':d.records?'Skor tervalidasi pola':'Terbaca / tidak ada skor tervalidasi')+'</td></tr>').join('');
  $('sourceSummary').textContent='Sumber '+display(h.source_bytes/1e6)+' MB; '+display(h.unique_documents)+' dokumen unik; '+display(h.duplicate_documents)+' duplikat; '+display(h.conflicted_records)+' konflik antarrekaman dikeluarkan. Jumlah skor adalah rekaman per tahap, bukan individu unik lintas tahap. Skor pada PDF yang tidak dikenali tidak disertakan.';
}
function pathsFor(r){
 if(r.dataset==='kimia')return []; // exact pathways not available in V10.
 const text=(r.education||'').replace(/\s+/g,' ').trim();
 if(r.dataset==='kementan'){
   const out=[];
   for(const block of text.split(';')){
     const m=block.trim().match(/^([^:]+):\s*(.*)$/);
     if(!m)continue;
     for(const name of m[2].split(',').map(x=>x.trim()).filter(Boolean))out.push(m[1].trim()+' '+name);
   }
   return [...new Set(out)];
 }
 // Workbook/custom: explicit separation only. No guess of undecorated synonyms.
 return [...new Set(text.split(/\s+\|\s+|\s+\/\s+|\s+-\s+(?=[SD][- ]?\d)/).map(x=>x.trim()).filter(x=>x&&x.length<150))];
}
function prodiUI(){
 const rs=universeRows(),m=new Map(),cat=new Map();
 for(const r of rs){
   const c=r.category||'Kategori belum diketahui';const g=cat.get(c)||{n:0,q:0};g.n++;g.q+=r.q;cat.set(c,g);
   for(const name of pathsFor(r)){let k=normalizeKey(name),old=m.get(k)||{name,n:0,q:0};old.n++;old.q+=r.q;m.set(k,old)}
 }
 const all=[...m.values()].sort((a,b)=>b.n-a.n||b.q-a.q),query=normalizeKey($('prodiQuery').value);
 $('prodiCards').innerHTML=[['Formasi dataset',rs.length],['Total kuota',rs.reduce((s,r)=>s+r.q,0)],['Jalur unik terbaca',all.length],['Formasi berkualifikasi detail',rs.filter(r=>pathsFor(r).length).length]].map(v=>'<div class="card"><small>'+v[0]+'</small><b>'+fmt(v[1])+'</b></div>').join('');
 const maxCat=Math.max(1,...[...cat.values()].map(x=>x.q));
 $('prodiCategories').innerHTML=[...cat.entries()].sort((a,b)=>b[1].q-a[1].q).map(([k,v])=>'<p>'+esc(k)+' · '+fmt(v.n)+' formasi <b class="teal">'+fmt(v.q)+' bangku</b></p><div class="bar"><i style="width:'+100*v.q/maxCat+'%"></i></div>').join('')||'Dataset kosong.';
 const top=all.slice(0,8),maximum=top[0]?.n||1;
 $('prodiChart').innerHTML=top.map(v=>'<p>'+esc(v.name)+' <b class="teal">'+fmt(v.n)+'</b></p><div class="bar"><i style="width:'+100*v.n/maximum+'%"></i></div>').join('')||'Kualifikasi lengkap belum tersedia untuk dataset ini.';
 $('prodiTable').innerHTML=all.filter(v=>!query||normalizeKey(v.name).includes(query)).slice(0,300).map(v=>'<tr><td>'+esc(v.name)+'</td><td>'+fmt(v.n)+'</td><td>'+fmt(v.q)+'</td></tr>').join('')||'<tr><td colspan="3">Tidak ada kualifikasi cocok.</td></tr>';
}
