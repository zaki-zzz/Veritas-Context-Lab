"use strict";
const by = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
let zh = params.has("zh") || (!params.has("en") && navigator.language.startsWith("zh"));
let model = Object.hasOwn(observations,params.get("model")) ? params.get("model") : "smol";
let num = Number(params.get("row"));
if (!Number.isInteger(num) || num < 1 || num > 80) num = 6;
const t = (en,cn) => zh ? cn : en;
function kind(d) {
  const p=d.pairs.RK;
  return p.gained ? "gain" : p.lost ? "loss" : p.changed ? "other" : "same";
}
function put(id,en,cn) { by(id).textContent=t(en,cn); }
function draw() {
  document.documentElement.lang=zh?"zh-CN":"en";
  const rows=observations[model], row=rows[num-1], p=row.pairs.RK;
  const categories={gain:t("Gained","变对"),loss:t("Lost","变错"),other:t("Other change","其他变化"),same:t("Same winner","首选不变")};
  const domains={color:"颜色",animal:"动物",city:"城市",symbol:"符号"};
  const group=d=>t(d.domain+" · "+d.position,domains[d.domain]+" · "+(d.position==="first"?"首":"末"));
  const count=k=>rows.filter(d=>kind(d)===k).length;
  const changed=rows.filter(d=>d.pairs.RK.changed);
  const correct=k=>rows.filter(d=>d.tops[k].length===1 && d.tops[k][0]===d.truth).length;
  const name=k=>row.tops[k].map(j=>row.choices[j]).join(" / ");
  const gap=k=>{
    const a=row.points[k].slice().sort((a,b)=>b-a);
    return (a[0]-a[1]).toPrecision(4);
  };
  try { history.replaceState(null,"","?"+t("en","zh")+"&model="+model+"&row="+num); } catch {}
  put("lang","中文","English");
  put("kicker","20   /   CACHE REPLAY     ·     40 REGISTERS","20   /   缓存回放     ·     40 张登记表");
  put("headline","What can one newline change?","一个换行符，能改变多少答案？");
  document.title=by("headline").textContent+" · Veritas";
  put("intro","Ten words compete for one blank. Keep each word’s score fixed. Score the newline after it in a full pass (R), then by feeding the word into a saved prefix cache (K). Compare the winners.",
      "十个单词竞争同一个空位。固定每个词的得分，只改变后面换行符的打分方式。R 沿用整段推理得到的换行分，K 把这个词接入保存的前缀缓存，重新计算换行分。");
  for (const btn of document.querySelectorAll("[data-model]")) {
    btn.setAttribute("aria-pressed",btn.dataset.model===model);
    btn.onclick=()=>{model=btn.dataset.model;draw();};
  }
  put("overview",changed.length+" / 80 winners changed","80 题中，"+changed.length+" 题换了首选");
  put("counts","Correct answers   R "+correct("R")+"   →   K "+correct("K"),"答对题数   R "+correct("R")+"   →   K "+correct("K"));
  by("grid").replaceChildren();
  for(const d of [...rows].sort((a,b)=>Math.floor((a.index-1)/20)-Math.floor((b.index-1)/20)||b.index%2-a.index%2||a.index-b.index)) {
    if(d.index%20===1 || d.index%20===2) {
      const label=document.createElement("span");
      label.textContent=group(d);
      by("grid").append(label);
    }
    const cell=document.createElement("button");
    cell.className=kind(d);
    cell.textContent=d.index;
    cell.title="#"+d.index+" · "+group(d)+" · "+categories[kind(d)];
    cell.setAttribute("aria-label",cell.title);
    cell.setAttribute("aria-current",num===d.index);
    cell.onclick=()=>{num=d.index;draw();by("grid").querySelector('[aria-current="true"]').focus({preventScroll:true});};
    by("grid").append(cell);
  }
  by("legend").innerHTML=Object.entries(categories).map(([k,v])=>'<span><i class="'+k+'"></i>'+v+' '+count(k)+'</span>').join("");
  put("help","Select a question. Rows alternate between Alice and Jack. Each column is one cyclic shift. Switch exports to keep the question fixed.",
      "点题号查看详情。每两行分别问首位 Alice 和末位 Jack，同列共享一张表。切换模型可对照同一道题。");
  put("index","#"+num+" / "+group(row),"第 "+num+" 题 / "+group(row));
  put("next","Next change →","下一道变化题 →");
  by("next").hidden=!changed.length;
  by("next").onclick=()=>{num=(changed.find(d=>d.index>num)||changed[0]).index;draw();};
  put("question","Which "+row.domain+" is listed for "+row.name+"?",row.name+" 登记的"+domains[row.domain]+"是什么？");
  put("expected","Answer · "+row.choices[row.truth]+"   /   "+categories[kind(row)],"正确答案 · "+row.choices[row.truth]+"   /   "+categories[kind(row)]);
  by("winner").innerHTML=["R","K"].map((k,i)=>'<div class="'+k.toLowerCase()+'">'+k+" · "+(i?t("Cache","缓存"):t("Full LF","整段换行"))+"<strong>"+name(k)+"</strong>"+t("Lead ","领先 ")+gap(k)+"</div>").join("");
  put("margins",p.swaps.length+" of 45 pairs reversed. "+(p.safe?"The original lead exceeds the spread of score changes.":"The original lead is within the spread of score changes."),
      "45 对中有 "+p.swaps.length+" 对顺序反转。"+(p.safe?"原首选的领先幅度大于各选项分数变动的极差。":"原首选的领先幅度在各选项分数变动的极差以内。"));
  put("pathLabel","Explore a blend of the two scores · R → K","探索两组分数之间的线性插值 · R → K");
  const touch=row.contact;
  const slider=by("path");
  slider.value=0;
  slider.oninput=()=>{
    const ratio=slider.value/1000;
    const values=row.points.R.map((v,i)=>v*(1-ratio)+row.points.K[i]*ratio);
    const best=values.indexOf(Math.max(...values));
    const winner=ratio===0?name("R"):ratio===1?name("K"):row.choices[best];
    by("sim").textContent=(ratio*100).toFixed(1)+"% K   ·   "+winner;
  };
  slider.oninput();
  const challenger=(touch.challengers||[]).map(i=>row.choices[i]).join(", ");
  const pct=(100*touch.t).toFixed(2)+"%";
  if(touch.state==="contact") {
    put("contact",challenger+" first draws level at ≈ "+pct+" K."+(touch.missed?" The original runner-up never catches the leader.":""),
        challenger+" 在 K 权重约 "+pct+" 时最先追平。"+(touch.missed?"原第二名始终没追上原第一名。":""));
  } else {
    put("contact",touch.state==="stable"?"One winner throughout.":"Tied at the start.",touch.state==="stable"?"整个区间首选相同。":"起点首选并列。");
  }
  put("show","Inspect the exact template","展开英文原题和答案模板");
  by("prompt").textContent=row.prompt+row.answer+" [word]"+String.fromCharCode(92)+"n";
  put("scores","Where the lead moves","分差是怎样变化的");
  put("guide","Sorted by R. Add the fixed word score to either newline score. The gold cells mark the winners. Δ is K minus R, in nats.",
     "按 R 排序。固定词分分别加上两种换行分，得到 R 和 K。金色标记首选，Δ 为 K 减 R。单位为纳特。");
  const labels=[t("Word","候选"),t("Fixed","词分"),t("Full LF","整段"),t("KV LF","缓存"),"R","K","Δ",t("Shift","变化")];
  by("labels").innerHTML="<tr>"+labels.map((v,i)=>'<th scope="col" class="'+(i===7?"trace":"")+'">'+v+"</th>").join("")+"</tr>";
  const shift=row.cache_lf.map((v,i)=>v-row.full_lf[i]);
  const scale=Math.max(...shift.map(Math.abs),Number.EPSILON);
  const small=window.matchMedia("(max-width:680px)").matches;
  by("rank").innerHTML=row.choices.map((_,i)=>i).sort((i,j)=>row.points.R[j]-row.points.R[i]).map(i=>{
    const delta=shift[i],w=50*Math.abs(delta)/scale;
    const v=[row.points.P[i],row.full_lf[i],row.cache_lf[i],row.points.R[i],row.points.K[i],delta];
    const cells=v.map((x,j)=>{
      const best=j===3&&row.tops.R.includes(i)||j===4&&row.tops.K.includes(i);
      const s=x!==0&&Math.abs(x)<(small ? .005 : .00005)?x.toExponential(small?0:2):x.toFixed(small?2:4);
      return '<td title="'+x+'">'+(best?"<strong>"+s+"</strong>":s)+"</td>";
    });
    return '<tr><th scope="row">'+row.choices[i]+'</th>'+cells.join("")+'<td class="trace"><div class="bar"><i class="'+(delta<0?"loss":"gain")+'" style="left:'+(delta<0?50-w:50)+'%;width:'+w+'%"></i></div></td></tr>';
  }).join("");
  put("note","Values are rounded for display. Rankings use exact sums of the stored log probabilities. The slider interpolates scores after the experiment. No intermediate inference was run. These scores describe fixed completions, not generated responses.",
     "页面数值经过舍入，排名按原始对数概率精确求和。滑杆用两端得分做事后插值，中间点未运行模型。实验给预设答案打分，未进行自由生成。");
  by("raw").href=model+".jsonl";
  put("report","Methods & results","方法与结果");put("raw","Raw scores","原始分数");
  put("plan","Frozen plan","实验预案");put("totals","Summary JSON","统计汇总");
}
by("lang").onclick=()=>{zh=!zh;draw();};
window.matchMedia("(max-width:680px)").addEventListener("change",draw);
draw();
