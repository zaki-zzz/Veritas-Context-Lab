'use strict';
const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
let zh=params.has('zh'),mask=bounded('mask',4,0,511),i=bounded('row',1,1,68)-1;
let model=params.get('model')==='smol'?'smol':'qwen',j=bounded('given',9,0,9);
const t=(en,cn)=>zh?cn:en;
const cells=['LL','LR','RL','RR'];
function bounded(name,d,min,max){
 const v=Number(params.get(name));
 return params.has(name)&&Number.isInteger(v)&&v>=min&&v<=max?v:d;
}
function label(id,en,cn){$(id).textContent=t(en,cn)}
function table(cols,rows){
 return '<table><thead><tr>'+cols.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+
 rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
function button(text,active,on){
 const b=document.createElement('button');
 b.textContent=text;b.setAttribute('aria-pressed',String(active));b.onclick=on;return b;
}
function yn(v){return v?t('Different','分歧'):t('Same','一致')}
function showId(id){return id===21?'6':t('newline','换行')}
function link(){
 const url=new URL(location.href);
 url.search='?'+(zh?'zh':'en')+'&mask='+mask+'&model='+model+'&row='+(i+1)+'&given='+j;
 $('perma').href=url.href;
}
function cube(){
 const box=$('switches'),r=measured.cube;
 $('number').textContent=t('State ','组合 ')+mask+' / 511';
 const chips=Array.from({length:9},(_,bit)=>{
   const src=(mask>>bit)&1;
   const chip=button(src?'R':'L',src===1,()=>{
     mask^=1<<bit;cube();box.children[bit].focus({preventScroll:true})
   });
   const name=bit?t('digit ','数字 ')+bit:t('letters','字母');
   chip.setAttribute('aria-label',name+' · '+chip.textContent);
   const span=document.createElement('span');span.textContent=bit?'D'+bit:'AA';
   chip.prepend(span);return chip;
 });
 box.replaceChildren(...chips);
 const f=r.full.choices[mask],s=r.split.choices[mask];
 const single=mask===0||mask===511;
 $('history').textContent=(single?t('Natural','自然轨迹'):t('Mixed','混合缓存'))+
   ' · '+(mask&1?'[␣][AA]':'[␣A][A]')+'32788798 → 7 → ?';
 $('pair').innerHTML='<div class="big">'+yn(f!==s)+'</div>'+
 t('Whole','整段')+' → <b>'+showId(f)+'</b>　'+t('Split','分段')+' → <b>'+showId(s)+'</b>';
 link()
}
function drawEdges(){
 $('edges').replaceChildren(...measured.edges.map(e=>{
    const line=document.createElement('div');
    line.innerHTML='<span>'+(e.bit?'D'+e.bit:'AA')+'</span><meter min="0" max="256" value="'+e.changed+'"></meter><b>'+e.changed+'</b>';
    line.title=t('Gained / lost ','分歧新增 / 消失 ')+e.gained+' / '+e.lost;
    return line
 }));
 const scores=measured.scores[0].scores[8];
 const diff=v=>(v>=0?'+':'')+v.toFixed(4);
 $('score').innerHTML=table([t('Sources','来源'),t('Whole','整段'),t('Split','分段'),'max |Δ|'],
   cells.map(c=>[c,diff(scores[c].full.six_minus_newline),diff(scores[c].split.six_minus_newline),
     scores[c].max_abs.toFixed(4)]));
}
function results(r,k){
 const [f,s,g,h]=r[model].choices.map(c=>c[2+k]);
 return {f,s,g,h,change:(f===s)!==(g===h)}
}
function grid(){
 const all=measured.rows;
 $('model').value=model;
 $('row').replaceChildren(...all.map((r,q)=>new Option((q+1)+' · '+r.code+' · '+r.position+'%',String(q))));
 $('row').value=String(i);
 let shifts=0,affected=0;
 for(const r of all){
   let count=0;
   for(let k=1;k<10;k++)if(results(r,k).change)count++;
   shifts+=count;affected+=Number(count>0)
 }
 $('total').innerHTML='<strong>'+shifts+' / 612</strong>'+t(' later comparisons changed agreement across ',' 个后续位置的分歧状态改变，涉及 ')+affected+t(' prompts.',' 条提示。');
 const r=all[i],u=r[model],tiles=$('steps');
 const items=Array.from({length:10},(_,k)=>{
   const changed=results(r,k).change;
   const b=button(String(k),k===j,()=>{j=k;grid();tiles.children[k].focus({preventScroll:true})});
   b.classList.toggle('flip',changed);
   b.setAttribute('aria-label',t('Digits supplied ','已给数字数 ')+k+(changed?t(', changed','，分歧状态改变'):''));
   return b
 });
 tiles.replaceChildren(...items);
 const [x,y]=r.code,rest=r.code.slice(2,2+j);
 $('boundary').innerHTML='<code>L [␣'+x+']['+y+']'+rest+'<br>R [␣]['+x+y+']'+rest+'</code>';
 const {f,s,g,h}=results(r,j);
 $('readings').innerHTML=table([t('First two IDs','前两个 ID'),t('Whole','整段'),t('Split','分段'),t('Choices','比较')],
 [['L · '+u.ids[0].slice(0,2).join(' / '),f,s,yn(f!==s)],['R · '+u.ids[1].slice(0,2).join(' / '),g,h,yn(g!==h)]]);
 $('target').textContent=t('Cache length ','缓存长度 ')+(u.size+j+2)+t(' · next digit ',' · 下一位 ')+r.code[2+j]+' · ID '+u.ids[0][2+j]+' · seed '+r.seed;
 const p=measured.selected.indexOf(i+1);
 $('mini').innerHTML='';
 if(p!==-1&&j>0){
  const v=measured.patches[model][p];
  $('mini').innerHTML='<details><summary>'+t('Compare the two cache regions','比较两块缓存的来源')+'</summary><p>'+
  t('First letter selects the two initial slots. Second letter selects earlier digit slots. The current digit is shared.',
  '首字母选择前两个位置的来源，次字母选择此前数字位置的来源，当前输入相同。')+'</p>'+
  table([t('Sources','来源'),t('Whole','整段'),t('Split','分段'),t('Choices','比较')],cells.map(c=>{
   const a=v.full.predictions[j-1][c],b=v.split.predictions[j-1][c];return [c,a,b,yn(a!==b)]
  }))+'</details>'
 }
 $('next').disabled=shifts===0;link()
}
function render(){
 document.documentElement.lang=zh?'zh-CN':'en';
 label('lang','简体中文','English');
 label('title','A boundary moves. Nine digits later, a choice changes.','只挪一处分词边界，九位数字后选择变了');
 label('intro','What if the text and the number of tokens both stay fixed? In this Qwen case, the two ways of reading a prompt agree on 6 with one spelling. With the other, one predicts a newline.','文字、token 数和位置都一样，读法还会影响答案吗？在这条 Qwen 提示中，一种编码下两种读法都选了 6，另一种编码下有一种读法选了换行。');
 label('gridLink','Explore one case','单条实验');label('rowsLink','All 68 prompts','全部 68 条提示');
 label('notesLink','Methods & data','方法和数据');
 label('mixTitle','Switch a cache source','切换缓存来源');
 label('mixAbout','Take stored states from L [␣A][A] or R [␣][AA]. Each digit keeps the same ID. Toggle AA in the example and watch the split choice. Only the two all-L and all-R states come from natural histories.','从 L [␣A][A] 或 R [␣][AA] 取缓存，每个数字的 ID 相同。点击 AA，观察分段读入的首选如何改变。仅全 L 与全 R 来自未经交换的轨迹。');
 label('pastTitle','Initial pair and eight digits','初始两位置及前八个数字');
 label('left','All L','全 L');label('right','All R','全 R');label('example','Example','恢复示例');
 label('edgeTitle','Agreement changes per 256 pairs','每 256 对中一致性改变多少次');
 label('edgeAbout','Change one source from L to R and hold the other eight fixed. These are all settings for one prediction, not independent prompts.','只将一处来源从 L 换成 R，其余八处固定。全部组合均来自同一条提示的同一步预测。');
 label('scoreTitle','Scores at the four block settings','查看四种整块组合的分数');
 label('scoreAbout','Logit of 6 minus logit of newline. The last column is the largest absolute change across the vocabulary between schedules. The first source selects AA and the second selects all eight digits.','数字 6 的原始分数减去换行的分数。末列为全词表上两种读法的最大绝对分差。第一位选 AA 的来源，第二位选全部八个数字的来源。');
 label('measureTitle','Compare all supplied prefixes','逐条对照给定前缀');label('modelTitle','Export','模型');label('rowTitle','Prompt','提示');
 label('tileNote','Select the number of digits supplied. Orange marks changed agreement. Zero tests the first digit separately. Rows 1, 2, 67 and 68 include cache swaps.','选择已给出的数字个数。橙色表示一致性改变，0 为单独统计的首位预测。第 1、2、67、68 条可展开缓存交换。');
 label('next','Next later change','下一处后续变化');label('perma','Link to this state','当前状态链接');
 label('footer','Whole reads the prompt in one call. Split reads its last token separately. Every answer ID is supplied, even after a wrong choice. These are next-token comparisons on quantized CPU exports.','整段一次读完整条提示，分段把最后一个提示 token 单独读入。即使选错也继续提供正确前缀。这里比较的是量化 CPU 导出的下一步选择。');
 cube();drawEdges();grid()
}
$('lang').onclick=()=>{zh=!zh;render()};
$('left').onclick=()=>{mask=0;cube()};$('right').onclick=()=>{mask=511;cube()};
$('example').onclick=()=>{mask=4;cube()};
$('row').onchange=e=>{i=Number(e.target.value);grid()};
$('model').onchange=e=>{model=e.target.value;grid()};
$('next').onclick=()=>{
 for(let k=1;k<=680;k++){
  const candidate=(10*i+j+k)%680;
  const q=Math.floor(candidate/10),p=candidate%10;
  if(p>0&&results(measured.rows[q],p).change){i=q;j=p;grid();break}
 }
};
render();
