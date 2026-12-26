"use strict";
const {inputs, order, models} = pairingData;
const labels = {qwen:"Qwen2.5 0.5B · INT8", smol:"SmolLM2 360M · INT8", fp:"Qwen2.5 0.5B · FP32"};
const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
let zh = params.has("zh");
let model = Object.hasOwn(models, params.get("model")) ? params.get("model") : "qwen";
let row = inputs[Number(params.get("row")) - 1] ? Number(params.get("row")) - 1 : 4;
let current, picked = null;
let mode = model==="qwen" && row===4 && ["split","ubuntu"].includes(params.get("case")) ?
  params.get("case") : "local";
const tr = (en, cn) => zh ? cn : en;
const item = () => mode==="local" ? models[model][row] : pairingData.cases[mode];
const example = () => model==="qwen" && row===4;
const witness = () => example() ? models.qwen[4].witness : item().witness;
const base = () => witness()?.[0] ?? 0;
const names = set => inputs[row].choices.filter((_,i) => set & (1 << i)).join(" + ");
const tones = ["#127565","#c15224","#5165ad","#9b3876","#80741e","#497188"];
function option(id, name, value) {
  $(id).add(new Option(name, value));
}
for (const key of Object.keys(models)) option("model", labels[key], key);

function translate() {
  document.documentElement.lang = tr("en","zh-CN");
  document.title = tr("Veritas · Swap partners","Veritas · 交换搭档");
  $("lang").textContent = tr("中文","English");
  $("tag").textContent = tr("INFERENCE  /  BATCH SIZE 2","模型推理  /  每批两个候选");
  $("title").textContent = tr("Swap partners. Who wins?","换搭档，谁会赢？");
  $("intro").textContent = tr(
    "Keep the question and ten answers fixed. Score two answers at a time. Try switching which answers share a call.",
    "同一道题，十个候选答案。每次给两个答案一起打分。只换一起计算的搭档，看看排名怎么变。");
  $("modelLabel").textContent = tr("Model","模型版本");
  $("rowLabel").textContent = tr("Question","题号");
  $("example").textContent = tr("Blue vs green","蓝色与绿色示例");
  $("next").textContent = tr("Next winner change →","下一道换首选的题 →");
  $("pairsHeading").textContent = tr("Five paired calls","五次双行调用");
  $("reset").textContent = tr("Reset","重置");
  $("allHeading").textContent = tr("Every fixed-slot pairing","所有固定行号的配对");
  $("wordText").textContent = tr("WORD","候选词");
  $("scoreText").textContent = tr("SCORE","得分");
  $("local").textContent = tr("Windows · original","Windows 原版");
  $("ubuntu").textContent = tr("Ubuntu · original","Ubuntu 原版");
  $("split").textContent = tr("Windows · row-local","Windows 逐行量化");
  $("changeText").textContent = tr("Δ VS START","相比起点");
  $("worst").textContent = tr("Stress-test pairing 1’s winner","查看方案 1 赢家的最差配对");
  $("method").textContent = tr("What do these scores mean?","这些分数怎么算？");
  $("formula").textContent = tr(
    "Each word keeps the same log probability from the shared prefix. We add the log probability of a newline after the word, measured when two words share a call. Higher wins. The 120 assignments reuse 25 measured pairs. Each word stays in its own batch row. The 945 wider assignments use all 45 pairs and allow row changes. These are related schedules on synthetic questions.",
    "每个词从共同前缀得到的对数概率保持不变，再加上和搭档一起计算时，这个词后接换行的对数概率。高分胜出。120 种方案复用 25 个实测词对，每个词始终占同一行。允许换行号后，45 个词对能拼成 945 种方案。它们共用同一批合成题和测量值。");
  $("raw").textContent = tr("Raw scores","原始得分");
  $("tools").textContent = tr("Test your own scores","检查自己的分数");
  $("full").textContent = tr("Results and methods","完整结果与方法");
}

