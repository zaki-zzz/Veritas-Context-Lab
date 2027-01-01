"use strict";
(() => {
  const el = id => document.getElementById(id);
  const put = (id, text) => { el(id).textContent = text; };
  const letter = i => "ABCDEFGHIJ"[i];
  const layouts = [];
  function visit(free, pairs) {
    if (!free.length) { layouts.push(pairs); return; }
    const [a, ...others] = free;
    for (const b of others) visit(others.filter(x => x !== b), [...pairs, [a,b]]);
  }
  visit([...Array(10).keys()], []);
  const args = new URLSearchParams(location.search);
  let zh = args.get("lang") === "zh";
  let item, rows, target, index, unit, worst, wheel, losses;
  const t = (en, cn) => zh ? cn : en;
  const first = arr => arr.reduce((a, b, i) => b > arr[a] ? i : a, 0);
  function decimal(value) {
    const x = ((value < 0n ? -value : value) * 10000n + unit / 2n) / unit;
    return (value < 0n ? "−" : value > 0n ? "+" : "") +
      String(x / 10000n) + "." + String(x % 10000n).padStart(4,"0");
  }
  function load(id) {
    const record = archives.items.find(x => x.item === id);
    const table = new Map(record.edges.map(([a,b,...values]) => [10*a+b,values.map(BigInt)]));
    item = id;
    unit = BigInt(record.unit);
    rows = layouts.map((pairs,k) => {
      const a = [], b = [];
      for (const [i,j] of pairs) [a[i],a[j],b[i],b[j]] = table.get(i*10+j);
      if (!k) target = first(a);
      const gap = s => s[target] - s.filter((_,i) => i !== target).reduce((x,y) => x > y ? x : y);
      return {a,b,early:gap(a),late:gap(b)};
    });
    worst = rows.reduce((k,r,i) => r.late < rows[k].late ? i : k,0);
    wheel = archives.rounds.reduce((k,i) => rows[i].late < rows[k].late ? i : k);
    losses = rows.filter(r => r.late < 0n).length;
    if (rows.length !== 945 || rows.some(r => r.early <= 0n || r.late === 0n) ||
        rows[0].late <= 0n) throw Error("Unexpected evidence");
    index = 0;
    draw();
  }
  function map() {
    const ctx = el("map").getContext("2d");
    ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
    rows.forEach((row,i) => {
      const x = i % 45 * 20, y = Math.floor(i / 45) * 20;
      ctx.fillStyle = row.late < 0n ? "#993609" : "#cdd7d0";
      ctx.fillRect(x+1,y+1,18,18);
      if (row.late < 0n) {
        ctx.fillStyle = "#fff";
        ctx.fillRect(x+5,y+8,10,4);
      }
      if (index === i) {
        ctx.lineWidth = 4;
        ctx.strokeStyle = "#0052a6";
        ctx.strokeRect(x+2,y+2,16,16);
      }
    });
  }
  function draw() {
    document.documentElement.lang = zh ? "zh" : "en";
    document.title = t("Veritas · Same choice, different margins","Veritas · 同一首选，两次复算");
    put("lang",t("中文","English"));
    put("intro",t("CALIBRATION   /   TWO RECORDED JOBS","校准集   /   两次历史运行"));
    put("title",t("Same first choice. Will it survive every pairing?", "两次首选相同，换个搭档还能赢吗？"));
    put("story",t(
      "In the first run, 96 of 200 items had one winner across all 945 pairings. Only six kept that choice on the default pairs in the second run. Try all six below.",
      "第一次运行中，200 题有 96 题在 945 种配对下始终由同一选项领先。第二次按默认配对复算，只有 6 题保留了原首选。下面列出了全部 6 题。"));
    el("items").setAttribute("aria-label",t("Calibration items","校准题号"));
    if (!el("items").childElementCount) for (const r of archives.items) {
      const button = document.createElement("button");
      button.textContent = "#" + r.item;
      button.onclick = () => load(r.item);
      el("items").append(button);
    }
    Array.from(el("items").children).forEach((b,i) =>
      b.setAttribute("aria-pressed", String(archives.items[i].item === item)));
    const label = letter(target);
    put("atlas",t("01   /   Second run · item ","01   /   第二次运行 · 题号 ") + item);
    put("losses",losses + " / 945");
    put("caption",t("pairings defeat option " + label, "种配对让选项 " + label + " 落败"));
    put("legend",t("Each cell is a pairing. A minus marks defeat. The outline tracks your selection.",
      "一格代表一种配对。减号代表落败，方框标出当前选择。"));
    el("map").setAttribute("aria-hidden","true");
    put("slot",t("Pairing","配对编号"));
    put("trace",t("02   /   Option " + label + " vs. its best rival","02   /   选项 " + label + " 与最强对手的分差"));
    put("worst",t("Show smallest lead","跳到最小分差"));
    put("reset",t("Default pairs","默认配对"));
    put("before",t("First run","第一次"));
    put("after",t("Second run","第二次"));
    put("wheel",t("Nine fixed rounds","固定九轮"));
    const placeholder = new Option(t("Choose round","选择轮次"),"");
    placeholder.disabled = true;
    el("round").replaceChildren(placeholder,
      ...archives.rounds.map((k,i) => new Option(t("Round ","第 ") + (i+1) + t(""," 轮"),String(k))));
    const round = archives.rounds.indexOf(wheel) + 1;
    put("minimum",t("Nine-round minimum (round " + round + ")  ",
                    "九轮最低分差（第 " + round + " 轮）") + decimal(rows[wheel].late) +
      t(" · All 945  "," · 全部配对最低分差 ") + decimal(rows[worst].late));
    put("more",t("Inspect the integer scores and calculation","查看整数分数与计算方法"));
    put("method",t("Each pair contributes two recorded scores. For each option, add the recorded reference and conditional terms exactly. The lead is the original choice’s score minus the best other score. Displayed leads are rounded to four decimals. The table uses exact numerators.",
      "每对提供两个选项的记录分数。每个选项的基准项与条件项按存储值精确相加。分差等于原首选分数减去其他选项中的最高分。展示保留四位小数，表内为精确整数分子。"));
    put("choice",t("Pair","配对"));
    put("earlier",t("First run","第一次"));
    put("later",t("Second run","第二次"));
    el("exact").setAttribute("aria-label",t("Exact score numerators","精确分数的分子"));
    put("denominator",t("Common denominator  ","共同分母  ") + unit);
    put("scope",t("45 observed pairs per run · post hoc replay · no answer keys",
                  "每次运行记录 45 对 · 事后回放 · 未用答案标签"));
    put("command","python -m veritas.margin_transfer --model qwen --item " + item);
    select(index);
  }
  function select(i) {
    if (!Number.isInteger(i) || !rows[i]) return;
    index = i;
    const row = rows[i];
    const label = letter(target);
    const victor = letter(first(row.b));
    el("slider").value = i+1;
    el("round").value = archives.rounds.includes(i) ? String(i) : "";
    put("position",(i+1)+" / 945");
    el("pairs").replaceChildren();
    el("terms").replaceChildren();
    for (const pair of layouts[i]) {
      const tag = document.createElement("span");
      tag.textContent = pair.map(letter).join("·");
      if (pair.includes(target)) tag.className = "target";
      el("pairs").append(tag);
      for (const j of pair) {
        const line = el("terms").insertRow();
        for (const value of [letter(j)+"·"+letter(pair.find(v => v!==j)), row.a[j], row.b[j]]) {
          line.insertCell().textContent = value;
        }
      }
    }
    put("gapA",decimal(row.early));
    put("gapB",decimal(row.late));
    const win = x => x + t(" wins"," 胜");
    put("winA",win(label));
    put("winB",win(victor));
    for (const id of ["gapB","winB","explain"]) el(id).classList.toggle("loss",row.late<0n);
    put("explain",row.late < 0n ?
      t(victor + " overtakes " + label + " on these pairs in the second run.",
        "使用这组配对时，第二次运行中 " + victor + " 超过了 " + label + "。") :
      i === 0 ? t("Both runs pick " + label + ". Try the smallest lead.",
        "两次默认配对都选 " + label + "。试试跳到最小分差。") :
      t(label + " stays ahead on these pairs in both runs.", "这组配对下，两次运行都是 " + label + " 领先。"));
    map();
  }
  el("lang").onclick = () => { zh = !zh; draw(); };
  el("slider").oninput = event => select(Number(event.target.value)-1);
  el("reset").onclick = () => select(0);
  el("worst").onclick = () => select(worst);
  el("round").onchange = event => {
    if (event.target.value) select(Number(event.target.value));
  };
  el("map").onclick = event => {
    const box = event.currentTarget.getBoundingClientRect();
    const col = Math.floor(45*(event.clientX-box.left)/box.width);
    const row = Math.floor(21*(event.clientY-box.top)/box.height);
    if (col >= 0 && col < 45) select(row*45+col);
  };
  load(archives.items.find(x => String(x.item) === args.get("item"))?.item ?? 76);
})();
