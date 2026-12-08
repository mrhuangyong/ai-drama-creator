#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「素材与分镜图浏览器」单文件网页（泛化版，适用 drama-creator 目录约定）。

用法：
    python3 build_preview_browser.py [项目根目录]      # 缺省=当前目录

扫描（存在则扫，缺失跳过并警告；目录被并发进程临时移动时会自动重试）：
    03-素材/<批次>/<人物|道具|场景|生物>/*.png   → 素材图（按「图N」文件名前缀解析）
    02-资产|资产/**/提示词*.md                   → 素材生图提示词（## 图N／名称 条目 + text 块）
    04-分镜/**/*.md                             → 分镜稿（## …一场NN（标题）+ 紧随 fenced 块＝提示词）
    05-分镜图或预演图/第XXX集/场NN/              → 预演图 PNG + 镜头对照.md

产出项目根下「素材与分镜图浏览器.html」：单文件、清单内联、图片相对路径，双击即开无需服务器。
看板含「素材」「分镜图」双标签：素材=名称列表+大图+生图提示词；
分镜=集→场次→预演大图+镜头对照+分镜提示词，并在标题旁核对「宫格数 vs 分镜稿镜头数」。
与 ad-storyboard-grid/scripts/ 下同名脚本为同一份拷贝，改动请两份同步。
"""
import glob
import json
import os
import re
import sys
import time
from datetime import datetime

CATEGORY_DIRS = ["人物", "道具", "场景", "生物"]

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>流氓县令 · 素材与分镜图浏览器</title>
<style>
:root{
  --bg:#12151a; --panel:#1a1f27; --panel2:#20262f; --line:#2c3440;
  --text:#d9dfe7; --dim:#8a94a3; --accent:#4f8cff; --ok:#3fb96f; --miss:#e0a13c;
  --radius:10px;
}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--text);height:100vh;height:100dvh;
  display:flex;flex-direction:column;
  font:14px/1.6 "PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif}
button{font:inherit;color:inherit;background:none;border:none;cursor:pointer}
input{font:inherit}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:#333c48;border-radius:5px}
::-webkit-scrollbar-track{background:transparent}

/* ---------- 顶栏 ---------- */
header{flex:0 0 auto;display:flex;align-items:center;gap:14px;padding:10px 18px;
  background:var(--panel);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
header h1{font-size:16px;margin:0 10px 0 0;color:#fff;white-space:nowrap}
.tab{padding:7px 22px;border-radius:8px;color:var(--dim);font-size:15px;border:1px solid transparent}
.tab:hover{color:var(--text)}
.tab.active{background:var(--panel2);color:#fff;border-color:var(--line)}
#search{margin-left:auto;background:var(--panel2);border:1px solid var(--line);color:var(--text);
  border-radius:8px;padding:7px 12px;width:280px;outline:none}
#search:focus{border-color:var(--accent)}
#counts{color:var(--dim);font-size:12px;white-space:nowrap}

main{flex:1 1 auto;min-height:0;overflow:hidden}
.view{height:100%;display:none}
.view.active{display:flex}

/* ---------- 分镜图 ---------- */
#epList{width:230px;min-width:230px;overflow-y:auto;background:var(--panel);
  border-right:1px solid var(--line);padding:8px}
.ep{display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:8px;margin-bottom:2px;
  color:var(--text);width:100%;text-align:left}
.ep:hover{background:var(--panel2)}
.ep.active{background:var(--accent);color:#fff}
.ep .no{font-weight:700;font-size:15px;white-space:nowrap}
.ep .t{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px;color:var(--dim)}
.ep.active .t{color:#dfe8ff}
.ep .badge{font-size:11px;background:var(--panel2);border-radius:10px;padding:1px 8px;color:var(--dim);white-space:nowrap}
.ep.active .badge{background:rgba(255,255,255,.15);color:#fff}
#sbMain{flex:1;min-width:0;display:flex;flex-direction:column;overflow:hidden;padding:14px 22px}
#scStrip{flex:0 0 auto;display:flex;gap:8px;overflow-x:auto;padding-bottom:10px;border-bottom:1px solid var(--line);margin-bottom:14px}
.scChip{flex:0 0 auto;padding:6px 14px;border-radius:8px;background:var(--panel);border:1px solid var(--line);
  font-size:13px;color:var(--dim);white-space:nowrap}
.scChip:hover{color:var(--text);border-color:var(--accent)}
.scChip.active{background:var(--accent);color:#fff;border-color:var(--accent)}
.scChip .dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:1px}
.dot.ready{background:var(--ok)} .dot.missing{background:var(--miss)}
#sceneHead{flex:0 0 auto;display:flex;align-items:center;gap:12px;margin-bottom:12px}
#sceneHead h2{margin:0;font-size:18px;color:#fff}
.tagReady,.tagMissing{font-size:12px;border-radius:6px;padding:2px 10px}
.tagReady{background:rgba(63,185,111,.15);color:var(--ok)}
.tagMissing{background:rgba(224,161,60,.15);color:var(--miss)}
.tagWarn{font-size:12px;border-radius:6px;padding:2px 10px;background:rgba(224,99,60,.15);color:#e0633c}
.tagPlain{font-size:12px;border-radius:6px;padding:2px 10px;background:var(--panel2);color:var(--dim)}
#prevNext{margin-left:auto;display:flex;gap:8px}
#prevNext button{background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:6px 14px}
#prevNext button:disabled{opacity:.35;cursor:default}
#imgBox{flex:1 1 auto;min-height:150px;background:#000;border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;
  display:flex;align-items:center;justify-content:center}
#imgBox img{width:100%;height:100%;object-fit:contain;display:block;cursor:zoom-in}
#imgPlaceholder{color:var(--dim);text-align:center;padding:60px 0;font-size:15px}
.block{flex:0 0 auto;margin-top:14px;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
.block>h3{margin:0;padding:8px 16px;font-size:14px;color:var(--dim);border-bottom:1px solid var(--line);
  display:flex;align-items:center;justify-content:space-between}
.block>h3 .cpy{font-size:12px;color:var(--accent);border:1px solid var(--accent);
  border-radius:6px;padding:2px 10px}
.block>h3 .cpy:hover{background:var(--accent);color:#fff}
.block pre{margin:0;padding:12px 16px;white-space:pre-wrap;word-break:break-word;
  font:12.5px/1.7 ui-monospace,Menlo,Consolas,monospace;color:#c7d2e0;max-height:24vh;overflow-y:auto}
.block .md{padding:10px 16px;max-height:22vh;overflow-y:auto}
.md table{border-collapse:collapse;width:100%;margin:8px 0;font-size:12.5px}
.md th,.md td{border:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top}
.md th{background:var(--panel2);color:#fff;white-space:nowrap}
.md h4{margin:10px 0 4px;color:#fff;font-size:14px}
.md p{margin:6px 0}

/* ---------- 素材 ---------- */
#asSide{width:250px;min-width:250px;background:var(--panel);border-right:1px solid var(--line);
  display:flex;flex-direction:column}
.catTabs{display:flex;gap:6px;padding:12px 12px 6px;flex-wrap:wrap}
.catTab{padding:5px 14px;border-radius:7px;background:var(--panel2);border:1px solid var(--line);
  font-size:13px;color:var(--dim)}
.catTab.active{background:var(--accent);color:#fff;border-color:var(--accent)}
.catTab:disabled{opacity:.4;cursor:default}
.batchRow{padding:4px 12px 10px;display:flex;gap:6px;flex-wrap:wrap}
.batchBtn{font-size:12px;padding:3px 10px;border-radius:6px;border:1px solid var(--line);
  color:var(--dim);background:var(--panel2)}
.batchBtn.active{color:#fff;border-color:var(--accent)}
#asGrid{flex:1;overflow-y:auto;padding:8px;display:flex;flex-direction:column;gap:2px}
.asItem{display:flex;align-items:baseline;gap:8px;padding:7px 10px;border-radius:7px;
  color:var(--text);text-align:left;font-size:13px;width:100%}
.asItem:hover{background:var(--panel2)}
.asItem.active{background:var(--accent);color:#fff}
.asItem .no{color:var(--dim);font-size:11px;min-width:44px;white-space:nowrap}
.asItem.active .no{color:#dfe8ff}
.asItem .nm{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#asMain{flex:1;overflow-y:auto;padding:16px 22px}
#asMain h2{margin:0 0 4px;font-size:18px;color:#fff}
#asMeta{color:var(--dim);font-size:12.5px;margin-bottom:12px}
#asImgBox{background:#000;border:1px solid var(--line);border-radius:var(--radius);
  overflow:hidden;display:flex;align-items:center;justify-content:center;max-width:900px}
#asImgBox img{width:100%;display:block;cursor:zoom-in}
.empty{color:var(--dim);padding:60px;text-align:center;font-size:15px}

/* ---------- Lightbox ---------- */
#lightbox{position:fixed;inset:0;background:rgba(0,0,0,.92);display:none;
  align-items:center;justify-content:center;z-index:99;cursor:zoom-out}
#lightbox.show{display:flex}
#lightbox img{max-width:96vw;max-height:96vh}
#searchResults{position:absolute;top:52px;right:18px;width:420px;max-height:60vh;overflow:auto;
  background:var(--panel2);border:1px solid var(--line);border-radius:10px;display:none;z-index:50}
#searchResults .sr{display:block;width:100%;text-align:left;padding:8px 14px;border-bottom:1px solid var(--line);font-size:13px}
#searchResults .sr:hover{background:var(--accent);color:#fff}
#searchResults .sr .k{color:var(--dim);font-size:11px;display:block}

/* ---------- 移动端 ---------- */
@media (max-width: 768px){
  header{flex-wrap:wrap;gap:8px;padding:10px 12px}
  header h1{font-size:15px;margin-right:2px}
  .tab{padding:7px 18px;font-size:14px}
  #search{order:9;width:100%;margin-left:0}
  #counts{display:none}
  #searchResults{left:12px;right:12px;width:auto}
  #view-sb,#view-as{flex-direction:column}
  #epList{width:auto;min-width:0;flex:0 0 auto;display:flex;flex-direction:row;gap:6px;
    overflow-x:auto;overflow-y:hidden;border-right:none;border-bottom:1px solid var(--line);padding:8px}
  .ep{flex:0 0 auto;width:auto;max-width:190px;flex-direction:column;align-items:flex-start;gap:2px;padding:7px 10px}
  .ep .t{white-space:normal;font-size:11px;max-height:2.7em;overflow:hidden}
  .ep .badge{white-space:nowrap}
  #sbMain{padding:10px 12px}
  #sceneHead{flex-wrap:wrap;gap:8px}
  #scTitle{font-size:16px;flex:1 1 100%}
  #prevNext{margin-left:0}
  #prevNext button{padding:8px 16px}
  #imgBox{min-height:140px}
  .block pre{max-height:26vh}
  .block .md{max-height:24vh}
  .block>h3{padding:9px 12px}
  .block pre{padding:10px 12px}
  .block .md{padding:8px 12px}
  #asSide{width:auto;min-width:0;flex:0 0 auto;border-right:none;border-bottom:1px solid var(--line)}
  #asGrid{flex:0 0 auto;max-height:36vh}
  .asItem{padding:10px 10px}
  #asMain{padding:12px}
  #asImgBox{max-width:none}
}
</style>
</head>
<body>
<header>
  <h1>流氓县令 · 浏览器</h1>
  <button class="tab active" id="tab-as" onclick="switchTab('as')">素材</button>
  <button class="tab" id="tab-sb" onclick="switchTab('sb')">分镜图</button>
  <input id="search" placeholder="搜索：场次标题 / 资产名 / 提示词…" oninput="onSearch()">
  <span id="counts"></span>
  <div id="searchResults"></div>
</header>
<main>
  <section class="view" id="view-sb">
    <div id="epList"></div>
    <div id="sbMain">
      <div id="scStrip"></div>
      <div id="sceneHead">
        <h2 id="scTitle"></h2>
        <span id="scTag"></span>
        <span id="scGridTag" class="tagPlain" title="预演图宫格数 vs 分镜稿镜头数"></span>
        <div id="prevNext">
          <button id="btnPrev" onclick="stepScene(-1)">← 上一场</button>
          <button id="btnNext" onclick="stepScene(1)">下一场 →</button>
        </div>
      </div>
      <div id="imgBox"></div>
      <div class="block" id="blkPrompt">
        <h3><span>分镜提示词（004 分镜稿 · 六区块）</span>
          <button class="cpy" onclick="copyBlock('promptPre','this')">复制</button></h3>
        <pre id="promptPre"></pre>
      </div>
      <div class="block" id="blkDuizhao">
        <h3><span>镜头对照（逐格说明）</span></h3>
        <div class="md" id="duizhaoBox"></div>
      </div>
    </div>
  </section>
  <section class="view" id="view-as">
    <div id="asSide">
      <div class="catTabs">
        <button class="catTab" data-cat="人物" onclick="setCat('人物')">人物</button>
        <button class="catTab" data-cat="道具" onclick="setCat('道具')">道具</button>
        <button class="catTab" data-cat="场景" onclick="setCat('场景')">场景</button>
        <button class="catTab" disabled title="暂无生物类素材">生物（暂无）</button>
      </div>
      <div class="batchRow">
        <button class="batchBtn active" data-b="全部" onclick="setBatch('全部')">全部</button>
        <button class="batchBtn" data-b="1-24集" onclick="setBatch('1-24集')">1-24集</button>
        <button class="batchBtn" data-b="25-30集" onclick="setBatch('25-30集')">25-30集</button>
      </div>
      <div id="asGrid"></div>
    </div>
    <div id="asMain">
      <h2 id="asName"></h2>
      <div id="asMeta"></div>
      <div id="asImgBox"></div>
      <div class="block" id="blkAsPrompt">
        <h3><span>生图提示词</span>
          <button class="cpy" onclick="copyBlock('asPromptPre','this')">复制</button></h3>
        <pre id="asPromptPre"></pre>
      </div>
    </div>
  </section>
</main>
<div id="lightbox" onclick="this.classList.remove('show')"><img id="lbImg"></div>

<script id="manifest" type="application/json">__MANIFEST__</script>
<script>
const M = JSON.parse(document.getElementById('manifest').textContent);

/* ---------------- 通用 ---------------- */
const $ = id => document.getElementById(id);
let curTab = 'sb';
let curEp = 0, curSc = 0;          // 分镜当前定位（1-based）
let asCat = '人物', asBatch = '全部', curAsset = null;

function esc(s){return String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
function switchTab(t){
  curTab = t;
  $('tab-sb').classList.toggle('active', t==='sb');
  $('tab-as').classList.toggle('active', t==='as');
  $('view-sb').classList.toggle('active', t==='sb');
  $('view-as').classList.toggle('active', t==='as');
  $('searchResults').style.display='none';
  if(t==='sb') renderEpList(); else renderAsGrid();
  applySearch();
}
function copyBlock(preId, btn){
  const text = document.getElementById(preId).textContent;
  const done = ok => { const b=btn||event.target; const old=b.textContent;
    b.textContent = ok?'已复制 ✓':'复制失败'; setTimeout(()=>b.textContent=old,1200); };
  if (navigator.clipboard && navigator.clipboard.writeText)
    navigator.clipboard.writeText(text).then(()=>done(true),()=>fallback());
  else fallback();
  function fallback(){
    const ta=document.createElement('textarea'); ta.value=text; document.body.appendChild(ta);
    ta.select(); let ok=false; try{ok=document.execCommand('copy')}catch(e){}
    document.body.removeChild(ta); done(ok);
  }
}
function lightbox(src){ $('lbImg').src = src; $('lightbox').classList.add('show'); }

/* ---------------- 分镜图 ---------------- */
function epReady(ep){ return ep.scenes.filter(s=>s.status==='ready').length; }
function findScene(ep,no){ return M.episodes.find(e=>e.no===ep).scenes.find(s=>s.no===no); }

function renderEpList(){
  const box = $('epList'); box.innerHTML='';
  for(const ep of M.episodes){
    const b = document.createElement('button');
    b.className = 'ep'+(ep.no===curEp?' active':'');
    const ready = epReady(ep);
    b.innerHTML = `<span class="no">${String(ep.no).padStart(3,'0')}</span>`+
      `<span class="t">${esc(ep.title||'')}</span>`+
      `<span class="badge">${ready}/${ep.scenes.length}</span>`;
    b.onclick = ()=>{ curEp=ep.no; curSc=ep.scenes[0].no; renderEpList(); renderScenes(); };
    box.appendChild(b);
  }
}
function renderScenes(){
  const ep = M.episodes.find(e=>e.no===curEp);
  renderEpList();
  const strip = $('scStrip'); strip.innerHTML='';
  for(const s of ep.scenes){
    const b = document.createElement('button');
    b.className = 'scChip'+(s.no===curSc?' active':'');
    b.innerHTML = `<span class="dot ${s.status}"></span>场${String(s.no).padStart(2,'0')} ${esc(s.title||'')}`;
    b.onclick = ()=>{ curSc=s.no; renderScenes(); };
    strip.appendChild(b);
  }
  const s = ep.scenes.find(x=>x.no===curSc) || ep.scenes[0];
  if(!s){ $('scTitle').textContent='（本集暂无场次数据）'; return; }
  curSc = s.no;
  $('scTitle').textContent = `第${String(ep.no).padStart(3,'0')}集 · 场${String(s.no).padStart(2,'0')} ${s.title||''}`;
  $('scTag').className = s.status==='ready'?'tagReady':'tagMissing';
  $('scTag').textContent = s.status==='ready'?'✅ 已出图':'⬜ 待出图';
  const g = s.cells, sh = s.shots;
  const gt = $('scGridTag');
  if (g == null && sh == null){ gt.className='tagPlain'; gt.textContent=''; }
  else if (g != null && sh != null && g !== sh){
    gt.className='tagWarn';
    gt.textContent = `⚠ 宫格 ${g} 格 ≠ 分镜稿 ${sh} 镜`;
    gt.title = '预演图宫格数与 004 分镜稿事件脚本时段数不一致——沿用旧图挂接或对照表另有排格说明，出图前建议核对台账';
  } else {
    gt.className='tagPlain';
    gt.textContent = `宫格 ${g ?? '—'} 格 · 分镜稿 ${sh ?? '—'} 镜`;
  }
  const idx = ep.scenes.indexOf(s);
  $('btnPrev').disabled = idx<=0;
  $('btnNext').disabled = idx>=ep.scenes.length-1;
  // 大图
  const box = $('imgBox'); box.innerHTML='';
  if(s.png){
    const img=document.createElement('img');
    img.src=s.png; img.alt='分镜预演图'; img.loading='lazy';
    img.onclick=()=>lightbox(s.png);
    box.appendChild(img);
  }else{
    const ph=document.createElement('div'); ph.id='imgPlaceholder';
    ph.textContent='本场预演图待出图（第二阶段）——可先查看下方分镜提示词';
    box.appendChild(ph);
  }
  // 提示词
  $('promptPre').textContent = s.prompt || '（本场次在 004 分镜稿中未解析到 css 六区块提示词）';
  // 对照
  const dz = $('duizhaoBox');
  dz.innerHTML = s.duizhao ? mdToHtml(s.duizhao) : '<p>本场尚无镜头对照.md（第二阶段写对照时补齐）。</p>';
}
function stepScene(d){
  const ep = M.episodes.find(e=>e.no===curEp);
  const idx = ep.scenes.findIndex(s=>s.no===curSc);
  const ni = idx+d;
  if(ni<0||ni>=ep.scenes.length) return;
  curSc = ep.scenes[ni].no; renderScenes();
  $('sbMain').scrollTop = 0;
}
function mdToHtml(md){
  const lines = esc(md).split('\n');
  let html='', inTable=false, rows=[];
  const flushTable=()=>{
    if(!rows.length) return;
    let t='<table>';
    rows.forEach((r,i)=>{
      const cells = r.replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
      const tag = i===0?'th':'td';
      if(i===1 && cells.every(c=>/^:?-{2,}:?$/.test(c.replace(/ /g,'')))) return; // 分隔行
      t+='<tr>'+cells.map(c=>`<${tag}>${c}</${tag}>`).join('')+'</tr>';
    });
    t+='</table>'; html+=t; rows=[];
  };
  for(const line of lines){
    if(/^\s*\|/.test(line)){ inTable=true; rows.push(line.trim()); continue; }
    flushTable();
    if(/^#\s/.test(line)) html+=`<h4>${line.replace(/^#\s/,'')}</h4>`;
    else if(/^##\s/.test(line)) html+=`<h4>${line.replace(/^##\s/,'')}</h4>`;
    else if(/^>\s?/.test(line)) html+=`<p><i>${line.replace(/^>\s?/,'')}</i></p>`;
    else if(line.trim()) html+=`<p>${line.replace(/\*\*(.+?)\*\*/g,'<b>$1</b>')}</p>`;
  }
  flushTable();
  return html;
}

/* ---------------- 素材 ---------------- */
function assetsOf(){ 
  let list = M.assets[asCat]||[];
  if(asBatch!=='全部') list = list.filter(a=>a.batch===asBatch);
  return list;
}
function setCat(c){ asCat=c; curAsset=null; renderCatTabs(); renderAsGrid(); renderAsset(); applySearch(); }
function setBatch(b){ asBatch=b; renderBatchTabs(); renderAsGrid(); applySearch(); }
function renderCatTabs(){
  document.querySelectorAll('.catTab').forEach(b=>{
    if(b.dataset.cat) b.classList.toggle('active', b.dataset.cat===asCat);
  });
}
function renderBatchTabs(){
  document.querySelectorAll('.batchBtn').forEach(b=>b.classList.toggle('active', b.dataset.b===asBatch));
}
function renderAsGrid(){
  const g = $('asGrid'); g.innerHTML='';
  const list = assetsOf();
  for(const a of list){
    const b=document.createElement('button');
    b.className='asItem'+(curAsset && curAsset.path===a.path?' active':'');
    b.title=a.name;
    b.innerHTML=`<span class="no">图${a.no}${a.letter}</span><span class="nm">${esc(a.name)}</span>`;
    b.onclick=()=>{ curAsset=a; renderAsGrid(); renderAsset(); };
    g.appendChild(b);
  }
  if(!list.length) g.innerHTML='<div class="empty">暂无素材</div>';
}
function renderAsset(){
  const a = curAsset;
  if(!a){ $('asName').textContent=''; $('asMeta').textContent=''; $('asImgBox').innerHTML=''; 
    $('asPromptPre').textContent=''; return; }
  $('asName').textContent = a.name;
  $('asMeta').textContent = `图${a.no}${a.letter} · ${a.cat} · ${a.batch} · v${a.ver}` +
    (a.promptType?` · ${a.promptType}`:'');
  $('asImgBox').innerHTML='';
  const img=document.createElement('img');
  img.src=a.path; img.alt=a.name; img.loading='lazy';
  img.onclick=()=>lightbox(a.path);
  $('asImgBox').appendChild(img);
  $('asPromptPre').textContent = a.prompt || '（02-资产 提示词册中暂未登记该图号）';
}

/* ---------------- 搜索 ---------------- */
function onSearch(){
  const q = $('search').value.trim().toLowerCase();
  const box = $('searchResults');
  if(!q){ box.style.display='none';
    if(curTab==='sb') filterSceneChips(null); else renderAsGrid();
    return; }
  let hits=[];
  if(curTab==='sb'){
    for(const ep of M.episodes) for(const s of ep.scenes){
      const hay = (`场${s.no} ${s.title} ${s.prompt||''} ${s.duizhao||''}`).toLowerCase();
      if(hay.includes(q)) hits.push({ep:ep.no, sc:s.no,
        label:`第${String(ep.no).padStart(3,'0')}集 场${String(s.no).padStart(2,'0')} ${s.title||''}`,
        kind:s.status==='ready'?'已出图':'待出图'});
    }
  }else{
    for(const cat of Object.keys(M.assets)) for(const a of M.assets[cat]){
      const hay = (`图${a.no}${a.letter} ${a.name} ${a.prompt||''}`).toLowerCase();
      if(hay.includes(q)) hits.push({asset:a, label:`图${a.no}${a.letter} ${a.name}`, kind:a.cat+'·'+a.batch});
    }
  }
  box.innerHTML='';
  if(!hits.length){ box.innerHTML='<span class="sr">无匹配结果</span>'; }
  hits.slice(0,80).forEach(h=>{
    const b=document.createElement('button'); b.className='sr';
    b.innerHTML=`${esc(h.label)}<span class="k">${esc(h.kind)}</span>`;
    b.onclick=()=>{
      box.style.display='none'; $('search').value='';
      if('sc' in h){ switchTab('sb'); curEp=h.ep; curSc=h.sc; renderScenes(); $('sbMain').scrollTop=0; }
      else{ switchTab('as'); asCat=h.kind.split('·')[0]; curAsset=h.asset; renderCatTabs(); renderAsGrid(); renderAsset(); }
    };
    box.appendChild(b);
  });
  box.style.display='block';
}
function filterSceneChips(q){ /* 保留接口： chips 过滤由全局搜索接管 */ }

/* ---------------- 初始化 ---------------- */
(function init(){
  $('counts').textContent = `${M.totalReady}/${M.totalScenes} 张预演图 · 素材 ${M.totalAssets} 张`;
  curEp = 8; // 默认落在第一集有图的 008
  const ep0 = M.episodes.find(e=>e.no===curEp);
  curSc = ep0.scenes[0].no;
  renderEpList(); renderScenes();          // 预渲染分镜数据
  curAsset = (M.assets['人物']||[])[0]||null; // 默认选中第一个人物
  switchTab('as');                          // 默认显示素材标签
  document.addEventListener('keydown',e=>{
    if(e.target.tagName==='INPUT') return;
    if(curTab!=='sb') return;
    if(e.key==='ArrowLeft') stepScene(-1);
    if(e.key==='ArrowRight') stepScene(1);
    if(e.key==='Escape') $('lightbox').classList.remove('show');
  });
})();
</script>
</body>
</html>
"""


