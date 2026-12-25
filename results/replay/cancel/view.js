(()=>{
"use strict";
const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const zh = params.has("zh");
const t = (en, cn) => zh ? cn : en;
const set = (key, text) => $(key).textContent = text;
const ids = Array.from({length:10}, (_,i) => i);
const fmt = x => x.toFixed(4).replace("-", "−");
const top = (d, k) => ids.filter(i => d.ranks[k][i] === 1);
const names = {
  J:t("All targets","全部目标"), S:t("Last two","末两项"), R:t("Reference","前缀参考")
};
function menu(key, items, selected) {
  $(key).replaceChildren(...items.map(([v, label]) => new Option(label, v)));
  if (items.some(([v]) => v === selected)) $(key).value = selected;
}
document.documentElement.lang = t("en","zh-CN");
set("title",t("Can the same eleven tokens cancel?","相同的 11 个 token，能约掉吗？"));
document.title = $("title").textContent+" · Veritas";
set("lead", t("Take ten answers that differ only in the last digit. Rank them once with every target and again with just the final digit and newline. Click a prompt to see which digits trade places.",
"十个候选答案只有最后一位不同。先按所有目标打分，再只算末位和换行。点击下方提示编号，查看哪些数字交换了名次。"));
for (const [id, en, cn] of [
 ["source","Methods","实验方法"],["language","中文","English"],["export","CPU export","CPU 模型"],
 ["scale","Scale estimation","量化范围"],["metric","Compare scores","比较得分"],
 ["same","No reversal","无换序"],["swap","Rank reversal","候选换序"],["change","New top set","首选变化"],
 ["focus","Compare two digits","比较两位数字"],["all","All scores by digit","查看每一位数字的得分"],
 ["totals","Totals","全部统计"],["plan","Study plan","采集前方案"]
]) set(id,t(en,cn));
for (const [id,en,cn] of [["prev","Previous","上一条"],["next","Next","下一条"],["a","First digit to compare","候选甲"],["b","Second digit to compare","候选乙"]])
  $(id).setAttribute("aria-label",t(en,cn));
for (const id of ["a","b"]) menu(id,ids.map(i=>[String(i),String(i)]));
let rows, current, d, keys, pair, model, arm;
function setup() {
  model = $("model").value;
  rows = trials[model];
  menu("arm",model==="fp" ? [["full",t("FP32 control","全精度对照")]] :
    [["full",t("All inputs","全部输入")],["limited",t("Exclude final digit","排除末位")]],params.get("arm"));
  arm = $("arm").value;
  $("arm").disabled = model==="fp";
  const metrics = arm==="full" ? ["JS","JR","SR"] : ["JS"];
  menu("compare", metrics.map(k=>[k,k[0]+" "+names[k[0]]+" → "+k[1]+" "+names[k[1]]]),params.get("compare"));
  $("compare").disabled = arm!=="full";
  keys = $("compare").value;
  const info = r => r[arm].pairs[keys];
  const swaps = rows.filter(r => info(r).swaps.length);
  const changes = rows.filter(r => info(r).changed);
  set("gridTitle", t(rows.length+" prompts",rows.length+" 条提示"));
  set("stats", t(swaps.length+" with reversals · "+changes.length+" top changes",
                 swaps.length+" 条出现换序 · "+changes.length+" 条首选变化"));
  $("grid").replaceChildren(...rows.map((r,i)=>{
    const btn = document.createElement("button");
    btn.className = info(r).changed ? "winner" : info(r).swaps.length ? "move" : "";
    btn.type = "button";
    btn.textContent = r.index;
    btn.title = r.expected+" · "+r.position+"% · "+info(r).swaps.length+"/45";
    btn.setAttribute("aria-label",t("Prompt ","提示 ")+r.index+" · "+btn.title+
      (info(r).changed ? t(" · new top set"," · 首选变化") : ""));
    btn.onclick = () => select(i);
    return btn;
  }));
  $("raw").href=model+".jsonl";
  $("more").hidden=model!=="fp";
  set("raw",model==="fp"?t("Original 4","原定 4 条"):"JSONL");
  set("more",t("Additional 64","追加 64 条"));
  $("totals").href=model==="fp"?"precision.json":"summary.json";
  const chosen=rows.find(r=>r.index===Number(params.get("row"))) || changes[0] || swaps[0] || rows[0];
  select(rows.indexOf(chosen),true);
}
function select(i, restore=false) {
  current=(i+rows.length)%rows.length;
  const r=rows[current];
  d=r[arm];
  pair=d.pairs[keys];
  [...$("grid").children].forEach((el,j)=>el.setAttribute("aria-pressed", String(j===current)));
  set("case","#"+r.index+"  ·  "+r.expected+"  ·  "+r.position+"%");
  if (model==="fp") $("case").append([1,2,67,68].includes(r.index) ?
    t(" · Original"," · 原定") : t(" · Follow-up"," · 追加"));
  const [x,y]=keys;
  const winners=k=>top(d,k).join("/");
  set("detail",t("Top digit ","首选 ")+winners(x)+" → "+winners(y)+
      t("   ·   Correct digit ","   ·   正确末位 ")+r.truth+
      t(" ranks "," 排名 ")+d.ranks[x][r.truth]+" → "+d.ranks[y][r.truth]+
      t("   ·   Strict reversals ","   ·   严格换序 ")+pair.swaps.length+"/45");
  $("heads").innerHTML=[x,y].map(k=>"<span>"+k+" · "+names[k]+"</span>").join("");
  const first=top(d,x)[0], second=top(d,y)[0];
  let best=first!==second ? [first,second] : pair.swaps[0] || [first,d.ranks[x].indexOf(2)];
  if (best[1]<0) best=[0,1];
  if (restore && /^[0-9]{2}$/.test(params.get("pair")||"")) {
    const [a,b]=params.get("pair").split("").map(Number);
    if (a!==b) best=[a,b];
  }
  $("a").value=best[0];
  $("b").value=best[1];
  const cols=arm==="full"?["C","J","S","R","P"]:["C","J","S"];
  $("data").innerHTML="<thead><tr><th>#</th>"+cols.map(k=>"<th>"+k+"</th>").join("")+
    "</tr></thead><tbody>"+ids.map(i=>"<tr><th>"+i+"</th>"+
    cols.map(k=>"<td>"+fmt((k==="C"?d.C:d.scores[k])[i])+"</td>").join("")+"</tr>").join("")+"</tbody>";
  set("explain",t("C sums the eleven shared targets. S scores the digit and newline. J = C + S. ",
                   "C 是 11 个相同目标的得分之和。S 只算末位和换行。J = C + S。")+
    (arm==="full" ? t("P scores the digit from one shared call. R adds the original newline score to P. ",
                        "P 是单独运行共同前缀得到的末位分数。R 是 P 加上原来的换行分数。") :
     t("Only the scale calculation excludes the last input. All positions are still processed. ",
       "仅计算量化范围时排除最后一个输入，仍对全部位置做推理。"))+
    t("Higher scores win. Differences use natural logs. Display rounded. ",
      "自然对数得分越大越优，显示值经舍入。")+
    t("Distinct shared logit blocks ","共同部分有 ")+d.shared+t(" of 10."," 种不同的原始输出，共 10 组。"));
  set("sweep",t("Move the scoring boundary · exploratory","逐位移动计分起点 · 探索性分析"));
  set("how", t("Each tile shows the number of skipped targets above the winning digit. Start at J and stop at S. A color change marks a different winner from the preceding tile.",
               "上排是跳过的共同目标数，下排是此时的首选末位。从 J 走到 S，橙色标记与前一格首选不同的位置。"));
  const c=d.cuts;
  $("path").innerHTML=c.tops.map((digits,i)=>{
    const cls=i && digits.join()!==c.tops[i-1].join() ? "shift" : "";
    return '<span class="'+cls+'"><small>'+i+'</small><b>'+digits.join("/")+'</b></span>';
  }).join("");
  set("bound",t("Top two S scores differ by ","S 前两名分差为 ")+fmt(c.gap)+
    t(". The range of C is ","，C 的极差为 ")+fmt(d.spread)+
    (c.certified ? t(". The gap exceeds the range, so adding C cannot change the winner at the endpoint.",
                      "。分差大于极差，加回全部 C 后首选必然相同。") :
                   t(". The range alone cannot settle whether J and S agree.",
                      "。仅凭极差无法判断 J 和 S 的首选是否相同。")));
  render();
}
function render() {
  const a=Number($("a").value), b=Number($("b").value);
  for (const id of ["a","b"]) for (const opt of $(id).options)
    opt.disabled=Number(opt.value)===(id==="a"?b:a);
  const [x,y]=keys;
  const order=k=>ids.slice().sort((i,j)=>d.ranks[k][i]-d.ranks[k][j] || i-j);
  const left=order(x), right=order(y);
  const colored=i=>i===a?"#a53a1e":i===b?"#006658":"#677c8e";
  let paths="", labels="";
  for (const i of ids.filter(v=>v!==a&&v!==b).concat([a,b])) {
    const u=20+left.indexOf(i)*30, v=20+right.indexOf(i)*30, color=colored(i);
    const highlight=i===a||i===b;
    paths+='<path d="M48 '+u+' C154 '+u+',206 '+v+',312 '+v+'" fill="none" stroke="'+
        (highlight?color:"#c9d5da")+'" stroke-width="'+(highlight?4:1.6)+'"'+
        (i===b?' stroke-dasharray="8 3"':'')+'/>';
    for (const [cx,cy] of [[30,u],[330,v]])
      labels+='<circle cx="'+cx+'" cy="'+cy+'" r="12" fill="'+(highlight?color:"#ecf1f3")+'"/>'+
        '<text x="'+cx+'" y="'+(cy+5)+'" font-weight="700" font-size="15" fill="'+
        (highlight?"white":"#374958")+'" text-anchor="middle">'+i+'</text>';
  }
  $("chart").innerHTML=paths+labels;
  $("chart").setAttribute("aria-label",x+" "+left.join(", ")+" → "+y+" "+right.join(", "));
  $("cols").innerHTML="<tr><th>"+t("Term","得分")+"</th><th>"+a+"</th><th>"+b+"</th><th>Δ</th></tr>";
  const cols=keys==="JS"?["C","S","J"]:[x,y];
  $("body").innerHTML=cols.map(k=>{
    const v=k==="C"?d.C:d.scores[k];
    return "<tr><th>"+k+"</th><td>"+fmt(v[a])+"</td><td>"+fmt(v[b])+"</td><td>"+fmt(v[a]-v[b])+"</td></tr>";
  }).join("");
  const sign=k=>Math.sign(d.ranks[k][b]-d.ranks[k][a]);
  const winner=k=>sign(k)===0?t("tie","平局"):sign(k)>0?a:b;
  set("finding",x+" → "+y+"   ·   "+winner(x)+" → "+winner(y)+"   ·   "+
    (sign(x)*sign(y)<0?t("Reversal","发生换序"):t("No reversal","无严格换序")));
  params.set("model",model);params.set("arm",arm);params.set("compare",keys);
  params.set("row",rows[current].index);params.set("pair",String(a)+b);
  const lang=new URLSearchParams(params);
  lang.delete(zh?"zh":"en"); lang.set(zh?"en":"zh","");
  $("language").href="?"+lang;
  if (location.protocol!=="file:") history.replaceState(null,"","?"+params);
}
if (["qwen","smol","fp"].includes(params.get("model"))) $("model").value=params.get("model");
for (const id of ["model","arm","compare"]) $(id).onchange=()=>{
  params.set(id,$(id).value);
  params.delete("pair");
  if (id==="model") params.delete("row");
  setup();
};
$("prev").onclick=()=>select(current-1);
$("next").onclick=()=>select(current+1);
$("a").onchange=$("b").onchange=render;
setup();

})();