function points(k) {
  const totals = [];
  order[k].forEach((j,i) => {
    const pair = item().scores[5*i+j-5];
    totals[i] = pair[0];
    totals[j] = pair[1];
  });
  return totals;
}
function setup() {
  $("model").value = model;
  $("row").replaceChildren();
  const cn = {color:"颜色", animal:"动物", city:"城市", symbol:"符号"};
  inputs.forEach((q,i) => option("row", (i+1)+" · "+tr(q.domain,cn[q.domain])+" / "+q.person+
    (models[model][i].witness ? "  ↔" : ""), i));
  $("row").value = row;
  $("next").disabled = !models[model].some(e => e.witness);
  $("next").hidden = $("next").disabled;
  const q = inputs[row], d = item();
  $("question").textContent = tr("Read the question · ","查看题目 · ")+q.person+" → "+q.choices[q.correct];
  $("prompt").textContent = q.prompt + q.shared + " ____ ↵";
  $("caseControls").hidden = !example();
  for (const id of ["local","ubuntu","split"]) {
    $(id).setAttribute("aria-pressed",String(mode===id));
    $(id).onclick = () => select("qwen",4,current,id);
  }
  $("caseNote").textContent = ({
    local: tr("On Windows, blue and green trade places. Keep this pairing and try the other two runs.",
      "在 Windows 原版上，blue 和 green 会互换排名。切换上面的运行环境，保留当前配对作比较。"),
    ubuntu: tr("This Ubuntu run picked gray every time. The prefix scores already differed before pairing.",
      "这次 Ubuntu 复测始终选 gray。两台主机在配对前的前缀打分就已不同。"),
    split: tr("With separate INT8 projections for each row, green always won on this question. Only question 5 was retested here.",
      "INT8 投影改成逐行计算后，green 在这道题中始终第一。这里仅复测第 5 题。")
  })[mode];
  $("raw").href = mode==="local" ? model + ".jsonl" : mode==="ubuntu" ? "ubuntu-q5.json" : "row-q5.json";
  $("left").replaceChildren();
  $("right").replaceChildren();
  for (let i=0;i<5;i++) {
    const a = document.createElement("div"), b = document.createElement("button");
    a.textContent = q.choices[i];
    b.textContent = q.choices[i+5];
    b.onclick = () => pick(i+5);
    $("left").append(a);
    $("right").append(b);
  }
  const groups = [...new Set(d.top)];
  const color = mask => tones[groups.indexOf(mask) % tones.length];
  $("legend").replaceChildren();
  for (const mask of groups) {
    const label = document.createElement("span");
    label.style.setProperty("--tone",color(mask));
    label.textContent = names(mask)+" · "+d.top.filter(x=>x===mask).length+" / 120";
    $("legend").append(label);
  }
  $("cells").replaceChildren();
  d.top.forEach((mask,k)=>{
    const cell = document.createElement("button");
    cell.title = tr("Pairing ","方案 ")+(k+1)+" · "+names(mask);
    cell.setAttribute("aria-label",cell.title);
    cell.style.setProperty("--tone",color(mask));
    cell.onclick = () => show(k);
    cell.onkeydown = event => {
      const width = getComputedStyle($("cells")).gridTemplateColumns.split(" ").length;
      const moves = {ArrowLeft:k-1,ArrowRight:k+1,ArrowUp:k-width,ArrowDown:k+width,
                     Home:0,End:order.length-1};
      if (!Object.hasOwn(moves,event.key)) return;
      event.preventDefault();
      const index = Math.max(0, Math.min(order.length-1,moves[event.key]));
      show(index);
      $("cells").children[index].focus();
    };
    $("cells").append(cell);
  });
  const changed = models[model].filter(d=>d.witness).length;
  $("total").textContent = mode==="local" ? tr(changed+"/80 change winner",changed+"/80 题换首选") : tr("Q5 · FOLLOW-UP","第 5 题 · 补测");
  $("summary").textContent = tr("Click a square or use the arrow keys to replay a pairing. Color identifies the winner.",
    "每个方块是一种方案，颜色表示第一名。点击方块或用方向键查看对应的五个词对。");
  $("exchange").textContent = tr(d.swaps+" of 600 single exchanges change the winning set.",
    "600 种单次搭档交换里，"+d.swaps+" 种改变了第一名集合。");
  const expanded = d.expanded.map(v=>v.choices.map(i=>q.choices[i]).join(" + ")+" × "+v.n).join(" · ");
  $("extra").textContent = tr("Allow slot changes (945) → ","允许换行号的 945 种方案 → ")+expanded;
}