def scan_with_retry(fn, label, attempts=10, wait=1.5):
    """目录扫描重试：项目可能正被其他进程并发改动（目录临时消失/重命名）。"""
    last = None
    for _ in range(attempts):
        try:
            r = fn()
        except OSError as e:
            last = e
            r = None
        if r is not None and (not isinstance(r, (list, dict, set)) or len(r) > 0):
            return r
        last = r if r is not None else last
        time.sleep(wait)
    print(f"  [警告] {label} 重试 {attempts} 次仍为空或失败（项目可能正被并发改动，稍后重跑即可）")
    return last


def read_text(path):
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8-sig") as f:
        return f.read()


# ------------------------------------------------------------- 素材提示词

def _collect(root, patterns):
    files = []
    for pat in patterns:
        files.extend(glob.glob(os.path.join(root, pat)))
    return files


def load_asset_prompts(root):
    """扫描 02-资产|资产 下的 提示词*.md → {(图号int, 字母): entry}，冲突保留首条。"""
    entries = {}
    patterns = ["02-资产/*/提示词*.md", "02-资产/提示词*.md",
                "资产/*/提示词*.md", "资产/提示词*.md"]
    files = scan_with_retry(lambda: _collect(root, patterns), "02-资产 提示词册")
    head_pat = re.compile(
        r"^##\s*图(\d+)([a-zA-Z]?)／\s*([^\n（]*?)\s*(?:（([^（）]*)）)?\s*$", re.M)
    for path in sorted(set(files)):
        text = read_text(path)
        heads = list(head_pat.finditer(text))
        for i, m in enumerate(heads):
            num = int(m.group(1))
            letter = (m.group(2) or "").lower()
            name_ = (m.group(3) or "").strip()
            typ = (m.group(4) or "").strip()
            seg_end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            seg = text[m.end():seg_end]
            pm = re.search(r"```text\s*\n(.*?)```", seg, re.S)
            prompt = pm.group(1).strip() if pm else None
            key = (num, letter)
            if key in entries:
                if entries[key]["prompt"] is None and prompt:
                    entries[key] = {"name": name_, "type": typ, "prompt": prompt}
                continue
            entries[key] = {"name": name_, "type": typ, "prompt": prompt}
    return entries


