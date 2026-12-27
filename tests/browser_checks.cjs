/* Node runs the identical browser engine against the committed projection. */
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
require("../stability/tables.js");
require("../stability/engine.js");
const D = VeritasTables, R = VeritasReplay;
assert.equal(R.orders.length,945);
assert.equal(new Set(R.orders.map(m=>m.flat().join(""))).size,945);
assert.equal(new Set(R.wheel.flatMap(m=>R.orders[m].map(pair=>pair.join("")))).size,45);
const signed = payload => ({
  payload,sha256:createHash("sha256").update(JSON.stringify(payload)).digest("hex")
});
const selections=[];
let comparisons=0, network=0;
const gaps = createHash("sha256"), activations=createHash("sha256");
for (const model of ["int8","fp32"]) {
  let total=0, skipped=0, active=0;
  for (const [index,item] of D.items.entries()) {
    const a=R.examine(item[model]);
    const covered=a.columns.flat();
    assert.equal(covered.length,945);
    assert.equal(new Set(covered).size,945);
    assert.ok(a.columns.every((group,p)=>group.length===(p===a.leader?0:105)));
    assert.ok(a.gaps.every(g=>g>=a.gaps[a.worst]));
    assert.equal(a.gaps[a.worst]<0n,a.losses>0);
    assert.equal(a.fixed,R.wheel.filter(m=>a.gaps[m]<0n).length);
    total+=a.losses;
    active+=Number(a.losses>0);
    skipped+=Number(a.losses>0 && !a.fixed);
    gaps.update(JSON.stringify([model,index,a.leader,String(a.unit),a.gaps.map(String)])+"\n");
    comparisons+=a.gaps.length;
    if (index===61) selections.push(signed(R.payload(D,model,{item:index,schedule:a.worst})));
  }
  assert.deepEqual([total,active,skipped],model==="int8"?[31143,104,27]:[0,0,0]);
}
assert.equal(R.rounded(1n,510n),0n);
assert.equal(R.rounded(3n,510n),2n);
assert.equal(R.rounded(0n,0n),0n);
assert.equal(R.rational(-6n,8n),"-3/4");
assert.equal(R.rational(0n,255n),"0");
const counts=[];
for (const n of D.synthetic.batches) {
  const groups=R.subsets(D.synthetic,n);
  let count=0;
  for (let i=0;i<D.synthetic.rows.length;i++) {
    const traces=R.traces(groups,i);
    count+=traces.length;
    assert.equal(traces.reduce((s,x)=>s+x.witnesses.length,0)*12,groups.length*n);
    for (const trace of traces) for (const r of trace.witnesses) {
      assert.ok(r.batch.includes(i));
      assert.deepEqual(r.steps.map(s=>s.peak),trace.peaks);
      assert.equal(r.sums[r.batch.indexOf(i)],trace.sum);
    }
  }
  counts.push(count);
  for (const r of groups) {
    const row=[n,r.batch,r.steps.map(s=>s.peak),r.sums.map(v=>R.rational(v,r.den))];
    activations.update(JSON.stringify(row)+"\n");
    network+=r.batch.length;
  }
  selections.push(signed(R.payload(D,"layers",{target:groups[0].batch[0],batch:groups[0].batch})));
}
assert.equal(comparisons,378000);
assert.equal(network,10320);
assert.equal(counts.reduce((a,b)=>a+b),571);
console.log(JSON.stringify({gaps:gaps.digest("hex"), activations:activations.digest("hex"),
  comparisons, network, counts, selections}));
