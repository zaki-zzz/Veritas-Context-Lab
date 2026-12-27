/* Local, synchronous controls. Only constant markup and numeric model records enter HTML. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const R = VeritasReplay, D = VeritasTables;
  const net = D.synthetic;
  const params = new URLSearchParams(location.search);
  const lang = params.get("lang");
  let zh = lang ? lang==="zh" : navigator.language.startsWith("zh");
  let layers = params.get("view")==="layers";
  let source = params.get("model")==="fp32" ? "fp32" : "int8";
  const question = Number(params.get("item"))-1;
  let item = Number.isInteger(question) && D.items[question] ? question : 61;
  let size = net.batches.includes(Number(params.get("batch"))) ? Number(params.get("batch")) : 6;
  const row = Number(params.get("row"))-1;
  let target = Number.isInteger(row) && net.rows[row] ? row : 1;
  let audit, schedule, columns, places, records, selected, witness;
  const scans = {}, groups = {};
  const tr = (en,cn) => zh ? cn : en;
  const letter = i => String.fromCharCode(i+65);
  const pad = i => String(i).padStart(3,"0");
  const rowId = i => "R"+String(i+1).padStart(2,"0");
  const ratio = (n,d) => Number(n)/Number(d);
  const show = (n,d) => {
    const v=ratio(n,d);
    return v!==0 && Math.abs(v)<0.00005 ? v.toExponential(2) : v.toFixed(4);
  };
  const sign = (n,d) => (n>0n?"+":"")+show(n,d);
  function opt(value, label, active) {
    return `<option value="${value}" ${active?"selected":""}>${label}</option>`;
  }
  function updateURL() {
    const view = layers ? {view:"layers",batch:size,row:target+1,trace:selected+1,example:witness+1}
                        : {item:item+1,model:source,schedule:schedule+1};
    const query = new URLSearchParams({lang:zh?"zh":"en", ...view});
    // Some file viewers prevent history updates. They can still replay.
    try {history.replaceState(null, "", "?"+query.toString());} catch {}
  }
  function staticText() {
    document.documentElement.lang = zh?"zh":"en";
    for (const node of document.querySelectorAll("[data-zh]")) {
      node.dataset.en ??= node.textContent;
      node.textContent = tr(node.dataset.en,node.dataset.zh);
    }
    $("lang").textContent = tr("中文","English");
    $("lang").lang = tr("zh","en");
    document.querySelector(".readout").setAttribute("aria-label",tr("Selection","当前选择"));
    for (const key of ["pairs","layers"]) {
      $(key).setAttribute("aria-current", layers===(key==="layers")?"page":"false");
    }
    document.title = (layers?tr("Layer maxima","逐层极值"):tr("Pairing decisions","配对决策"))+" · Veritas";
  }

  function sweep() {
    if (scans[source]) return scans[source];
    return scans[source]=D.items.map(entry => {
      const a=R.examine(entry[source]);
      return {losses:a.losses, missed:a.losses>0 && !a.fixed};
    });
  }
  function pairPage(useLink=false, keep=false) {
    const data = D.items[item];
    audit=R.examine(data[source]);
    const a=audit, name=letter(a.leader);
    const linked = Number(params.get("schedule"))-1;
    if (!keep) schedule = useLink && Number.isInteger(linked) && R.orders[linked] ? linked : a.worst;
    $("context").textContent=tr("Calibration","校准集")+" / MMLU-Pro · Qwen2.5-0.5B-Instruct";
    $("title").textContent = tr(`Can ${name} lose the lead?`,`首选 ${name} 会被反超吗？`);
    $("description").textContent = tr(
      `The nine rounds cover every pair. ${name} loses in ${a.fixed} of those rounds and in ${a.losses} of all 945 pairings.`,
      `固定九轮覆盖了全部 45 对。${name} 在九轮中落败 ${a.fixed} 次，在全部 945 套配对中落败 ${a.losses} 次。`);
    $("controls").innerHTML=`<label>${tr("Question","题目")}
        <select id="item">${D.items.map((_,i)=>opt(i, pad(i+1)+" / 200",i===item)).join("")}</select></label>
      <div class="control">${tr("Precision","模型精度")}<div class="segments">
        ${["int8","fp32"].map(k=>`<button id="${k}" aria-pressed="${source===k}">${k.toUpperCase()}</button>`).join("")}
      </div></div>`;
    $("chartTitle").textContent = tr(`Pairings by ${name}’s partner`,`按 ${name} 的搭档分组`);
    $("chartId").textContent = `ID ${data.qid}  /  K = 10`;
    $("diagram").innerHTML=`<div class="legend">
      <span><i class="symbol hold">•</i>${tr("Holds","保持领先")}</span>
      <span><i class="symbol fail">−</i>${tr("Loses","被反超")}</span>
      <span><i class="symbol wheel"></i>${tr("Fixed round","固定轮转")}</span>
      <span><i class="symbol picked"></i>${tr("Selected","当前选择")}</span>
      ${a.ties?`<span>× ${tr("Tie","并列")}</span>`:""}</div>
      <svg id="map" role="slider" aria-label="${tr("Pairing map","配对图")}" aria-valuemin="1" aria-valuemax="945"
        tabindex="0" viewBox="0 0 720 238"></svg>
      <p class="caption">${tr("Each column has 105 pairings. Counts below show losses. Pick a mark or use the arrow keys.",
         "每列 105 套配对，底部为落败次数。点选标记或用方向键切换。")}</p>`;
    draw();
    $("actionbar").className="pair-controls";
    $("actionbar").innerHTML=`<div class="steps">
       <button id="prev" aria-label="${tr("Previous pairing","上一套配对")}">←</button>
       <select id="position" aria-label="${tr("Pairing number","配对编号")}">
        ${R.orders.map((_,i)=>opt(i,"#"+pad(i+1),i===schedule)).join("")}
       </select><button id="nextPoint" aria-label="${tr("Next pairing","下一套配对")}">→</button></div>
       <button id="initial">${tr("Initial","初始配对")}</button>
       <button id="round">${tr("Next round","下一轮")}</button>
       <button class="primary" id="worst">${tr("Worst margin","最差分差")}</button>`;
    const all=sweep();
    const missed=all.filter(x=>x.missed).length;
    const events=all.filter(x=>x.losses).length;
    $("lower").innerHTML=`<div class="section-heading"><h2>${tr("All 200 calibration questions","全部 200 道校准题")}</h2>
       ${missed ? `<button id="next">${tr("Next missed case →","下一个漏检题 →")}</button>` : ""}
      </div><div class="cohort">
       ${all.map(({losses,missed},i) => {
         const label=`${tr("Question","题号")} ${i+1} · ${losses}/945 ${tr("losses","落败")}${missed?tr(" · missed"," · 漏检"):""}`;
         return `<button id="q${i}" data-item="${i}" title="${label}" aria-label="${label}"
           ${i===item?'aria-current="true"':'tabindex="-1"'} class="${missed?"miss":losses?"event":""}">${missed?"!":losses?"−":"·"}</button>`;
       }).join("")}</div>
      <div class="legend">
        <span>· ${tr("No strict loss","无严格落败")} ${200-events}</span>
        <span>− ${tr("Loss found in nine rounds","九轮已发现")} ${events-missed}</span>
        <span class="miss-key">! ${tr("Missed in nine rounds","九轮漏检")} ${missed}</span>
        <span>${tr("Selected","当前题目")} #${pad(item+1)}</span>
      </div>`;
    choose(schedule);
  }

  function draw() {
    const a=audit;
    places=[];
    let svg=`<defs>
      <circle id="positive" r="2.55" fill="#66847a"/>
      <g id="negative"><rect x="-3.8" y="-3.8" width="7.6" height="7.6" fill="#993609"/>
        <path d="M-2 0 H2" stroke="#fff" stroke-width="1.5"/></g>
      <path id="tie" d="M-3 -3L3 3 M-3 3L3 -3" stroke="#142825" stroke-width="1.8"/>
      </defs>`;
    columns=a.columns.map((ids,i)=>({ids,i})).filter(c=>c.ids.length);
    columns.forEach(({ids,i},g)=>{
      const x=40+g*80;
      const count=ids.filter(m=>a.gaps[m]<0n).length;
      svg+=`<rect x="${x-37}" y="34" width="74" height="170" rx="6" fill="#f1f4f0"/>
        <text class="column" x="${x}" y="23">${letter(i)}</text>
        <text class="count ${count?"marked":""}" x="${x}" y="229">${count}</text>`;
      ids.forEach((m,j)=>{
        const px=x-28.5+9.5*(j%7), py=44+10.7*Math.floor(j/7);
        places[m]={x:px,y:py,group:g,pos:j};
        if (R.wheel.includes(m)) svg+=`<rect x="${px-4.6}" y="${py-4.6}" width="9.2" height="9.2" fill="white" stroke="#142825" stroke-width="1.8"/>`;
        const symbol=a.gaps[m]<0n?"negative":a.gaps[m]===0n?"tie":"positive";
        svg+=`<use href="#${symbol}" x="${px}" y="${py}"/>`;
      });
    });
    $("map").innerHTML=svg+`<path id="marker" fill="none" stroke="#0052a6" stroke-width="2.6" d="M0 -9 L9 0 0 9 -9 0Z"/>`;
    $("map").onclick=event=>{
      const box=$("map").getBoundingClientRect();
      const x=720*(event.clientX-box.left)/box.width, y=238*(event.clientY-box.top)/box.height;
      const group=Math.min(8,Math.max(0,Math.floor(x/80)));
      const col=Math.max(0,Math.min(6,Math.round((x-11.5-group*80)/9.5)));
      const row=Math.max(0,Math.min(14,Math.round((y-44)/10.7)));
      choose(columns[group].ids[7*row+col]);
    };
    $("map").onkeydown=event=>{
      const {group,pos}=places[schedule], x=group*7+pos%7, y=Math.floor(pos/7);
      const at=(i,j)=>columns[Math.floor(i/7)].ids[j*7+i%7];
      const options={ArrowLeft:at((x+62)%63,y),ArrowRight:at((x+1)%63,y),
        ArrowUp:at(x,(y+14)%15), ArrowDown:at(x,(y+1)%15), Home:0, End:944};
      if (Object.hasOwn(options,event.key)) {event.preventDefault(); choose(options[event.key]);}
    };
  }
  function choose(m) {
    schedule=m;
    const a=audit, gap=a.gaps[m], name=letter(a.leader), rival=letter(a.rivals[m]);
    const status=gap<0n?tr(`${rival} beats ${name}`,`${rival} 反超 ${name}`):gap===0n?tr("Tie","并列"):tr(`${name} leads`,`${name} 领先`);
    const {x,y}=places[m], r=R.wheel.indexOf(m);
    $("marker").setAttribute("transform",`translate(${x} ${y})`);
    $("position").value=String(m);
    $("map").setAttribute("aria-valuenow",m+1);
    $("map").setAttribute("aria-valuetext",`#${m+1}, ${status}, ${sign(gap,a.unit)}`);
    const detail=m===0?tr("Initial pairing","初始配对"):gap===a.gaps[a.worst]?tr("Worst margin","最差分差"):tr("Selected","所选配对");
    const cell=i=>`<td class="${i===a.leader?"leader":i===a.rivals[m]?"rival":""}"><strong>${letter(i)}</strong> ${show(a.score(m,i),a.unit)}</td>`;
    const leadPair=R.orders[m].find(pair=>pair.includes(a.leader));
    const rivalPair=R.orders[m].find(pair=>pair.includes(a.rivals[m]));
    const tag=pair=>pair.map(letter).join("–");
    const compared=tag(leadPair)+(rivalPair===leadPair?"":" / "+tag(rivalPair));
    $("details").innerHTML=`<div class="dark">
      <div class="paneltop"><span>${detail}</span><span class="mono">#${pad(m+1)} / 945</span></div>
      <div class="metric"><span class="figure">${sign(gap,a.unit)} <small>nat</small></span><span class="flag">${status}</span></div>
      <p>${compared} · ${r===-1?tr("Outside the nine rounds","不在固定九轮内"):tr("Fixed round ","固定轮次 ")+(r+1)}</p></div>
      <table class="pairs"><thead><tr><th>${tr("Pair","配对")}</th><th>${tr("First row","第一行")}</th><th>${tr("Second row","第二行")}</th></tr></thead>
      <tbody>${R.orders[m].map(([i,j],idx)=>`<tr><td>${idx+1}</td>${cell(i)}${cell(j)}</tr>`).join("")}</tbody></table>
      <details class="meta"><summary>${tr("Exact margin","精确分差")}</summary>
       <code>${R.rational(gap,a.unit)}</code><br>${tr("Initial leader minus strongest rival. Higher is better.","初始首选得分减去最强对手得分，越大越好。")}</details>`;
    $("notice").textContent="";
    updateURL();
  }

  function layerPage(useLink=false,keep=false) {
    groups[size] ??= R.subsets(net,size);
    records = R.traces(groups[size],target);
    const requested=Number(params.get("trace"))-1, ex=Number(params.get("example"))-1;
    if (!keep) {
      selected = useLink && Number.isInteger(requested) && records[requested] ? requested : 0;
      witness = useLink && Number.isInteger(ex) && records[selected].witnesses[ex] ? ex : 0;
    }
    const n=records.reduce((s,c)=>s+c.witnesses.length,0);
    $("context").textContent=tr("Synthetic experiment · 12 inputs / 3 layers / UINT8","合成实验 · 12 行输入 / 三层 / UINT8");
    $("title").textContent=tr("Which maxima can coexist?","哪些极值能同时出现？");
    $("description").textContent=tr(
      `${n} batches contain ${rowId(target)}. They produce ${records.length} distinct sequences of layer maxima. Select a sequence to inspect a batch that realizes it.`,
      `包含 ${rowId(target)} 的 ${n} 个批次能产生 ${records.length} 种逐层极值序列。点选一条序列，查看同时达到三个极值的批次。`);
    $("controls").innerHTML=`<label>${tr("Target row","目标行")}<select id="target">
       ${net.rows.map((_,i)=>opt(i,rowId(i),target===i)).join("")}</select></label>
       <label>${tr("Batch size","批大小")}<select id="size">${net.batches.map(i=>opt(i,"B = "+i,size===i)).join("")}</select></label>`;
    $("chartTitle").textContent=tr("Attainable maxima","可达的逐层极值");
    $("chartId").textContent=`${rowId(target)} · B = ${size}`;
    $("diagram").innerHTML=`<p class="caption">${tr("Ordered by the target’s final score, from low to high. The same rows pass through all three layers.",
      "按目标行最终得分从低到高排序。同一批输入依次经过三层。")}</p>
      <div class="trace-scroll"><table><thead><tr><th>#</th><th>L1</th><th>L2</th><th>L3</th>
      <th>${tr("Score","得分")}</th><th>${tr("Batches","批次")}</th></tr></thead><tbody>
      ${records.map((r,i)=>`<tr data-record="${i}"><td><button id="trace${i}" aria-label="${tr("Sequence","序列")} ${i+1}">${pad(i+1)}</button></td>
        ${r.witnesses[0].steps.map(s=>`<td>${ratio(s.high,s.den).toFixed(2)}</td>`).join("")}
        <td>${show(r.sum,r.den)}</td><td>${r.witnesses.length}</td></tr>`).join("")}
      </tbody></table></div>`;
    $("actionbar").className="layer-controls";
    $("actionbar").innerHTML=`<button id="low">${tr("Lowest score","最低得分")}</button>
      <button id="high">${tr("Highest score","最高得分")}</button>
      <div class="steps"><button id="previousBatch" aria-label="${tr("Previous batch","上一批")}">←</button>
        <span id="counter" class="mono"></span>
        <button id="nextBatch" aria-label="${tr("Next batch","下一批")}">→</button></div>`;
    $("lower").innerHTML=`<div class="section-heading"><h2>${tr("Choose a target row","选择目标行")}</h2>
      <span class="caption">${tr("Underlined rows belong to this batch.","下方加粗边框标出当前批次成员。")}</span></div>
      <div class="samples">${net.rows.map((r,i)=>`<button id="sample${i}" data-target="${i}" aria-pressed="${i===target}">${rowId(i)}  [${r.join(", ")}]</button>`).join("")}</div>`;
    selectBatch(selected,witness);
  }
  function selectBatch(index,n) {
    selected=index;
    witness=n;
    const entry=records[index], r=entry.witnesses[n], pos=r.batch.indexOf(target);
    document.querySelectorAll("tr[data-record]").forEach((tr,i)=>{
      tr.toggleAttribute("aria-current", i===index);
      if (i===index) tr.setAttribute("aria-current","true");
      tr.querySelector("button").setAttribute("aria-pressed",String(i===index));
    });
    const list = document.querySelector(".trace-scroll"), line=$("trace"+index);
    const offset = line.getBoundingClientRect().top-list.getBoundingClientRect().top;
    if (offset<34 || offset>list.clientHeight-34) list.scrollTop+=offset-list.clientHeight/2;
    document.querySelectorAll("[data-target]").forEach((b,i)=>b.classList.toggle("member",r.batch.includes(i)));
    const count=entry.witnesses.length;
    $("previousBatch").disabled=$("nextBatch").disabled=count===1;
    $("counter").textContent=tr("Batch ","批次 ")+(n+1)+" / "+count;
    $("details").innerHTML=`<div class="dark">
      <div class="paneltop"><span>${tr("Final score","最终得分")} · ${rowId(target)}</span>
        <span class="mono">#${pad(index+1)} / ${records.length}</span></div>
      <div class="metric"><span class="figure">${show(entry.sum,entry.den)}</span></div>
      <p>${tr("Exact","精确值")} · ${R.rational(entry.sum,entry.den)}</p></div>
      <div class="meta">${tr("Rows in this batch","本批输入行")}
        <div class="batch">${r.batch.map(i=>`<b class="${i===target?"target":""}">${rowId(i)}</b>`).join("")}</div></div>
      <table><thead><tr><th>${tr("Layer","层")}</th><th>${tr("Maximum","极值")}</th>
      <th>${tr("Reached by","达到极值的行")}</th></tr></thead><tbody>
      ${r.steps.map((s,i)=>`<tr><td>L${i+1}</td><td>${show(s.high,s.den)}</td>
       <td>${s.donors.map(rowId).join(" ")}</td></tr>`).join("")}</tbody></table>
      <details class="meta"><summary>${tr("Exact maxima & target codes","精确极值与目标行量化码")}</summary>
      ${r.steps.map((s,i)=>`<div><code>L${i+1} · ${s.peak} → [${s.codes[pos].join(", ")}]</code></div>`).join("")}</details>`;
    $("notice").textContent="";
    updateURL();
  }

  function render(useLink=false,keep=false) {
    const focus = document.activeElement.id;
    staticText();
    if (layers) layerPage(useLink,keep);
    else pairPage(useLink,keep);
    const path=layers?"LAYER-TRACES.md":"FREQUENCY.md";
    const hash=D.archives[layers?"layers":source];
    const repo="https://github.com/zaki-zzz/Veritas-Context-Lab/blob/main/";
    const file=layers?"layer-inputs.json":"calibration-"+source+".jsonl";
    $("notes").innerHTML=`<p>${layers ? tr(
      "This synthetic network uses nonnegative rows, a shared uint8 scale, nearest-even rounding and integer projections followed by ReLU. The score sums the final coordinates. Rows with equal values retain distinct identities. This calculation does not bound a deployed model.",
      "合成网络对非负行共享 uint8 量化尺度，按最近偶数舍入，依次经过整数投影与 ReLU。得分为最后一层的坐标和。数值相同行保留不同编号。结果仅适用于这个合成网络。") : tr(
      "Start with AB, CD, EF, GH, IJ. The first leader is the highest scorer, with ties broken by label order. Each pair keeps the lower label first. Scores add the log probabilities of the label and its newline. The signed lead uses exact integers. Each column fixes one partner, then orders the other pairs lexicographically. Uniform weights here do not estimate actual traffic or answer accuracy.",
      "初始配对为 AB、CD、EF、GH、IJ，分数最高者为首选，并列时取较早的字母。每对内较小编号在前。得分为候选字母及后续换行的对数概率之和。精确整数决定领先值。每列固定搭档，其余配对按字典序排列。均匀计数不能代表真实流量或答题正确率。")}</p>
       <p><a href="${repo+path}">${tr("Method and limits","方法与局限")} ↗</a> ·
        <a href="${repo}evidence/${file}">${file} ↗</a></p>
       <p><code>SHA-256 (LF) · ${hash}</code></p>
       <p>${tr("In the source folder, replace replay.json with the downloaded file.","在仓库根目录执行，将 replay.json 替换为下载文件。")}</p>
       <code>python -m veritas.browser_replay --verify replay.json</code>`;
    if (focus && $(focus)) $(focus).focus({preventScroll:true});
  }

  async function download() {
    const name=layers?"layers":source;
    const state=layers?{target,batch:records[selected].witnesses[witness].batch}:{item,schedule};
    const payload=R.payload(D,name,state);
    const stamp=location.search;
    try {
      const bytes = new TextEncoder().encode(JSON.stringify(payload));
      const digest = new Uint8Array(await crypto.subtle.digest("SHA-256",bytes));
      const sha256 = Array.from(digest,x=>x.toString(16).padStart(2,"0")).join("");
      if (location.search!==stamp) return;
      const file=new Blob([JSON.stringify({payload,sha256},null,2)+"\n"],{type:"application/json"});
      const link=document.createElement("a");
      link.download="veritas-"+name+"-"+(layers?rowId(target)+"-"+size+"-"+(selected+1)+"-"+(witness+1):pad(item+1)+"-"+pad(schedule+1))+".json";
      link.href=URL.createObjectURL(file);
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),10000);
      $("notice").textContent=`SHA-256 · ${sha256}`;
    } catch {
      $("notice").textContent=tr("SHA-256 unavailable. Use HTTPS, localhost or a local file.","无法计算 SHA-256。请使用 HTTPS、本机回环或离线文件。");
    }
  }
  function switchItem(i,keep=false) {
    item=i;
    render(false,keep);
  }
  document.addEventListener("change",e=>{
    const v=Number(e.target.value);
    switch (e.target.id) {
      case "item": switchItem(v); break;
      case "position": choose(v); break;
      case "target": target=v;render();break;
      case "size": size=v;render();break;
    }
  });
  document.addEventListener("click",e=>{
    const line=e.target.closest("tr[data-record]");
    if (line) { selectBatch(Number(line.dataset.record),0); return; }
    const button=e.target.closest("button");
    if (!button) return;
    if (button.hasAttribute("data-item")) {
      switchItem(Number(button.dataset.item));
      $("title").scrollIntoView({block:"start"});
      $("item").focus({preventScroll:true});
      return;
    }
    if (button.hasAttribute("data-target")) {
      target=Number(button.dataset.target); render(); return;
    }
    switch (button.id) {
      case "lang": zh=!zh;render(false,true);break;
      case "pairs": case "layers": layers=button.id==="layers";render();break;
      case "int8": case "fp32": source=button.id;render(false,true);break;
      case "prev": choose((schedule+944)%945);break;
      case "nextPoint": choose((schedule+1)%945);break;
      case "initial": choose(0);break;
      case "worst": choose(audit.worst);break;
      case "round": choose(R.wheel[(R.wheel.indexOf(schedule)+1)%9]);break;
      case "next": {
        const all=sweep();
        for (let j=1;j<=all.length;j++) {
          const next=(item+j)%all.length;
          if (all[next].missed) {switchItem(next);break;}
        }
        break;
      }
      case "low": selectBatch(0,0);break;
      case "high": selectBatch(records.length-1,0);break;
      case "previousBatch": case "nextBatch": {
        const count=records[selected].witnesses.length;
        selectBatch(selected,(witness+count+(button.id==="nextBatch"?1:-1))%count);
        break;
      }
      case "save": download();break;
    }
  });
  document.addEventListener("keydown",e=>{
    if (!e.target.hasAttribute("data-item")) return;
    const width=getComputedStyle(e.target.parentElement).gridTemplateColumns.split(" ").length;
    const delta={ArrowLeft:-1,ArrowRight:1,ArrowDown:width,ArrowUp:-width}[e.key];
    if (!delta) return;
    e.preventDefault();
    const to=(Number(e.target.dataset.item)+delta+200)%200;
    $("q"+to).focus();
  });
  render(true);
})();