def scan_assets(root, prompt_entries):
    """扫描 03-素材/<批次>/<类别>/*.png → 按类别组织的资产列表（按图号排序）。"""
    assets = {}
    unmatched = []
    src = os.path.join(root, "03-素材")
    if not os.path.isdir(src):
        return assets, unmatched
    batch_dirs = sorted(d for d in scan_with_retry(lambda: os.listdir(src), "03-素材 批次目录") or []
                        if os.path.isdir(os.path.join(src, d)) and not d.startswith("."))
    for batch in batch_dirs:
        for cat in CATEGORY_DIRS:
            d = os.path.join(src, batch, cat)
            if not os.path.isdir(d):
                continue
            for fname in sorted(os.listdir(d)):
                if not fname.lower().endswith(".png"):
                    continue
                m = re.match(r"^图(\d+)([a-zA-Z]?)\s+(.+?)\s+v(\d+)\.png$", fname)
                ver = 1
                if not m:
                    m = re.match(r"^图(\d+)([a-zA-Z]?)\s+(.+?)\.png$", fname)
                if not m:
                    unmatched.append(os.path.join(batch, cat, fname))
                    continue
                num = int(m.group(1))
                letter = (m.group(2) or "").lower()
                name = m.group(3).strip()
                rel = os.path.join("03-素材", batch, cat, fname).replace(os.sep, "/")
                ent = prompt_entries.get((num, letter))
                assets.setdefault(cat, []).append({
                    "no": num, "letter": letter, "name": name, "ver": ver,
                    "batch": batch, "cat": cat, "path": rel,
                    "prompt": (ent or {}).get("prompt"),
                    "promptType": (ent or {}).get("type", ""),
                })
    for cat in assets:
        assets[cat].sort(key=lambda a: (a["no"], a["letter"], a["name"]))
    return assets, unmatched