function drawPairs() {
  const q = inputs[row], d = item(), mask = d.top[current];
  const selected = order[current];
  const svg = document.querySelector("#matrix svg");
  svg.replaceChildren();
  selected.forEach((j,i)=>{
    const path = document.createElementNS("http://www.w3.org/2000/svg","path");
    const y = 25+i*50, end = 25+(j-5)*50;
    path.setAttribute("d","M 0 "+y+" C 43 "+y+" 57 "+end+" 100 "+end);
    path.setAttribute("fill","none");
    path.setAttribute("stroke", j===picked ? "#c05224" : j!==order[base()][i] ? "#097c71" : "#a9bcbf");
    path.setAttribute("stroke-width", j===picked || j!==order[base()][i] ? 3.6 : 2);
    path.setAttribute("vector-effect","non-scaling-stroke");
    svg.append(path);
    const a = $("left").children[i], b = $("right").children[j-5];
    a.classList.toggle("top", Boolean(mask & 1<<i));
    b.classList.toggle("top", Boolean(mask & 1<<j));
    b.setAttribute("aria-pressed", String(j===picked));
    b.setAttribute("aria-label",q.choices[j]+tr(" paired with "," 当前搭档 ")+q.choices[i]);
    a.title = q.choices[i]+" · "+q.choices[j];
  });
  $("guide").textContent = picked===null ?
    tr("Pick two words on the right to swap their partners.","点右列两个词，交换它们的搭档。") :
    tr("Pick another word, or tap "+q.choices[picked]+" to cancel.","再选一个词，或再次点 "+q.choices[picked]+" 取消。");
}
function pick(j) {
  if (picked===null || j===picked) {
    picked = picked===null ? j : null;
    drawPairs();
    return;
  }
  const next = order[current].map(v=> v===j ? picked : v===picked ? j : v);
  show(order.findIndex(s=>s.every((value,i)=>value===next[i])));
}
function show(k) {
  current = k;
  picked = null;
  const q = inputs[row], d = item(), mask = d.top[k];
  const start = base(), before = points(start), after = points(k);
  $("order").textContent = tr("No. ","方案 ")+(k+1)+" / 120";
  const pair = witness();
  const targetPair = pair && k===pair[1] ? start : pair?.[1];
  const action = pair ? tr("Show pairing ","切换到方案 ")+(targetPair+1) :
    tr("Swap first two partners","交换前两组搭档");
  $("reset").disabled = k===start;
  $("swap").textContent = action;
  $("swap").onclick = () => {
    if (pair) show(targetPair);
    else { picked=order[k][0]; pick(order[k][1]); }
  };
  drawPairs();
  const win = document.createElement("strong"), target = document.createElement("span");
  win.textContent = names(mask);
  target.textContent = tr("Answer key · ","正确答案 · ")+q.choices[q.correct];
  $("winning").replaceChildren(tr("Top","第一名"), win, target);
  $("ranking").replaceChildren();
  const ranked = q.choices.map((_,i)=>i).sort((a,b)=>after[b]-after[a]);
  ranked.forEach((i,rank)=>{
    const li = document.createElement("li"), delta = after[i]-before[i];
    if (mask & 1<<i) li.className = "top";
    const change = delta===0 ? "—" : (delta>0?"+":"")+(Math.abs(delta)<1e-5 ? delta.toExponential(1) : delta.toFixed(5));
    for (const [tag,value] of [["small",rank+1],["b",q.choices[i]],["span",after[i].toFixed(6)],["em",change]]) {
      const el = document.createElement(tag);
      el.textContent = value;
      if(tag==="em" && delta) el.className = delta>0?"up":"down";
      li.append(el);
    }
    $("ranking").append(li);
  });
  $("note").textContent = tr("Log score in nats · Δ from pairing ","单位为纳特 · 相比方案 ")+(start+1)+
    tr(" · Solo winner: "," · 单条推理第一名 ")+d.solo.map(i=>q.choices[i]).join(" + ");
  Array.from($("cells").children).forEach((b,i)=>{
    b.tabIndex = i===current ? 0 : -1;
    b.setAttribute("aria-pressed",String(i===current));
  });
  try {
    history.replaceState(null,"","?"+tr("en","zh")+"&model="+model+"&row="+(row+1)+"&pair="+(k+1)+(mode==="local"?"":"&case="+mode));
  } catch { /* Local file viewers may disable history. */ }
}
function select(name, index, k, source="local") {
  mode = source;
  model = name;
  row = index;
  setup();
  show(k ?? base());
}
$("lang").onclick = () => { zh=!zh; translate(); select(model,row,current,mode); };
$("model").onchange = () => select($("model").value,row);
$("row").onchange = () => select(model,Number($("row").value));
$("example").onclick = () => select("qwen",4);
$("reset").onclick = () => show(base());
$("worst").onclick = () => show(item().worst);
$("next").onclick = () => {
  for(let i=1;i<=inputs.length;i++){
    const target=(row+i)%inputs.length;
    if(models[model][target].witness) return select(model,target);
  }
};
translate();
const pair = Number(params.get("pair"))-1;
select(model,row,order[pair] ? pair : null,mode);
