/* ============================================================
   植物大战僵尸 · 大肥鱼陪玩桥接层（完整原版 / 看局面决策版）
   ------------------------------------------------------------
   · 游戏本体：完整原版 pvz-web（50 关冒险，PixiJS），位于 vendor/full/
   · 大肥鱼只读 window.__yjwPvzApi：实体 ID / 血量 / 卡片冷却 / 地形 / 波次
   · 出手走游戏原生 place()/start()/collect()/restart()，不绕过规则
   · 已吸收参考方案：两栏说明书、条件等待、提交后复查、按预计到达位置拦截、
     拒绝后换格不重放；不加入“显式玩家接管锁”
   ============================================================ */
(function(){
'use strict';

var api=null, mode='normal', fishPlaying=true, pollTimer=null, chatTimer=null;
var realLoaded=false, lastActionAt=0, lastSpeakAt=0, saySeq=0, endSince=0, autoRestarted=false, endSpoken=false;
var actionCount=0, pending=[], blocked={};

/* ---------- 内置说明书：机制事实 / 操作要点 两栏（不展示给玩家） ---------- */
var MANUAL={
  boundary:'只依据游戏原生快照；快照没给的免疫、伤害类别、倒计时一律按未知处理。费用与冷却读当前 cards，不按说明书硬编码。',
  plants:{
    sunflower:{name:'向日葵',role:'经济',costRef:50,fact:'持续产出阳光。',use:'开局后排先种 3 株，别种在僵尸来路。',taboo:'前方没保护时容易被吃掉。'},
    sunshroom:{name:'阳光菇',role:'经济',costRef:25,fact:'夜晚经济植物，长大后产量提高。',use:'夜晚关卡先种，和大喷菇搭配。',taboo:'白天睡觉，不要在白天当主力。'},
    peashooter:{name:'豌豆射手',role:'输出',costRef:100,fact:'沿本行发射直线豌豆。',use:'主力输出，种在向日葵前方。',taboo:'气球僵尸不吃直线豌豆。'},
    repeater:{name:'双发射手',role:'输出',costRef:200,fact:'一次发两颗豌豆。',use:'经济起来后升级主力行。',taboo:'铁桶/巨人不要只靠普通豌豆硬磨。'},
    snowpea:{name:'寒冰射手',role:'控制',costRef:175,fact:'豌豆附带减速。',use:'僵尸快到家时优先补。',taboo:'减速不是冻结，仍需输出。'},
    chomper:{name:'食人花',role:'输出',costRef:150,fact:'吞食后需要消化，期间无法再吞。',use:'放在受保护的后排吃单个厚血目标。',taboo:'敌人贴脸时不要把它当即时拦截。'},
    fumeshroom:{name:'大喷菇',role:'输出',costRef:75,fact:'短程穿透，可打铁栅门。',use:'夜晚或铁门多的行优先。',taboo:'射程短，别种在最后排等它清场。'},
    puffshroom:{name:'小喷菇',role:'输出',costRef:0,fact:'免费短射程，夜晚可用。',use:'夜晚开局临时防守，不花阳光。',taboo:'白天睡觉，也不适合长期主力。'},
    wallnut:{name:'坚果墙',role:'防御',costRef:50,fact:'高血量挡路。',use:'种在射手前方，给输出争取时间。',taboo:'挡不住蹦极和从上方落下的威胁。'},
    tallnut:{name:'高坚果',role:'防御',costRef:125,fact:'比坚果墙更高，能挡撑杆类越过。',use:'撑杆/蹦极多的行优先。',taboo:'仍需要本行输出配合。'},
    potatomine:{name:'土豆雷',role:'爆发',costRef:25,fact:'埋下后需要武装时间。',use:'提前埋在僵尸必经格，防偷袭。',taboo:'贴脸时不要当即时拦截。'},
    cherrybomb:{name:'樱桃炸弹',role:'爆发',costRef:150,fact:'3x3 范围爆炸。',use:'僵尸扎堆或快破防时救场。',taboo:'只炸落地目标；未读到的空中状态按未知处理。'},
    jalapeno:{name:'火爆辣椒',role:'爆发',costRef:125,fact:'烧掉整行僵尸。',use:'一行多处威胁时比逐个补射手更划算。',taboo:'别为了单只普通僵尸浪费。'},
    garlic:{name:'大蒜',role:'防御',costRef:50,fact:'逼僵尸换道。',use:'把压力引到有输出的行。',taboo:'本身不输出，别单独堵路。'},
    cactus:{name:'仙人掌',role:'对空',costRef:125,fact:'能打空中目标。',use:'看到气球僵尸时优先补。',taboo:'对地输出一般，不替代主力射手。'},
    squash:{name:'窝瓜',role:'爆发',costRef:50,fact:'压下落点附近目标。',use:'厚血目标贴脸时救场。',taboo:'落点要预判，压空就没了。'},
    magnetshroom:{name:'磁力菇',role:'辅助',costRef:100,fact:'吸走铁质防具。',use:'铁桶/铁门多时补。',taboo:'夜晚外需要咖啡豆唤醒，按快照未知项处理。'}
  },
  zombies:{
    normal:{fact:'普通地面僵尸。',use:'直线射手即可应对。'},
    cone:{fact:'有路障，额外耐久。',use:'优先双发/投手，别只补单发。'},
    bucket:{fact:'铁桶，耐久很高。',use:'磁力菇或爆发/投手类更划算。'},
    football:{fact:'高速高耐久。',use:'提前拦截，别等贴脸再补救。'},
    pole:{fact:'会撑杆跳过第一个植物。',use:'高坚果或提前两层输出。'},
    balloon:{fact:'免疫普通直线攻击。',use:'仙人掌/杨桃/三叶草，不继续补普通射手。'},
    digger:{fact:'会从地下出现。',use:'后排留土豆雷或窝瓜，别把经济全压前排。'},
    gargantuar:{fact:'高血量巨人。',use:'爆发类 + 持续输出，按预计到达位置提前布置。'},
    bungee:{fact:'从上方落下降临。',use:'分散关键植物，别把经济挤在一格。'},
    default:{fact:'未知能力不猜。',use:'按血量、速度、所在行和预计到达时间处理。'}
  },
  rules:[
    '胜负：phase=won/lost 时停手，把按钮让给玩家',
    '开局：phase=ready 调 start；未真正进入 playing 不反复提交',
    '费用与冷却只读当前 snapshot，说明书数值只作参考',
    '每轮先复查上一手是否真的种下；没种上就换格，不在同一格重放',
    '按预计到达位置拦截，不按旧采样位置补墙',
    '气球不靠普通直线射手；食人花/土豆雷未就绪时不当即时拦截',
    '水路先睡莲、屋顶先花盆，按游戏原生规则落子',
    '拒绝后换格或换卡；等阳光、等冷却、等僵尸靠近都算一步'
  ]
};

function say(text,opt){
  if(!api||!api.speak||!text)return;
  opt=opt||{};
  try{
    api.speak(text,{key:++saySeq,minGap:Number(opt.minGap)||2,force:!!opt.force,chance:opt.chance==null?1:opt.chance});
    lastSpeakAt=Date.now();
  }catch(e){}
}

/* 角色动作：宿主 kit 提供 gesture（思考/欢呼/气急败坏），五子棋同款预留素材。
   思考低频触发，别每 450ms 重置一次锁，否则人物会一直定在思考段。 */
var lastThinkGestureAt=0;
function gesture(kind,ms){ try{if(api&&typeof api.gesture==='function')api.gesture(kind,ms);}catch(e){} }
function thinkGesture(){
  var now=Date.now();
  if(now-lastThinkGestureAt<6000)return;
  lastThinkGestureAt=now; gesture('think',2600);
}

function schedule(fn,ms){ if(pollTimer)clearTimeout(pollTimer); pollTimer=setTimeout(fn,ms); }
function frame(){ return api&&api.frame&&api.frame(); }
function gameWin(){ return frame()&&frame().contentWindow; }
function clamp(n,min,max){ return Math.max(min,Math.min(max,n)); }
function cellKey(row,col){ return row+','+col; }
function isBlocked(row,col){ return (blocked[cellKey(row,col)]||0)>Date.now(); }
function blockCell(row,col,ms){ blocked[cellKey(row,col)]=Date.now()+(ms||3500); }

/* ---------- 懒加载：点开游戏才把 iframe 从引导页切换到完整本体 ---------- */
function loadReal(){
  if(realLoaded||!api)return;
  var f=frame(); if(!f)return;
  realLoaded=true;
  try{
    var src=String(f.src||'').split('#')[0];
    f.src=src.replace('loader.html','full/index.html')+'#'+mode;
    f.addEventListener('load',function(){ endSince=0;autoRestarted=false;endSpoken=false;schedule(tick,1200);startChat(); });
  }catch(e){ realLoaded=false; }
}

function gameApi(){ try{ var w=gameWin(); return w&&w.__yjwPvzApi; }catch(e){ return null; } }
function snap(){ try{ var g=gameApi(); return g&&g.ready()?g.snapshot():null; }catch(e){ return null; } }
function startGame(){
  var g=gameApi(); if(!g)return false;
  try{
    var ret=g.start();
    // start() 在新版本体里返回 Promise；等它真正落地再决定是否重投
    if(ret&&typeof ret.then==='function'){
      ret.then(function(){},function(){});
      return true; // 已受理，由 verifyPending 按 phase 复查
    }
    return !!ret;
  }catch(e){ return false; }
}
function confirmIntro(){
  // 教学关第一关会先弹「第一株守护者 / 开始种植」确认面板，
  // 此时 game.phase 已是 ready，但必须由原生按钮确认才会显示草地。
  try{
    var w=gameWin(); if(!w)return false;
    var d=w.document||null; if(!d)return false;
    var nodes=d.querySelectorAll('button,input[type=button]');
    for(var i=0;i<nodes.length;i++){
      var t=(nodes[i].textContent||nodes[i].value||'').replace(/\s+/g,'');
      if(t==='开始种植'||t==='开始种植▶'){
        if(nodes[i].disabled)return false;
        nodes[i].click(); return true;
      }
    }
  }catch(e){}
  return false;
}

/* ---------- 陪聊：独立于出手 ---------- */
var IDLE=[
  '别急，我算算阳光。','这波我来盯。','花园交给我，放心。',
  '僵尸来了，稳住。','先攒阳光，后头有你好看的。','这条线我来守。'
];
function startChat(){
  if(chatTimer)clearInterval(chatTimer);
  chatTimer=setInterval(function(){
    if(!api||!fishPlaying||!api.running())return;
    if(Date.now()-lastSpeakAt<7000)return;
    var s=snap();
    if(!s||s.phase==='won'||s.phase==='lost')return;
    var text=null;
    if(s.mode==='bowling')text='看看传送带，再找一条合适的路线。';
    else if(s.sun<50)text='阳光有点紧，先攒一波。';
    else if(s.zombies&&s.zombies.some(function(z){return z.column<=3&&!z.dying;}))text='僵尸贴脸了，我加点输出。';
    else if(s.waveState&&s.waveState.final)text='最后一波，守住！';
    else if(s.wave>0&&s.wave===s.waveCount)text='最后一波，守住！';
    else text=IDLE[Math.floor(Math.random()*IDLE.length)];
    say(text,{minGap:3});
  },9000);
}

/* ---------- 提交后复查：不把 place 返回 true 当成效果达成 ---------- */
function verifyPending(s){
  var now=Date.now(), kept=[];
  for(var i=0;i<pending.length;i++){
    var p=pending[i], done=false;
    if(now-p.at<800){ kept.push(p); continue; }
    if(p.type==='plant'){
      done=(s.plants||[]).some(function(pl){ return pl.row===p.row&&pl.column===p.col&&pl.kind===p.kind; });
    }else if(p.type==='start'){
      done=s.phase==='playing';
    }else done=true;
    if(done)continue;
    if(now-p.at>1800){
      if(p.type==='plant'){
        blockCell(p.row,p.col,4000);
        if(Date.now()-lastSpeakAt>6000)say('刚才那格没种上，我换个位置。',{minGap:4});
      }
    }else kept.push(p);
  }
  pending=kept;
}

/* ---------- 决策：快照 + 两栏说明书 → 下一步 ---------- */
function decide(s){
  if(!s)return null;
  if(s.phase==='lost'||s.phase==='won')return {type:'end',phase:s.phase};
  if(s.phase==='ready'){
    // 教学关确认面板出现时，先点原生「开始种植」，避免卡在准备庭院
    if(confirmIntro())return {type:'intro'};
    return {type:'start'};
  }
  if(s.phase!=='playing')return null;

  // 成熟阳光先收，视野最清楚
  if((s.suns||[]).some(function(x){return x.ready;}))return {type:'collect'};

  var rows=(s.rows&&s.rows.length?s.rows.slice():[0,1,2,3,4]).sort(function(a,b){return a-b;});
  var terrain=s.terrain||{};
  var pool=terrain.pool!=null?terrain.pool:(s.level>=21);
  var roof=terrain.roof!=null?terrain.roof:(s.level>=41);

  var occupied={};
  (s.plants||[]).forEach(function(p){ occupied[p.row+','+p.column]=1; });
  (s.zombies||[]).forEach(function(z){ if(z.column>=0&&z.column<=9)occupied[z.row+','+z.column]=1; });
  (s.obstacles||[]).forEach(function(o){ occupied[o.row+','+o.column]=1; });

  function seed(kind){
    return (s.seeds||[]).filter(function(x){return x.kind===kind&&x.ready;})[0]||null;
  }
  function econCount(){
    return (s.plants||[]).filter(function(p){return p.kind==='sunflower'||p.kind==='sunshroom'||p.kind==='twinsunflower';}).length;
  }
  function hasSupport(row,kind){
    if(pool&&(row===2||row===3)&&kind!=='lilypad'&&kind!=='tanglekelp'&&kind!=='seashroom'){
      return (s.plants||[]).some(function(p){return p.row===row&&(p.kind==='lilypad'||p.kind==='cattail');});
    }
    if(roof&&kind!=='flowerpot'){
      return (s.plants||[]).some(function(p){return p.row===row&&p.kind==='flowerpot';});
    }
    return true;
  }
  function pickEmpty(row,min,max,preferred){
    var p=clamp(typeof preferred==='number'?preferred:min,min,max);
    for(var d=0;d<=Math.max(p-min,max-p);d++){
      var hi=p+d, lo=p-d;
      if(hi<=max&&!occupied[row+','+hi]&&!isBlocked(row,hi))return hi;
      if(d>0&&lo>=min&&!occupied[row+','+lo]&&!isBlocked(row,lo))return lo;
    }
    return -1;
  }
  // 12-09 修复「贴脸种射手」：射手只种在僵尸来路的后方（更靠左、家侧），
  // 绝不在僵尸当前/预计列附近补输出。优先挑「最后一株植物之后、且离僵尸 ≥ safeGap」的格。
  var SHOOTER_KINDS=['peashooter','repeater','snowpea','fumeshroom','puffshroom',
    'cabbagepult','melonpult','kernelpult','starfruit','chomper','cactus','blover'];
  function isShooter(kind){ return SHOOTER_KINDS.indexOf(kind)>=0; }
  function laneShooters(r){
    return (s.plants||[]).filter(function(p){return p.row===r&&isShooter(p.kind)&&!p.dying;});
  }
  function laneFrontZombie(r){
    var zs=(s.zombies||[]).filter(function(z){return z.row===r&&!z.dying&&!z.hypnotized&&!z.underground;});
    return zs.length?Math.min.apply(null,zs.map(projectedColumn)):99;
  }
  // 在 min..max 里挑一个「尽量靠右但仍远离僵尸」的输出格。
  // front 是僵尸预计列（越小越靠近家）：射手必须 < front - safeGap，否则等于贴脸。
  function pickSafeCol(row,min,max,front,safeGap){
    var ceiling=Math.min(max,front-(safeGap||3));
    if(ceiling<min)return -1;
    // 尽量靠前（大列）以获得更长射程覆盖，但守住安全距离
    var col=pickEmpty(row,min,ceiling,ceiling);
    if(col>=0)return col;
    return -1;
  }
  function plantAct(kind,row,col,reason){
    return {type:'plant',kind:kind,row:row,col:col,reason:reason};
  }
  function projectedColumn(z){
    var speed=Number(z.speed)||0.23;
    return clamp(Math.floor((z.x-speed*100*1.5-40)/80),0,9);
  }

  /* 12-09 规则强化：局面评估。只用快照已有字段，不猜机制。 */
  var POWER={
    sunflower:{dps:0,econ:25,def:0},sunshroom:{dps:0,econ:20,def:0},twinsunflower:{dps:0,econ:45,def:0},
    peashooter:{dps:20,econ:0,def:0},repeater:{dps:40,econ:0,def:0},snowpea:{dps:15,econ:0,def:0},
    fumeshroom:{dps:30,econ:0,def:0},puffshroom:{dps:15,econ:0,def:0},cabbagepult:{dps:25,econ:0,def:0},
    melonpult:{dps:45,econ:0,def:0},kernelpult:{dps:30,econ:0,def:0},cactus:{dps:18,econ:0,def:0},
    starfruit:{dps:25,econ:0,def:0},chomper:{dps:35,econ:0,def:0},wallnut:{dps:0,econ:0,def:400},
    tallnut:{dps:0,econ:0,def:700},garlic:{dps:0,econ:0,def:120}
  };
  function pinfo(kind){ return POWER[kind]||{dps:0,econ:0,def:0}; }
  function rowMetrics(r){
    var plants=(s.plants||[]).filter(function(p){return p.row===r&&!p.dying;});
    var dps=0,econ=0,def=0;
    plants.forEach(function(p){
      var q=pinfo(p.kind), wake=p.sleeping?0.3:1;
      dps+=q.dps*wake;econ+=q.econ*wake;def+=q.def*(p.healthRatio||1);
    });
    var zs=(s.zombies||[]).filter(function(z){return z.row===r&&!z.dying&&!z.hypnotized&&!z.underground;});
    var threat=0;
    zs.forEach(function(z){
      var near=clamp((10-(Number(z.column)||0))/10,0.2,1);
      var hp=Number(z.effectiveHealth)||Number(z.health)||270;
      threat+=hp*near/Math.max(1,Number(z.etaSec)||8);
    });
    return {dps:dps,econ:econ,def:def,threat:threat,need:threat/(dps*2+def/80+econ/25+1)};
  }
  function econTarget(){
    if(s.terrain&&s.terrain.roof)return 4;
    if(s.level<=3)return 3;
    if(s.level<=10)return 4;
    return 5;
  }

  /* ===== 移植 ChesterMargery/PvzLast 决策架构（12-09）=====
     顺序 if-return 改为「枚举候选动作 → 加权打分 → 选最高分」：
       score = 2.0*威胁削减 + 1.0*资源效率 + 1.5*战略价值 + 3.0*紧急度 + base/10
     四阶段（紧急/早期经济/中期平衡/后期强防）只负责生成候选，不再独占决策。
     安全距离（射手不贴脸）作为候选生成的硬约束保留。                       */

  // 每行威胁画像（按预计列排序，不只看当前列）
  var danger=rows.map(function(r){
    var zs=(s.zombies||[]).filter(function(z){return z.row===r&&!z.dying&&!z.hypnotized&&!z.underground;});
    var front=zs.length?Math.min.apply(null,zs.map(function(z){return z.column;})):99;
    var proj=zs.length?Math.min.apply(null,zs.map(projectedColumn)):99;
    var eta=zs.length?Math.min.apply(null,zs.map(function(z){return Number(z.etaSec)||999;})):999;
    var m=rowMetrics(r);
    return {row:r,front:front,projected:proj,eta:eta,count:zs.length,
      need:m.need,dps:m.dps,def:m.def,econ:m.econ,threat:m.threat,
      air:zs.some(function(z){return !!z.flying;}),
      armored:zs.some(function(z){return ['cone','bucket','football','gargantuar','zomboni','catapult'].indexOf(z.kind)>=0;}),
      boss:zs.some(function(z){return ['gargantuar','giga_gargantuar'].indexOf(z.kind)>=0;})};
  }).sort(function(a,b){return a.projected-b.projected||a.front-b.front||a.eta-b.eta;});
  var dbyRow={}; danger.forEach(function(d){dbyRow[d.row]=d;});

  // 阶段判定
  var critical=danger.filter(function(d){return d.count&&(d.projected<=2||d.eta<4);});
  var hasBoss=danger.some(function(d){return d.boss;});
  var late=!!(s.waveState&&s.waveState.final)||hasBoss||(s.wave||0)>Math.max(4,(s.waveCount||10)*0.8);
  var early=(econCount()<6&&(s.wave||0)<6);
  var ws=s.waveState||{}, rawIn=Number(ws.incomingIn)||0;
  var inSec=rawIn>100?rawIn/1000:rawIn;   // 本体 incomingIn 是毫秒

  // 候选动作集合
  var C=[];
  function cand(kind,row,col,base,reason){
    if(col<0||col>8||!hasSupport(row,kind))return;
    var sd=seed(kind); if(!sd)return;
    var cost=Number(sd.cost)||PLANT_COST_FALLBACK[kind]||0;
    if(s.sun<cost)return;
    C.push({type:'plant',kind:kind,row:row,col:col,reason:reason,base:base,cost:cost});
  }
  var PLANT_COST_FALLBACK={sunflower:50,sunshroom:25,peashooter:100,repeater:200,snowpea:175,
    wallnut:50,tallnut:125,cherrybomb:150,jalapeno:125,potatomine:25,squash:50,
    fumeshroom:75,puffshroom:0,cabbagepult:100,melonpult:300,kernelpult:125,magnetshroom:100,cactus:125};

  // ① 紧急态：僵尸贴脸 → 樱桃(100)/辣椒(95)/窝瓜(90)，与 PvzLast 一致
  var emergencyTargets=critical.slice(0,2);
  emergencyTargets.forEach(function(d){
    cand('cherrybomb',d.row,clamp(Math.floor(d.projected),0,4),100,'紧急樱桃');
    cand('jalapeno',d.row,0,95,'紧急清行');
    cand('squash',d.row,clamp(Math.floor(d.projected),0,4),90,'紧急压制');
    cand('potatomine',d.row,clamp(Math.floor(d.projected)-1,0,4),88,'紧急埋雷');
  });
  // ② 经济：向日葵后两列，目标 8 株（PvzLast），越多优先级越低（50 - count*5）
  if(early||econCount()<econTarget()){
    var eco=seed('sunflower')||seed('sunshroom')||seed('twinsunflower');
    if(eco){
      var ecoRows=rows.slice().sort(function(a,b){
        return (dbyRow[a]&&dbyRow[a].count||0)-(dbyRow[b]&&dbyRow[b].count||0);
      });
      ecoRows.forEach(function(er){
        if(pool&&(er===2||er===3))return;
        cand(eco.kind,er,pickEmpty(er,0,1,0),50-econCount()*5,'经济');
      });
    }
  }
  // ③ 屋顶花盆 / 水路睡莲（先决条件，给高 base 保证先落底座）
  rows.forEach(function(r){
    if(roof&&!hasSupport(r,'flowerpot'))cand('flowerpot',r,pickEmpty(r,0,2,1),70,'屋顶花盆');
    if(pool&&(r===2||r===3)&&!hasSupport(r,'lilypad'))cand('lilypad',r,pickEmpty(r,1,3,1),70,'水路睡莲');
  });

  // ④ 逐行防御/输出：墙(40+threat*20)、射手(35+threat*15)，射手守安全距离
  danger.forEach(function(d){
    var r=d.row; if(pool&&(r===2||r===3))return;
    if(!d.count)return;
    var own=laneShooters(r), front=d.projected;
    // 对空：气球行不堆普通射手
    if(d.air){
      ['cactus','starfruit','blover'].forEach(function(k){
        cand(k,r,pickSafeCol(r,1,5,front,3),45+d.need*15,'对空');
      });
    }
    var outOrder=d.armored
      ? ['magnetshroom','repeater','melonpult','kernelpult','cabbagepult','snowpea','peashooter','fumeshroom','starfruit','puffshroom']
      : ['repeater','melonpult','peashooter','snowpea','fumeshroom','cabbagepult','kernelpult','starfruit','puffshroom','chomper'];
    if(d.eta<8&&seed('snowpea'))outOrder=['snowpea'].concat(outOrder);
    if(late)outOrder=['melonpult','repeater','starfruit'].concat(outOrder);
    // 安全输出格：僵尸预计列 - 3 以左；没有就放弃该行射手候选（绝不贴脸）
    var col=pickSafeCol(r,1,5,front,3);
    if(col>=0&&own.length<2){
      for(var o=0;o<outOrder.length;o++){
        var sd=seed(outOrder[o]);
        if(sd){
          cand(outOrder[o],r,col,35+d.need*15,'输出');
          break;
        }
      }
    }
    // 无安全输出位且僵尸压境：爆发救场候选（可贴脸，因为炸完就没了）
    if(col<0&&front<6){
      ['potatomine','squash','cherrybomb','jalapeno'].forEach(function(k){
        cand(k,r,clamp(Math.floor(front)-1,0,4),82,'贴脸救场');
      });
    }
    // 墙：放在僵尸与射手之间，不越过已有输出格
    if(d.front<=6&&!rowMetrics(r).def){
      var wallMax=col>0?col-1:Math.max(0,Math.floor(front)-2);
      ['tallnut','wallnut'].forEach(function(k){
        cand(k,r,pickEmpty(r,0,wallMax,clamp(Math.floor(front)-2,0,wallMax)),40+d.need*20,'防御');
      });
    }
  });

  // ⑤ 波前预置：下一波 16 秒内到，裸行先补一株射手（仍守安全距离）
  if(inSec>0&&inSec<16&&(econCount()>=3||!seed('sunflower'))){
    rows.forEach(function(pr){
      if(pool&&(pr===2||pr===3))return;
      if(laneShooters(pr).length>=2||s.sun<150)return;
      var pre=seed('repeater')||seed('peashooter')||seed('fumeshroom')||seed('cabbagepult');
      if(!pre)return;
      var pc=pickSafeCol(pr,1,5,laneFrontZombie(pr),3);
      if(pc<0&&laneShooters(pr).length===0)pc=pickEmpty(pr,1,2,1);
      cand(pre.kind,pr,pc,48,'波前预置');
    });
    if(ws.flag)rows.forEach(function(pr){
      if(!rowMetrics(pr).def)cand('wallnut',pr,pickEmpty(pr,0,1,0),52,'旗帜波预置');
    });
  }
  // ⑥ 没威胁时补齐基础输出（每行 1~2 株）
  rows.forEach(function(r){
    if(pool&&(r===2||r===3))return;
    var own=laneShooters(r);
    if(own.length>=2)return;
    var basic=seed('repeater')||seed('peashooter')||seed('snowpea')||seed('fumeshroom')||seed('cabbagepult')||seed('puffshroom');
    if(!basic)return;
    var sc=pickSafeCol(r,1,3,laneFrontZombie(r),3);
    if(sc<0&&own.length===0)sc=pickEmpty(r,1,3,1);
    cand(basic.kind,r,sc,own.length?32:30,own.length?'补第二射手':'预备输出');
  });

  // ===== 加权打分（PvzLast 权重：威胁2.0 / 资源1.0 / 战略1.5 / 紧急3.0）=====
  var BEST=null;
  C.forEach(function(a){
    var q=pinfo(a.kind), rm=dbyRow[a.row]||{threat:0,need:0};
    var instant=['cherrybomb','jalapeno','doomshroom','squash','potatomine'].indexOf(a.kind)>=0;
    // 威胁削减：爆发类按本行威胁×2 + 贴脸加成；防御3；输出2
    var tr=instant?(rm.threat*2+(rm.projected<=3?5:0)):(q.def>0?3:(q.dps>0?2:0));
    // 资源效率：免费5；留 150 阳光3 / 75 阳光2 / 够用1
    var rest=s.sun-a.cost;
    var re=a.cost===0?5:(rest>=150?3:(rest>=75?2:1));
    // 战略价值：向日葵<8 株时 5-count*0.5；输出2
    var sv=q.econ>0?(econCount()<8?5-econCount()*0.5:0):(q.dps>0?2:0);
    // 紧急度：爆发类 + 本行有贴脸僵尸 = 10；威胁高 = 5
    var rowCrit=critical.some(function(d){return d.row===a.row;});
    var ur=instant?(rowCrit?10:(rm.threat>10?5:0)):(rowCrit?2:0);
    a.score=2.0*tr+1.0*re+1.5*sv+3.0*ur+a.base/10;
    if(!BEST||a.score>BEST.score)BEST=a;
  });
  if(BEST){
    try{ window.__yjwPvzAiScore={kind:BEST.kind,row:BEST.row,col:BEST.col,reason:BEST.reason,
      score:Math.round(BEST.score*10)/10,candidates:C.length,phase:early?'早期':(late?'后期':'中期')}; }catch(e){}
    return BEST;
  }

  // 条件等待：没候选就等到阳光/冷却/僵尸靠近
  var minCd=Infinity;
  (s.seeds||[]).forEach(function(x){if(x.cooldown>0&&x.cooldown<minCd)minCd=x.cooldown;});
  var nearestEta=danger.length?danger[0].eta:999;
  var sunShort=Math.max(0,50-(s.sun||0));
  var matureSun=(s.suns||[]).some(function(x){return x.ready;});
  var ms=900, reason='看局面';
  if(sunShort>0&&!matureSun){ms=Math.min(2600,Math.max(900,sunShort*15));reason='等阳光';}
  else if(minCd<Infinity){ms=Math.min(2400,Math.max(700,minCd/2));reason='等卡片';}
  else if(nearestEta<45){ms=Math.min(2600,Math.max(600,nearestEta*220));reason='等僵尸靠近';}
  return {type:'wait',ms:ms,reason:reason};
}

function bowlingCards() {
  var w = gameWin();
  return w ? Array.from(w.document.querySelectorAll('#seed-cards button[data-packet][data-plant]'))
    .filter(function(card){return !card.disabled && ['wallnut','explodenut'].includes(card.dataset.plant);}) : [];
}

async function modelBowl(s, host) {
  var packets = bowlingCards().map(function(card){
    return {id:Number(card.dataset.packet), kind:card.dataset.plant, name:card.getAttribute('aria-label')};
  });
  var zombies = s.zombies.filter(function(z){return !z.dying && !z.hypnotized;}).map(function(z){
    return {kind:z.kind, row:z.row, col:z.column, x:Math.round(z.x),
      health:z.effectiveHealth, etaSec:Math.round(z.etaSec*10)/10};
  });
  if (!packets.length || !zombies.length) return {type:'wait',ms:500};
  var action = await host.decide({
    mode:'bowling', level:s.level, wave:s.wave, rows:s.rows, packets:packets, zombies:zombies,
  });
  if (!action) return {type:'wait',ms:1800};
  if (action.action === 'wait') return {type:'wait',ms:700};
  var packet = packets.find(function(card){return card.id===action.packetId;});
  if (action.action === 'roll' && packet && s.rows.includes(action.row) &&
      Number.isInteger(action.col) && action.col >= 0 && action.col <= 2) {
    return {type:'roll',level:s.level,packet:packet,row:action.row,col:action.col,comment:action.comment};
  }
  return {type:'wait',ms:650};
}

function rollNut(g, act) {
  var live = g.snapshot();
  if (live.phase !== 'playing' || live.mode !== 'bowling' || live.level !== act.level || !live.rows.includes(act.row)) return false;
  var card = bowlingCards().find(function(button){
    return Number(button.dataset.packet)===act.packet.id && button.dataset.plant===act.packet.kind;
  });
  if (!card) return false;
  card.click();
  // Clicking the currently selected packet toggles it off. Click once more in that case.
  if (g.snapshot().selected !== act.packet.kind) card.click();
  return !g.issue(act.packet.kind,act.col,act.row) && g.plant(act.col,act.row);
}

async function modelAction(s, host) {
  if (s.mode === 'bowling') return modelBowl(s, host);
  var action = await host.decide({
    level: s.level, wave: s.wave, remainingWaves: s.waveCount - s.wave,
    sun: s.sun, rows: s.rows, terrain: s.terrain, seeds: s.seeds,
    plants: s.plants, zombies: s.zombies, obstacles: s.obstacles,
    readySuns: (s.suns || []).filter(function(sun){ return sun.ready; }).length,
  });
  if (!action) return {type:'wait',ms:3000};
  if (action.action === 'wait') return {type:'wait',ms:1600};
  var live = snap();
  if (!live || live.phase !== 'playing' || live.level !== s.level) return null;
  if (action.action === 'collect') return {type:'collect',comment:action.comment};
  var ready = (live.seeds || []).some(function(seed){
    return seed.kind === action.kind && seed.ready && seed.cost <= live.sun;
  });
  if (action.action === 'plant' && ready && live.rows.includes(action.row) &&
      Number.isInteger(action.col) && action.col >= 0 && action.col < 9 &&
      !isBlocked(action.row, action.col)) {
    return {type:'plant',kind:action.kind,row:action.row,col:action.col,comment:action.comment};
  }
  host.report('模型选择的卡片或格子当前不可用', true);
  return {type:'wait',ms:1200};
}

/* ---------- 主循环 ---------- */
var modelPending = false, openedAdventure = false;
async function tick(){
  try{ window.__yjwPvzAiTick=(window.__yjwPvzAiTick||0)+1; }catch(e){}
  if(!api||!api.running()||!fishPlaying){ schedule(tick,600); return; }
  var native=gameApi();
  if(api.decide && native && native.snapshot().screen==='menu'){
    var adventure=gameWin().document.getElementById('adventure');
    if(!openedAdventure && adventure && !adventure.disabled){
      openedAdventure=true;
      adventure.click();
    }
    schedule(tick,750);return;
  }
  var s=snap();
  if(!s){ schedule(tick,1000); return; }

  if(s.phase==='won'||s.phase==='lost'){
    if(!endSince)endSince=Date.now();
    if(!endSpoken){
      say(s.phase==='won'?'赢了！漂亮。':'哎呀，这波没守住。',{force:true,minGap:2});
      gesture(s.phase==='won'?'cheer':'angry');
      endSpoken=true;
    }
    if(Date.now()-endSince>10000&&!autoRestarted){
      autoRestarted=true;
      try{gameApi().restart();}catch(e){}
    }
    schedule(tick,1500); return;
  }
  endSince=0;autoRestarted=false;endSpoken=false;

  verifyPending(s);
  var host = api, source = frame(), act;
  if (host.decide && s.phase === 'playing') {
    if (modelPending) { schedule(tick, 400); return; }
    modelPending = true;
    try { act = await modelAction(s, host); }
    catch (error) { if (host.running()) host.report(error.message, true); }
    finally { modelPending = false; }
    if (host !== api || source !== frame() || !host.running() || !fishPlaying) return;
  } else {
    act = decide(s);
  }
  try{ window.__yjwPvzAiLast={type:act&&act.type,kind:act&&act.kind,row:act&&act.row,col:act&&act.col,reason:act&&act.reason,sun:s.sun,wave:s.wave,incoming:s.waveState&&s.waveState.incomingIn,at:Date.now()}; }catch(e){}
  if(!act){ schedule(tick,900); return; }
  if(act.type==='assetsWait'){ schedule(tick,400); return; }
  if(act.type==='intro'){ lastActionAt=Date.now(); schedule(tick,700); return; }
  if(act.type==='wait'){ schedule(tick,act.ms); return; }
  if(Date.now()-lastActionAt<450){ schedule(tick,300); return; }

  lastActionAt=Date.now();
  var g=gameApi(), ok=false;
  try{
    if(act.type==='start')ok=startGame();
    else if(act.type==='collect')ok=g.collect()>0;
    else if(act.type==='plant')ok=g.place(act.kind,act.col,act.row);
    else if(act.type==='roll')ok=rollNut(g,act);
  }catch(e){ ok=false; }

  if (act.type==='roll') {
    if(ok)thinkGesture();
    host.report((ok?'已滚出：':'这次未能滚出：')+
      (act.packet.name||act.packet.kind)+' · 第 '+(act.row+1)+' 路，第 '+(act.col+1)+' 格'+
      (typeof act.comment==='string'&&act.comment?' · '+act.comment:''),!ok);
  }
  if (host.decide && (act.type === 'plant' || act.type === 'collect')) {
    var label = act.type === 'plant' ? '第 ' + (act.row + 1) + ' 路 · 第 ' + (act.col + 1) + ' 格 · ' + act.kind : '收阳光';
    host.report((ok ? '已执行：' : '未执行：') + label +
      (typeof act.comment === 'string' && act.comment ? ' · ' + act.comment : ''), !ok);
  }

    if(act.type==='plant'){
    if(ok){
      actionCount++;
      thinkGesture();
      pending.push({type:'plant',kind:act.kind,row:act.row,col:act.col,at:Date.now()});
      if(act.reason==='爆发救场')say('尝尝这个！',{minGap:3});
    }else{
      // 拒绝/异常时不重放同一格，先问游戏原因再换格
      var issue='';
      try{ if(g&&g.issue)issue=g.issue(act.kind,act.col,act.row)||''; }catch(e){}
      blockCell(act.row,act.col,issue?4500:3500);
      if(Date.now()-lastSpeakAt>6000)say('换个位置试试。',{minGap:4});
    }
  }else if(act.type==='start'&&ok){
    thinkGesture();
    pending.push({type:'start',at:Date.now()});
    say('我开局啦。',{minGap:3});
  }
  schedule(tick,ok?650:500);
}

function syncSummary(){
  if(!api||!api.setSummary)return;
  api.setSummary((fishPlaying?'大肥鱼来种':'你来种')+' · 完整原版 · 会算战力与波次');
}

window.__yjwPluginBridge_pvz_fish={
  onReady:function(a){
    api=a;reset();syncSummary();
    if(a.frame&&a.frame())a.frame().addEventListener('load',function(){
      if(realLoaded){ endSince=0;autoRestarted=false;endSpoken=false;schedule(tick,1200);startChat(); }
    });
  },
  onOpen:function(a){
    api=a;syncSummary();
    say('这局我来守，先看看场上情况。',{force:true});
    loadReal();
  },
  onMode:function(id){ mode=id==='easy'?'easy':'normal'; syncSummary(); },
  onRole:function(id){ fishPlaying=(id!=='human'); syncSummary(); if(fishPlaying&&realLoaded)schedule(tick,600); },
  onRun:function(on,a){
    if(a)api=a;
    if(!on){
      if(pollTimer)clearTimeout(pollTimer);
      if(chatTimer)clearInterval(chatTimer);
      pending=[];blocked={};
    }else if(realLoaded){ schedule(tick,600);startChat(); }
  },
  onScale:function(){},
  onClose:function(){ if(pollTimer)clearTimeout(pollTimer); if(chatTimer)clearInterval(chatTimer); reset(); }
};

function reset(){
  openedAdventure=false;
  realLoaded=false;lastActionAt=0;endSince=0;autoRestarted=false;endSpoken=false;actionCount=0;
  pending=[];blocked={};
}
})();