# ------------------------------------------------------------- 分镜稿

CN_NUM = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def cn_to_int(s):
    if s.isdigit():
        return int(s)
    if s.startswith("十"):
        rest = s[1:]
        return 10 + (CN_NUM.get(rest, 0) if rest else 0)
    if "十" in s:
        left, _, right = s.partition("十")
        return CN_NUM.get(left, 0) * 10 + (CN_NUM.get(right, 0) if right else 0)
    return CN_NUM.get(s, 0)



def snapshot_dir_with_retry(root, rel="04-分镜", attempts=90, wait=2.0, min_md=5):
    """目录可能被并发进程反复移动/重建——一旦可见就整树快照到临时目录再解析。失败返回 None。"""
    import shutil
    import tempfile
    src = os.path.join(root, rel)
    for _ in range(attempts):
        try:
            if os.path.isdir(src) and os.listdir(src):
                tmp = tempfile.mkdtemp(prefix="browser_snap_")
                dst = os.path.join(tmp, rel)
                shutil.copytree(src, dst)
                n_md = sum(1 for dp, _, fns in os.walk(dst) for fn in fns if fn.endswith(".md"))
                if n_md >= min_md:
                    return dst
                import shutil as _sh
                _sh.rmtree(tmp, ignore_errors=True)  # 空壳快照（并发重建窗口），重试
        except OSError:
            pass
        time.sleep(wait)
    print(f"  [警告] {rel} 持续不可见（项目正被并发改动），相关提示词将缺失")
    return None


