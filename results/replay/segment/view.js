"use strict";
const $ = id=>document.getElementById(id);
const params = new URLSearchParams(location.search);
let zh = params.has("zh") || (!params.has("en") && navigator.language.startsWith("zh"));
const t = (en,cn)=>zh?cn:en;
const forms = ["bare","space","separate"];
const letters = ["A","B","C"];
const fraction = s=>{
  const [a,b=1] = s.split("/").map(Number);
  return 100*a/b;
};
const decimal = x=>fraction(x).toFixed(3).replace(/^-0\.000$/,"0.000");
const signed = x=>fraction(x)>0?"+"+decimal(x):decimal(x);
const select = $("cohort"), model = $("model"), row = $("row");
for (const el of document.querySelectorAll("[data-zh]")) el.dataset.en=el.textContent;
for (const name of Object.keys(cohorts)) select.add(new Option(name,name));
if (Object.keys(cohorts).includes(params.get("set"))) select.value=params.get("set");
else if (cohorts.fresh) select.value="fresh";
if (params.get("m")==="smol") model.value="smol";
let index = Number(params.get("row"))-1, after = Number(params.get("after"));
const current = ()=>cohorts[select.value];
const changes = (r,j)=>{
  const [b,c]=forms.slice(1).map(a=>r[model.value][a].columns[j]);
  return (b[2]!==b[3])!==(c[2]!==c[3]);
};
const changed = r=>r.offsets.some((n,j)=>changes(r,j));
function render(){
  document.documentElement.lang=t("en","zh-CN");
  document.title=t("Veritas · Same text, two encodings","Veritas · 同文换码");
  $("lang").textContent=t("简体中文","English");
  for(const el of document.querySelectorAll("[data-zh]")) el.textContent=t(el.dataset.en,el.dataset.zh);
  select.setAttribute("aria-label",t("Cohort","样本组"));
  model.setAttribute("aria-label",t("Export","模型导出"));
  row.setAttribute("aria-label",t("Prompt","提示"));
  for(const opt of select.options) opt.textContent=opt.value==="fresh"?t("Fresh prompts","新样本"):t("Development","旧样本");
  const {info,exploratory,rows}=current(), m=model.value;
  const d=info[m].contrasts, main=d["B-C"], x=exploratory[m];
  $("cohort-note").textContent=t(
    "Of 120 prompts, "+main.prompts+" use different IDs for B and C on both models. The bars show their prompt-weighted means across "+main.positions+" shared positions.",
    "120 条提示中，有 "+main.prompts+" 条在两个模型上 B、C 的 ID 都不同。下面只比较这部分提示，共 "+main.positions+" 个共同位置，按提示等权。");
  const rates=[d["C-A"].right,main.left,main.right];
  const scale=Math.max(1,...rates.map(fraction));
  $("plot").replaceChildren();
  rates.forEach((s,i)=>{
    const bar=document.createElement("div"),fill=document.createElement("i");
    bar.className="bar";
    const label=document.createElement("b"),track=document.createElement("div"),value=document.createElement("span");
    label.textContent=letters[i];
    value.textContent=decimal(s)+"%";
    fill.style.width=100*fraction(s)/scale+"%";
    track.append(fill);
    bar.append(label,track,value);
    $("plot").append(bar);
  });
  $("delta").textContent=t("B minus C is ","B 减 C 为 ")+signed(main.difference)+
    t(" percentage points. Leaving out one seed at a time gives "," 个百分点。每次去掉一个完整种子，结果从 ")+
    signed(main.low)+t(" to "," 到 ")+signed(main.high)+t(" pp. The longest bar sets the scale."," 个百分点。图中最长的条形占满横轴。");
  const gain=main.cells.left_only, loss=main.cells.right_only;
  $("delta").textContent+=t(" From C to B, "+gain+" positions gained a disagreement and "+loss+" lost one.",
    " 从 C 改为 B，"+gain+" 处新增分歧，"+loss+" 处消失。");
  $("extra").textContent=t("At the first shared position B minus C is ","第一处共同位置的 B 减 C 为 ")+signed(x.first.difference)+
    t(" pp. Across the remaining "," 个百分点。去掉它后，剩下 ")+x.later.positions+
    t(" positions the contrast is "," 个位置的差值为 ")+signed(x.later.difference)+t(" pp."," 个百分点。");
  row.replaceChildren();
  rows.forEach((r,i)=>row.add(new Option((i+1)+" · "+r.code+(changed(r)?" *":""),i)));
  if(!Number.isInteger(index)||!rows[index]) index=Math.max(0,rows.findIndex(changed));
  row.selectedIndex=index;
  $("next").textContent=rows.filter(changed).length===1?t("Show only change","定位唯一变化"):t("Next change","下一个变化");
  $("next").disabled=!rows.some(changed);
  inspect();
}
function inspect(){
  const r=current().rows[index], m=model.value;
  $("meta").textContent=t("Seed ","种子 ")+r.seed+t(" · position "," · 位置 ")+r.position+
    t(" · Qwen width "," · Qwen 宽度 ")+r.width+
    t(". ␣ marks a space. * and the orange underline mark a change in agreement between B and C.",
      "。␣ 表示空格。星号和橙色下划线标出 B 与 C 的一致性发生变化的提示与位置。");
  $("spelling").replaceChildren();
  forms.forEach((a,i)=>{
    const line=document.createElement("div"), label=document.createElement("b");
    line.className="tokens";
    label.textContent=letters[i];
    line.append(label);
    for(const piece of r[m][a].parts){
      const el=document.createElement("span");
      el.textContent=piece.replaceAll(" ","␣");
      line.append(el);
    }
    $("spelling").append(line);
  });
  if(!r.offsets.includes(after)) after=r.offsets.find((n,j)=>changes(r,j))??r.offsets[0];
  $("offsets").replaceChildren();
  r.offsets.forEach((n,j)=>{
    const b=document.createElement("button");
    b.textContent=n;
    if(changes(r,j)){
      b.className="change";
      b.setAttribute("aria-label",n+t(" · agreement changes"," · 一致性变化"));
    }
    b.onclick=()=>{after=n;detail()};
    $("offsets").append(b);
  });
  detail();
}
function detail(){
  const r=current().rows[index], j=r.offsets.indexOf(after);
  [...$("offsets").children].forEach((b,i)=>b.setAttribute("aria-pressed",j===i));
  $("table").replaceChildren();
  const summary=[];
  forms.forEach((a,i)=>{
    const [given,target,full,split]=r[model.value][a].columns[j];
    const tr=$("table").insertRow();
    for(const v of [letters[i],given,full,split,target]) tr.insertCell().textContent=v;
    if(full!==split) tr.cells[2].className=tr.cells[3].className="diff";
    summary.push(letters[i]+t(full===split?" agrees":" differs",full===split?" 一致":" 分歧"));
  });
  $("focus").textContent=r.code.slice(0,after)+"　·　"+summary.join(" / ")+(r.eligible?"":t(" · B and C reuse the same IDs here."," · 这里 B 与 C 复用相同 ID。"));
  $("permalink").href="?"+t("en","zh")+"&set="+select.value+"&m="+model.value+"&row="+(index+1)+"&after="+after;
}
$("lang").onclick=()=>{zh=!zh;render()};
select.onchange=model.onchange=()=>{index=-1;after=0;render()};
row.onchange=()=>{index=row.selectedIndex;after=0;inspect()};
$("next").onclick=()=>{
  const rows=current().rows;
  for(let step=1;step<=rows.length;step++){
    const i=(index+step)%rows.length;
    if(changed(rows[i])){
      row.selectedIndex=index=i;
      after=0;inspect();break;
    }
  }
};
render();
