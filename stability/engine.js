/* Exact reconstruction of two independent, finite experiments. No DOM or I/O. */
globalThis.VeritasReplay = (() => {
  "use strict";
  const ids = Array.from({length:10}, (_, i) => i);
  function matchings(free) {
    if (!free.length) return [[]];
    const list = [];
    for (const b of free.slice(1)) {
      for (const rest of matchings(free.slice(1).filter(i => i !== b))) {
        list.push([[free[0], b], ...rest]);
      }
    }
    return list;
  }
  const orders = matchings(ids);
  const lookup = new Map(orders.map((m, i) => [m.flat().join(""), i]));
  const wheel = [];
  let rot = ids.slice();
  for (let r = 0; r < 9; r++) {
    const pairs = rot.slice(0, 5).map((v, i) => [v, rot[9-i]].sort((a,b) => a-b));
    wheel.push(lookup.get(pairs.sort((a,b) => a[0]-b[0]).flat().join("")));
    rot = [0, rot[9], ...rot.slice(1,9)];
  }
  const partners = orders.map(pairs => {
    const row = [];
    for (const [i,j] of pairs) { row[i] = j; row[j] = i; }
    return row;
  });
  function examine(encoded) {
    const [unit, ...nums] = encoded.map(BigInt);
    const table = ids.map(() => []);
    let offset = 0;
    for (const a of ids) for (let b=a+1; b<10; b++) {
      table[a][b] = nums[offset++];
      table[b][a] = nums[offset++];
    }
    const score = (m, i) => table[i][partners[m][i]];
    let leader = 0;
    for (const i of ids) if (score(0,i) > score(0,leader)) leader=i;
    let worst = 0, losses = 0, ties = 0;
    const gaps = [], rivals = [], columns = ids.map(() => []);
    for (let m=0; m<orders.length; m++) {
      let other = leader === 0 ? 1 : 0;
      for (const i of ids) {
        if (i !== leader && score(m,i)>score(m,other)) other=i;
      }
      const gap = score(m,leader)-score(m,other);
      gaps.push(gap);
      rivals.push(other);
      if (gap < gaps[worst]) worst=m;
      if (gap < 0n) losses++;
      if (gap === 0n) ties++;
      columns[partners[m][leader]].push(m);
    }
    const fixed = wheel.filter(i => gaps[i]<0n).length;
    return {leader, unit, gaps, worst, losses, ties, fixed, score, rivals, columns};
  }

  function rational(n, d) {
    let a=n<0n ? -n : n, b=d;
    while (b) [a,b] = [b,a%b];
    return a===d ? String(n/a) : String(n/a)+"/"+String(d/a);
  }
  function rounded(v, high) {
    if (!high) return 0n;
    const n = v*255n, q=n/high, twice=2n*(n%high);
    return q + BigInt(twice>high || (twice===high && q%2n===1n));
  }
  function forward(net, batch) {
    let rows = batch.map(i => net.rows[i].map(BigInt)), den=1n;
    const steps = [];
    for (const matrix of net.layers) {
      const high = rows.flat().reduce((a,b) => a>b ? a : b, 0n);
      const donors = batch.filter((_,i) => rows[i].includes(high));
      const codes = rows.map(r => r.map(x => rounded(x,high)));
      steps.push({high, den, donors, codes, peak:rational(high, den)});
      rows = codes.map(r => matrix.map(w => {
        const y = w.reduce((sum, a, j) => sum+BigInt(a)*r[j],0n);
        return y>0n ? y*high : 0n;
      }));
      den *= 255n;
    }
    return {batch, steps, den, sums:rows.map(r => r.reduce((a,b) => a+b,0n))};
  }
  function subsets(net, size) {
    const chosen=[], groups=[];
    function append(start) {
      if (chosen.length===size) { groups.push(forward(net,chosen.slice())); return; }
      for (let i=start; i<=net.rows.length-size+chosen.length; i++) {
        chosen.push(i);
        append(i+1);
        chosen.pop();
      }
    }
    append(0);
    return groups;
  }
  function traces(groups, target) {
    const results = new Map();
    for (const record of groups) {
      const pos = record.batch.indexOf(target);
      if (pos<0) continue;
      const peaks = record.steps.map(s => s.peak);
      const key = peaks.join(",");
      const sum = record.sums[pos];
      if (!results.has(key)) results.set(key,{peaks, sum, den:record.den, witnesses:[]});
      const entry=results.get(key);
      if (entry.sum!==sum) throw Error("Inconsistent trace");
      entry.witnesses.push(record);
    }
    return [...results.values()].sort((a,b) => a.sum===b.sum ? 0 : a.sum<b.sum ? -1 : 1);
  }
  function payload(data, name, selected) {
    const base = {schema:"veritas-selection/1", source:name, archive:data.archives[name]};
    if (name==="layers") {
      const {target, batch}=selected;
      const r=forward(data.synthetic,batch);
      return {...base,target,batch,peaks:r.steps.map(s => s.peak),
        score:rational(r.sums[batch.indexOf(target)],r.den),fixture:data.synthetic};
    }
    const {item, schedule} = selected;
    const record=data.items[item], a=examine(record[name]);
    return {...base,item,qid:record.qid,schedule,pairs:orders[schedule],leader:a.leader,
      unit:String(a.unit),totals:record[name].slice(1),gap:String(a.gaps[schedule]),
      minimum:String(a.gaps[a.worst]),losses:a.losses,ties:a.ties,wheel_losses:a.fixed};
  }
  return {orders, partners, wheel, examine, rational, rounded, forward, subsets, traces, payload};
})();