def _walk_mds(base):
    files = []
    for dp, _, fns in os.walk(base):
        for fn in fns:
            if fn.endswith(".md"):
                files.append(os.path.join(dp, fn))
    return files


def discover_storyboard_mds(root):
    """{集号: 路径}。集号优先取文件名「第NNN集」，否则取稿内标题汉字集号。

    发现顺序：单层 glob（最稳）→ ** 递归 glob → os.walk 兜底，全部为空才放弃。
    """
    base = os.path.join(root, "04-分镜")

    base = os.environ.get("BROWSER_04_DIR") or snapshot_dir_with_retry(root) or os.path.join(root, "04-分镜")

    def one_level():
        return (sorted(glob.glob(os.path.join(base, "*", "*.md"))) +
                sorted(glob.glob(os.path.join(base, "*.md"))))

    def star_star():
        return sorted(glob.glob(os.path.join(base, "**", "*.md"), recursive=True))

    def via_walk():
        return sorted(_walk_mds(base))

    for fn in (one_level, star_star, via_walk):
        files = scan_with_retry(fn, "04-分镜 分镜稿")
        if files:
            return _map_episodes(files)
    print("  [警告] 04-分镜 未发现任何分镜稿")
    return {}


def _map_episodes(files):
    out = {}
    head_pat = re.compile(r"^##\s*第([^集\n]*)集-一场(\d{1,3})（", re.M)
    for path in files:
        ep = None
        fm = re.search(r"第(\d{2,4})集", os.path.basename(path))
        if fm:
            ep = int(fm.group(1))
        else:
            text = read_text(path)
            hm = head_pat.search(text)
            if hm:
                ep = cn_to_int(hm.group(1))
        if ep is None:
            print(f"  [警告] 无法识别集号，跳过：{path}")
            continue
        out.setdefault(ep, path)
    return out


