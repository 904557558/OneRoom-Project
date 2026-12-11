/* ============================================================
   愤怒的小鸟 · 大肥鱼陪玩 / 代打桥接层 (v2)
   ------------------------------------------------------------
   · 游戏本体：开源 Angry Birds clone（lrusso/AngryBirds，Phaser 2 + p2）
     位于 vendor/full/，本体一行不改。
   · 懒加载：loader.html → full/AngryBirdsGame.htm
   · 自动推进启动链：Preloader → Splash → Disclaimer(点一下) → SplashGame → Menu
   · v2 新增：大肥鱼角色自动瞄准发射。
     读 Phaser 状态里的 pole / bird / enemies / blocks，按抛物线反推弹弓拖拽点，
     再用原生 pointer/mouse 事件走本体自己的 onDown→move→onUp→throwBird 流程，
     不直接改 velocity、不绕过规则、不改本体文件。
   ============================================================ */
(function(){
'use strict';

var api=null, mode='normal', role='fish', realLoaded=false;
var CALIB={g:300,factor:8,samples:0,fails:{}};
var bootTimer=null, chatTimer=null, autoTimer=null, resultTimer=null;
var lastSpeakAt=0, speakSeq=0, lastShotAt=0, autoOffset=0, autoWonNotified=false;
var lastResult='', lastThinkGestureAt=0;
var pendingTimers=[];

function frame(){ return api&&typeof api.frame==='function'?api.frame():null; }
function gameWin(){ try{ var f=frame(); return f&&f.contentWindow; }catch(e){ return null; } }
function say(text,opt){
  if(!api||typeof api.speak!=='function'||!text)return;
  opt=opt||{};
  try{
    api.speak(String(text),{key:++speakSeq,minGap:Number(opt.minGap)||3,force:!!opt.force,chance:opt.chance==null?1:opt.chance});
    lastSpeakAt=Date.now();
  }catch(e){}
}
/* 角色动作：宿主 kit 的 gesture 复用五子棋预留素材（思考/欢呼/气急败坏）。
   胜负反馈不限谁在玩，独立看快照；思考只在真要出手时低频触发。 */
function gesture(kind,ms){ try{if(api&&typeof api.gesture==='function')api.gesture(kind,ms);}catch(e){} }
function thinkGesture(){
  var now=Date.now();
  if(now-lastThinkGestureAt<6000)return;
  lastThinkGestureAt=now; gesture('think',2600);
}
function watchResult(){
  var w=gameWin(), a=w&&w.__yjwAngryApi;
  var s=a&&typeof a.snapshot==='function'?a.snapshot():null;
  if(!s||s.state!=='AngryBirds.Game'){lastResult='';return;}
  // 不能用 bird.flying 判失败：本体 endTurn 后仍留着 bird.body 引用，飞行标记会一直是 true。
  // 回合结束(turnInProgress=false) + 鸟用光 + 猪还在，才是真失败。
  var res=s.gameWon?'won':((s.birdsLeft<=0&&s.aliveEnemies>0&&!s.turnInProgress)?'lost':'');
  if(!res){lastResult='';return;}
  if(res===lastResult)return;
  lastResult=res;
  gesture(res==='won'?'cheer':'angry');
  say(res==='won'?'全清！漂亮。':'哎呀，鸟用完了，再来一次。',{force:true});
}
function startResultWatch(){ if(!resultTimer)resultTimer=setInterval(watchResult,900); }
function stopResultWatch(){ if(resultTimer){clearInterval(resultTimer);resultTimer=null;} lastResult=''; }
function state(){
  try{ var w=gameWin(); return w&&w.game&&w.game.state?w.game.state.current:null; }catch(e){ return null; }
}
function g(){
  try{ var w=gameWin(); return w&&w.game?w.game:null; }catch(e){ return null; }
}
function gs(){
  try{ var gg=g(); return gg&&gg.state&&gg.state.states?gg.state.states['AngryBirds.Game']||null:null; }catch(e){ return null; }
}
function later(fn,ms){
  var w=gameWin();
  var t=(w&&w.setTimeout)?w.setTimeout(fn,ms):setTimeout(fn,ms);
  pendingTimers.push(t);
  return t;
}
function clearPending(){
  var w=gameWin();
  pendingTimers.forEach(function(t){try{ if(w&&w.clearTimeout)w.clearTimeout(t);else clearTimeout(t); }catch(e){} });
  pendingTimers=[];
}

/* ---------- 懒加载：点开游戏才把 iframe 从引导页切到完整本体 ---------- */
function loadReal(){
  if(realLoaded||!api)return;
  var f=frame(); if(!f)return;
  realLoaded=true;
  try{
    var src=String(f.src||'').split('#')[0];
    f.src=src.replace('loader.html','full/AngryBirdsGame.htm')+'#'+mode;
    f.addEventListener('load',function(){ bootKick(); });
  }catch(e){ realLoaded=false; }
}

/* 向 iframe 画布派发一次点击（Phaser 输入靠 canvas 上的 pointer） */
function tap(x,y){
  var w=gameWin(); if(!w)return false;
  try{
    var c=w.document.querySelector('canvas'); if(!c)return false;
    var r=c.getBoundingClientRect();
    var cx=typeof x==='number'?x:r.width/2, cy=typeof y==='number'?y:r.height/2;
    var px=r.left+cx*(r.width/c.width), py=r.top+cy*(r.height/c.height);
    var evOpts={bubbles:true,cancelable:true,clientX:px,clientY:py,button:0,pointerId:1,pointerType:'mouse',isPrimary:true};
    c.dispatchEvent(new w.PointerEvent('pointerdown',evOpts));
    c.dispatchEvent(new w.PointerEvent('pointerup',evOpts));
    c.dispatchEvent(new w.MouseEvent('mousedown',{bubbles:true,clientX:px,clientY:py,button:0}));
    c.dispatchEvent(new w.MouseEvent('mouseup',{bubbles:true,clientX:px,clientY:py,button:0}));
    return true;
  }catch(e){ return false; }
}

/* ---------- 自动推进启动链 ---------- */
var bootSteps=0, openedFirstLevel=false;
function bootKick(){
  if(bootTimer)clearInterval(bootTimer);
  bootSteps=0;
  bootTimer=setInterval(function(){
    var st=state();
    if(!st)return;
    if(st==='AngryBirds.Preloader'||st==='AngryBirds.Splash'){
      if(bootSteps<2){ tap(); bootSteps++; }
    }else if(st==='AngryBirds.Disclaimer'){
      tap();
    }else if(st==='AngryBirds.SplashGame'){
      // 自动进 Menu
    }else if(api.decide && api.running() && st==='AngryBirds.LevelSelector' && !openedFirstLevel){
      var gg=g(), selection=gg.state.states[st];
      if(!gg.state._pendingState&&typeof selection.startLevel==='function'){
        openedFirstLevel=true;
        selection.startLevel('1');
      }
    }else if(api.decide && api.running() && st==='AngryBirds.EpisodeIntro' && openedFirstLevel){
      var intro=g().state.states[st];
      if(intro.buttonNext && intro.buttonNext.events.onInputUp)
        intro.buttonNext.events.onInputUp.dispatch();
    }else if(st==='AngryBirds.Game'){
      clearInterval(bootTimer);bootTimer=null;
      exposeApi();syncPlay();
    }else if(st==='AngryBirds.Menu'){
      if(api.decide && api.running() && !openedFirstLevel){
        g().state.start('AngryBirds.LevelSelector');return;
      }
      clearInterval(bootTimer);bootTimer=null;
      try{ exposeApi(); }catch(e){}
      syncPlay();
      say('弹弓准备好了！大肥鱼来瞄一发。',{force:true});
    }
  },700);
}

/* ---------- 抛物线反推：算出弹弓拖拽点（世界坐标） ---------- */
function planShot(ox,oy,tx,ty,opt){
  opt=opt||{};
  var G=CALIB.g, FACTOR=CALIB.factor, MAX=1000;
  var minX=24,maxX=180,minY=170,maxY=370;
  var best=null,bestScore=Infinity;
  for(var t=0.35;t<=2.01;t+=0.05){
    var vx=(tx-ox)/t;
    var vy=(ty-oy-0.5*G*t*t)/t;
    var dx=ox-vx/FACTOR, dy=oy-vy/FACTOR;
    var cdx=Math.max(minX,Math.min(maxX,dx));
    var cdy=Math.max(minY,Math.min(maxY,dy));
    if(cdx>maxX-18&&cdy>320)cdy=320; // 本体避让弹弓柱规则
    var speed=Math.sqrt(vx*vx+vy*vy);
    var err=Math.sqrt((cdx-dx)*(cdx-dx)+(cdy-dy)*(cdy-dy));
    var inRange=dx>=minX&&dx<=maxX&&dy>=minY&&dy<=maxY&&speed<=MAX*0.97&&!(cdx>maxX-18&&cdy>320);
    var score=inRange?(t*0.6+Math.abs(speed-620)*0.0008):(1000+err*12+Math.max(0,speed-MAX)*3+t*0.3);
    if(score<bestScore){
      bestScore=score;
      best={t:Math.round(t*100)/100,vx:Math.round(vx),vy:Math.round(vy),
            dragX:Math.round(cdx),dragY:Math.round(cdy),speed:Math.round(speed),
            error:Math.round(err),exact:!!inRange,poleX:ox,poleY:oy};
    }
  }
  return best;
}

/* ---------- 开放给大肥鱼的 API（挂到 iframe 的 window） ---------- */
function exposeApi(){
  var w=gameWin(); if(!w)return;
  if(w.__yjwAngryApi)return;

  function snap(){
    var gg=g(), st=state(), inst=gs();
    var out={state:st,w:gg&&gg.width||782,h:gg&&gg.height||440,level:null,
      cameraX:gg&&gg.camera?Math.round(gg.camera.x):0,
      pole:null,bird:null,enemies:[],blocks:[],aliveEnemies:0,totalEnemies:0,
      birdsLeft:0,turnInProgress:false,gameWon:false};
    try{ if(typeof w.GAME_LEVEL_SELECTED!=='undefined')out.level=w.GAME_LEVEL_SELECTED; }catch(e){}
    if(!inst)return out;
    try{
      out.pole={x:Math.round(inst.pole.x),y:Math.round(inst.pole.y)};
      out.bird=inst.bird?{x:Math.round(inst.bird.x),y:Math.round(inst.bird.y),
        ready:!!inst.isBirdReady,flying:!!inst.bird.body,alive:inst.bird.alpha>=0.5}:null;
      out.turnInProgress=!!inst.turnInProgress;
      out.gameWon=!!inst.gameWon;
      out.birdsLeft=Number(inst.availableBirdsCounter)||0;
      out.totalEnemies=Number(inst.totalNumEnemies)||0;
      out.aliveEnemies=Number(inst.totalNumEnemies)-Number(inst.countDeadEnemies)||0;
    }catch(e){}
    try{
      ['enemies','blocks'].forEach(function(kind){
        var grp=inst[kind]; if(!grp||!grp.children)return;
        grp.children.forEach(function(o){
          if(!o||!o.position)return;
          var alive=o.alive!==false&&o.alpha>=0.99;
          var item={x:Math.round(o.x),y:Math.round(o.y),alive:alive,
            key:String(o.key||o.texture&&o.texture.key||'')};
          out[kind].push(item);
        });
      });
    }catch(e){}
    return out;
  }

  function pickTarget(offset){
    var s=snap();
    var alive=s.enemies.filter(function(e){return e.alive;});
    if(!alive.length)return null;
    alive.sort(function(a,b){return b.y-a.y||a.x-b.x;});
    var e=alive[(Number(offset)||0)%alive.length];
    var supports=s.blocks.filter(function(b){
      return b.alive&&b.y>e.y&&Math.abs(b.x-e.x)<95;
    }).sort(function(a,b){return b.y-a.y||Math.abs(a.x-e.x)-Math.abs(b.x-e.x);});
    // 单猪关卡直接打猪本身更稳；多猪再打底下支撑引发坍塌
    var useSupport=s.aliveEnemies>1&&supports.length>0;
    var t=useSupport?supports[0]:e;
    return {x:t.x,y:t.y+(useSupport?0:2),kind:useSupport?'support':'enemy',
      enemy:{x:e.x,y:e.y},birdsLeft:s.birdsLeft};
  }

  /* ---------- 规则强化：多候选打分 + 出手后自校准 ---------- */
  function candidates(){
    var s=snap(), out=[];
    var alive=s.enemies.filter(function(e){return e.alive;});
    alive.forEach(function(e){
      var key='e:'+e.x+','+e.y;
      var value=140+(s.aliveEnemies===1?30:0)-(CALIB.fails[key]||0)*35;
      out.push({x:e.x,y:e.y+2,kind:'enemy',key:key,value:value});
    });
    s.blocks.filter(function(b){return b.alive;}).forEach(function(b){
      var near=alive.filter(function(e){return e.y<b.y&&Math.abs(e.x-b.x)<100;});
      if(!near.length)return;
      var key='b:'+b.x+','+b.y;
      var value=40+near.length*55-(CALIB.fails[key]||0)*25;
      out.push({x:b.x,y:b.y,kind:'support',key:key,value:value});
    });
    return out;
  }
  function rankShots(offset){
    var s=snap(); if(!s.pole)return null;
    var list=candidates(), scored=[];
    list.forEach(function(c){
      var plan=planShot(s.pole.x,s.pole.y,c.x,c.y);
      if(!plan)return;
      var cost=plan.t*18+Math.abs(plan.speed-620)*0.03+plan.error*2;
      scored.push({target:c,plan:plan,score:c.value-cost});
    });
    scored.sort(function(a,b){return b.score-a.score;});
    if(!scored.length)return null;
    var n=Math.min(scored.length,3);
    return scored[(Number(offset)||0)%n];
  }
  function applyCalibration(samples,plan){
    try{
      if(samples.length<4||!plan||!plan.poleX)return;
      var t0=samples[0].t, pts=samples.filter(function(p){return p.t-t0<=700&&p.x>samples[0].x;});
      if(pts.length<3)return;
      var last=pts[pts.length-1], dt=(last.t-t0)/1000;
      if(dt<=0)return;
      var vx=(last.x-samples[0].x)/dt;
      if(vx>20){
        var pull=plan.poleX-plan.dragX;
        if(pull>8){
          var factor=vx/pull;
          if(factor>4&&factor<14)CALIB.factor=CALIB.factor*0.7+factor*0.3;
        }
        var scale=vx/Math.max(1,plan.vx);
        var vy=plan.vy*scale;
        var gv=2*(last.y-plan.poleY-vy*dt)/(dt*dt);
        if(gv>120&&gv<600)CALIB.g=CALIB.g*0.7+gv*0.3;
      }
      CALIB.samples++;
      var shot=w.__yjwAngryLastShot||{}, nowSnap=snap();
      var sameLevel=shot.level==null||shot.level===nowSnap.level;
      if(shot.key&&sameLevel){
        if(typeof shot.aliveBefore==='number'&&nowSnap.aliveEnemies>=shot.aliveBefore)CALIB.fails[shot.key]=(CALIB.fails[shot.key]||0)+1;
        else delete CALIB.fails[shot.key];
      }
      w.__yjwAngryCalib={g:Math.round(CALIB.g),factor:Math.round(CALIB.factor*100)/100,samples:CALIB.samples};
    }catch(e){}
  }

  function dispatch(type,x,y){
    var c=w.document.querySelector('canvas'); if(!c)return false;
    var r=c.getBoundingClientRect();
    var px=r.left+x*(r.width/c.width), py=r.top+y*(r.height/c.height);
    var down=type!=='up';
    var mouse={bubbles:true,cancelable:true,clientX:px,clientY:py,button:0,
      buttons:down?1:0,which:1,view:w};
    var ptr={bubbles:true,cancelable:true,clientX:px,clientY:py,button:0,
      buttons:down?1:0,pointerId:1,pointerType:'mouse',isPrimary:true,view:w};
    try{ c.dispatchEvent(new w.PointerEvent('pointer'+type,ptr)); }catch(e){}
    try{ c.dispatchEvent(new w.MouseEvent('mouse'+type,mouse)); }catch(e){}
    return true;
  }

  function shootAt(x,y,opt){
    opt=opt||{};
    var inst=gs(); if(!inst||!inst.isBirdReady||inst.bird.body||inst.turnInProgress)return null;
    var pole=inst.pole, cam=(g()&&g().camera?g().camera.x:0);
    var plan=opt.plan||planShot(pole.x,pole.y,Number(x)||pole.x+400,Number(y)||pole.y,opt);
    if(!plan)return null;
    var sx=pole.x-cam, sy=pole.y;
    var ex=plan.dragX-cam, ey=plan.dragY;
    try{
      var ss=snap();
      w.__yjwAngryLastShot={target:{x:Number(x),y:Number(y)},plan:plan,at:Date.now(),
        key:opt.key||'',level:ss.level,aliveBefore:ss.aliveEnemies};
    }catch(e){}
    dispatch('down',sx,sy);
    later(function(){
      dispatch('move',ex,ey);
      later(function(){
        dispatch('up',ex,ey);
        var samples=[], started=Date.now();
        var sampler=w.setInterval(function(){
          try{ var t=gs(); if(t&&t.bird&&t.bird.body)samples.push({t:Date.now()-started,x:t.bird.x,y:t.bird.y}); }catch(e){}
        },40);
        later(function(){ try{w.clearInterval(sampler);}catch(e){} applyCalibration(samples,plan); },6000);
      },Number(opt.hold)||420);
    },Number(opt.delay)||90);
    return plan;
  }

  w.__yjwAngryApi={
    version:2,
    ready:function(){ var st=state(); return st==='AngryBirds.Menu'||st==='AngryBirds.Game'; },
    state:function(){ return state(); },
    startLevel:function(n){
      var gg=g(); if(!gg)return false;
      try{
        gg.state.start('AngryBirds.LevelSelector');
        setTimeout(function(){
          try{ if(typeof w.GAME_LEVEL_SELECTED!=='undefined')w.GAME_LEVEL_SELECTED=String(n||1); }catch(e){}
        },50);
        return true;
      }catch(e){ return false; }
    },
    tap:function(x,y){ return tap(x,y); },
    snapshot:snap,
    pickTarget:pickTarget,
    rankShots:function(offset){ return rankShots(offset); },
    calibration:function(){ return {g:CALIB.g,factor:CALIB.factor,samples:CALIB.samples,fails:CALIB.fails}; },
    availableTargets:function(){
      var pole=snap().pole;
      if(!pole)return [];
      return candidates().filter(function(c){return !!planShot(pole.x,pole.y,c.x,c.y);})
        .map(function(c){return {id:c.key,kind:c.kind,x:c.x,y:c.y,misses:CALIB.fails[c.key]||0};});
    },
    shootTarget:function(id){
      var target=candidates().find(function(c){return c.key===id;});
      return target&&shootAt(target.x,target.y,{key:target.key});
    },
    aimAt:function(x,y,opt){ return planShot(gs().pole.x,gs().pole.y,Number(x),Number(y),opt); },
    shootAt:shootAt,
    autoShot:function(opt){
      opt=opt||{};
      var best=rankShots(0);
      if(best&&(CALIB.fails[best.target.key]||0)>=2)best=rankShots(opt.offset||1)||best;
      if(!best)return {ok:false,reason:'no-target'};
      var plan=shootAt(best.target.x,best.target.y,
        {hold:opt.hold||420,plan:best.plan,key:best.target.key});
      return {ok:!!plan,target:best.target,plan:plan,score:best.score};
    }
  };
}

/* ---------- 大肥鱼代打：只在 fish 角色 + 非轻松观赏时启动 ---------- */
var AUTO_LINES=['看准支撑，这一发要塌了。','打底下那根，上面的猪会跟着掉。','角度差不多，松手！','这发留给最下面那只。'];
function stopAuto(){ if(autoTimer){clearInterval(autoTimer);autoTimer=null;} }
function stopChat(){ if(chatTimer){clearInterval(chatTimer);chatTimer=null;} }
var modelPending=false,lastModelShot=null,lastModelAttemptAt=0;
function startAuto(){
  if(autoTimer)return;
  autoTimer=setInterval(async function(){
    if(!api||role!=='fish'||mode==='easy'||typeof api.running!=='function'||!api.running())return;
    var w=gameWin(), a=w&&w.__yjwAngryApi;
    if(!a||typeof a.autoShot!=='function')return;
    var s=typeof a.snapshot==='function'?a.snapshot():null;
    if(!s||s.state!=='AngryBirds.Game')return;
    if(s.gameWon){ autoWonNotified=true; return; }   // 胜负动作/台词由 watchResult 统一处理
    autoWonNotified=false;
    if(!s.bird||!s.bird.ready||s.bird.flying||s.turnInProgress)return;
    var now=Date.now(); if(now-lastShotAt<3200)return;
    if(api.decide){
      if(modelPending||now-lastModelAttemptAt<1800)return;
      var host=api, targets=a.availableTargets();
      if(!targets.length)return;
      lastModelAttemptAt=now;modelPending=true;
      try {
        var action=await host.decide({level:s.level,birdsLeft:s.birdsLeft,
          pole:s.pole,enemies:s.enemies.filter(function(e){return e.alive;}),
          targets:targets,lastShot:lastModelShot,aliveEnemies:s.aliveEnemies});
        if(!action||api!==host||!host.running()||gameWin()!==w||role!=='fish'||mode==='easy')return;
        if(action.action!=='shoot'||!targets.some(function(t){return t.id===action.target;})){
          host.report('模型没有选择可射目标',true);return;
        }
        var fresh=a.snapshot();
        if(fresh.level!==s.level||fresh.gameWon||!a.shootTarget(action.target)){
          host.report('目标已移动或回合已结束，重新观察',true);return;
        }
        lastShotAt=Date.now();
        lastModelShot={target:action.target,aliveBefore:s.aliveEnemies};
        thinkGesture();
        host.report('已发射 · ' + action.target +
          (typeof action.comment==='string'&&action.comment?' · '+action.comment:''));
      } catch(error) {
        if(host.running())host.report(error.message,true);
      } finally { modelPending=false; }
      return;
    }
    var r=a.autoShot({offset:autoOffset++});
    if(r&&r.ok){
      lastShotAt=now;
      thinkGesture();
      if(r.target&&r.target.kind==='support')say(AUTO_LINES[autoOffset%2],{minGap:6});
      else say(AUTO_LINES[2+(autoOffset%2)],{minGap:6});
    }
  },800);
}
function startChat(){
  if(chatTimer)return;
  chatTimer=setInterval(function(){
    var st=state();
    if(st==='AngryBirds.Game'&&role!=='fish'&&Math.random()<0.3){
      var lines=['瞄准猪窝底下的支撑，塌得最快。','试试打木架的关节处。','绿猪全清掉就过关啦。','这一发留着打那个高处的猪。'];
      say(lines[Math.floor(Math.random()*lines.length)]);
    }
  },22000);
}
function syncPlay(){
  if(!realLoaded)return;
  var autoMode=(role==='fish'&&mode!=='easy');
  if(autoMode){ stopChat(); startAuto(); }
  else { stopAuto(); startChat(); }
}

/* ---------- 通用控件契约 ---------- */
window.__yjwPluginBridge_angrybirds_fish={
  onReady:function(a){
    api=a;reset();
  },
  onOpen:function(a){
    api=a;
    say('来打鸟啦！',{force:true});
    loadReal();
    startResultWatch();
    syncPlay();
  },
  onMode:function(id){ mode=id==='easy'?'easy':'normal'; syncPlay(); },
  onRole:function(id){ role=id||'human'; syncPlay(); },
  onRun:function(on,a){
    if(a)api=a;
    if(!on){ stopAuto();stopChat();clearPending(); }
    else { bootKick(); syncPlay(); }
  },
  onScale:function(){},
  onClose:function(){
    stopAuto();stopChat();stopResultWatch();clearPending();lastModelShot=null;reset();
  }
};

function reset(){
  openedFirstLevel=false;
  stopResultWatch();
  bootSteps=0;lastSpeakAt=0;speakSeq=0;lastShotAt=0;autoOffset=0;autoWonNotified=false;lastThinkGestureAt=0;
  if(bootTimer){clearInterval(bootTimer);bootTimer=null;}
  if(chatTimer){clearInterval(chatTimer);chatTimer=null;}
  if(autoTimer){clearInterval(autoTimer);autoTimer=null;}
}
})();