def parse_storyboard_md(ep, path):
    """解析一份分镜稿 → (集标题, [{no,title,prompt,shots}])。提示词＝标题后第一个 fenced 块。"""
    text = read_text(path)
    title = ""
    m = re.search(r"^#\s*第\d+集\s*(.+?)\s*(?:·|$)", text, re.M)
    if m:
        title = m.group(1).strip()
    scenes = []
    head_pat = re.compile(r"^##\s*第[^集\n]*集-一场(\d{1,3})（([^）]*)）", re.M)
    heads = list(head_pat.finditer(text))
    for i, m in enumerate(heads):
        no = int(m.group(1))
        stitle = m.group(2).strip()
        seg_end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        seg = text[m.end():seg_end]
        pm = re.search(r"```[a-z]*\s*\n(.*?)```", seg, re.S)
        prompt = pm.group(1).strip() if pm else None
        shots = None
        if prompt:
            ev = re.search(r"【事件脚本】\n(.*?)(?=\n【|$)", prompt, re.S)
            if ev:
                shots = len(re.findall(r"\d+\s*[-–—]\s*\d+\s*秒\s*[：:]", ev.group(1)))
        scenes.append({"no": no, "title": stitle, "prompt": prompt, "shots": shots})
    return title, scenes


# ------------------------------------------------------------- 预演图

def scan_previews(root):
    out = {}
    root05 = os.path.join(root, "05-分镜图或预演图")
    eps = scan_with_retry(lambda: [d for d in (os.listdir(root05) if os.path.isdir(root05) else [])
                                    if re.match(r"^第\d{2,4}集$", d)],
                          "05-分镜图或预演图 集目录")
    for d in eps or []:
        ep = int(re.match(r"^第(\d{2,4})集$", d).group(1))
        ep_dir = os.path.join(root05, d)
        for sc in scan_with_retry(lambda d=d: os.listdir(ep_dir), f"{d} 场目录"):
            sm = re.match(r"^场(\d{1,3})$", sc)
            if not sm:
                continue
            sc_dir = os.path.join(ep_dir, sc)
            png, duizhao, cells = None, None, None
            for f in sorted(os.listdir(sc_dir)):
                if f.lower().endswith(".png"):
                    png = os.path.join("05-分镜图或预演图", d, sc, f).replace(os.sep, "/")
                elif f == "镜头对照.md":
                    duizhao = read_text(os.path.join(sc_dir, f))
                    cm = re.search(r"共\s*(\d+)\s*格", duizhao)
                    if cm:
                        cells = int(cm.group(1))
            out.setdefault(ep, {})[int(sm.group(1))] = {
                "png": png, "duizhao": duizhao, "cells": cells}
    return out


def build_episodes(previews, sb_map):
    episodes = []
    for ep in sorted(set(list(previews.keys()) + list(sb_map.keys()))):
        title, sb_scenes = ("", [])
        path = sb_map.get(ep)
        if path:
            title, sb_scenes = parse_storyboard_md(ep, path)
        found = previews.get(ep, {})
        rows = [{"no": s["no"], "title": s["title"], "prompt": s["prompt"],
                 "shots": s.get("shots")} for s in sb_scenes]
        seen = {s["no"] for s in sb_scenes}
        for no in sorted(found):
            if no not in seen:
                rows.append({"no": no, "title": "", "prompt": None, "shots": None})
        rows.sort(key=lambda r: r["no"])
        scenes = []
        for r in rows:
            info = found.get(r["no"], {})
            png = info.get("png")
            scenes.append({
                "no": r["no"], "title": r["title"] or "", "prompt": r["prompt"],
                "png": png, "duizhao": info.get("duizhao"), "cells": info.get("cells"),
                "shots": r.get("shots"),
                "status": "ready" if png else "missing",
            })
        episodes.append({"no": ep, "dir": f"第{ep:03d}集", "title": title, "scenes": scenes})
    return episodes


# ------------------------------------------------------------- HTML

def build_html(root, manifest):
    js = json.dumps(manifest, ensure_ascii=False).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__MANIFEST__", js)
    out = os.path.join(root, "素材与分镜图浏览器.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    if not os.path.isdir(root):
        print(f"项目根不存在：{root}")
        sys.exit(1)
    print(f"项目根：{root}")

    print("① 解析素材提示词（02-资产／资产）…")
    prompt_entries = load_asset_prompts(root)
    print(f"   提示词条目：{len(prompt_entries)}")
    print("② 扫描素材图（03-素材）…")
    assets, unmatched = scan_assets(root, prompt_entries)
    total_assets = sum(len(v) for v in assets.values())
    with_prompt = sum(1 for v in assets.values() for a in v if a["prompt"])
    if unmatched:
        print(f"   [警告] 无法解析文件名：{unmatched}")
    print(f"   素材 {total_assets} 张；已关联提示词 {with_prompt} 张")
    print("③ 解析分镜稿（04-分镜）+ 扫描预演图（05-分镜图或预演图）…")
    previews = scan_previews(root)
    sb_map = discover_storyboard_mds(root)
    episodes = build_episodes(previews, sb_map)
    total_scenes = sum(len(e["scenes"]) for e in episodes)
    ready = sum(1 for e in episodes for s in e["scenes"] if s["status"] == "ready")
    no_prompt_scenes = sum(1 for e in episodes for s in e["scenes"] if not s["prompt"])
    mismatches = []
    for e in episodes:
        for s in e["scenes"]:
            if s["cells"] is not None and s["shots"] is not None and s["cells"] != s["shots"]:
                mismatches.append(f"第{e['no']:03d}集 场{s['no']:02d}：宫格 {s['cells']} 格 vs 分镜稿 {s['shots']} 镜")
    print(f"   集 {len(episodes)} · 场次 {total_scenes} · 已出图 {ready} · 缺图 {total_scenes - ready}")
    print(f"   场次缺提示词 {no_prompt_scenes} 条；宫格/镜头不一致 {len(mismatches)} 场")
    for line in mismatches:
        print("    ", line)
    if not total_assets and not total_scenes:
        print("  [警告] 项目内未发现可浏览内容，仍会输出空看板")

    manifest = {
        "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "totalScenes": total_scenes,
        "totalReady": ready,
        "totalAssets": total_assets,
        "episodes": episodes,
        "assets": assets,
    }
    print("④ 生成网页 …")
    out = build_html(root, manifest)
    size = os.path.getsize(out) / 1024 / 1024
    print(f"✅ 已生成 {out}（{size:.1f} MB）—— 双击即可打开")


if __name__ == "__main__":
    main()
