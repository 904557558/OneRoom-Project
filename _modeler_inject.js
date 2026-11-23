/* ===== 建模调试台覆盖层：在游戏 HTML 脚本执行完后注入 ===== */
(function(){
  var MKEY='oneRoom3D_modelcfg';
  var cfg=mcfgRead()||{v:1,ts:Date.now(),furnSize:{}};
  cfg.furnSize=cfg.furnSize||{};

  // ---------- 1. 隐藏所有玩法 UI，只留画布 ----------
  var hide=['panel','hud','hotbar','statDock','log','log0','clock','sceneTag','scenePicker',
    'actmenu','sayBubble','loopBadge','achbar','bag','toast','bridgeStatus','diaryView',
    'editOps','editTag','editCorner','radial','libPanel','shellPanel','buildHint','buildTop',
    'compTag','moodNow','personaNow','companion','modeTag','autoinfo','actline','prog','progfill','btnFloor','btnFollow',
    'helpView','achView','startScreen','wallExit'];
  hide.forEach(function(id){var e=document.getElementById(id);if(e)e.style.display='none';});
  // 角色精灵与阴影：从场景移除（loop 每帧会把 visible 设回 true，仅设 visible 无效）
  try{if(typeof spr!=='undefined'&&spr&&spr.parent)spr.parent.remove(spr);}catch(e){}
  try{if(typeof sh!=='undefined'&&sh&&sh.parent)sh.parent.remove(sh);}catch(e){}
  try{setInterval(function(){if(typeof spr!=='undefined'&&spr&&spr.parent)spr.parent.remove(spr);if(typeof sh!=='undefined'&&sh&&sh.parent)sh.parent.remove(sh);},500);}catch(e){}
  // 停掉自动 AI 与天气自动切换（场景定格，方便看模型）
  try{clearInterval(autoTimer);autoTimer=null;}catch(e){}
  try{if(typeof setTimeMode==='function')setTimeMode('manual');}catch(e){}
  // 角色跟随关掉
  try{if(typeof setPlayMode==='function')setPlayMode('free');}catch(e){}
  // 覆盖 buildBox 里的建造工具提示为建模台风格；默认进入建造态显示网格
  try{if(typeof enterBuild==='function'&&!building)enterBuild();}catch(e){}
  try{if(typeof roomGrid!=='undefined'&&roomGrid)roomGrid.visible=true;}catch(e){}

  // ---------- 2. 注入建模台样式 ----------
  var css=''
    +'#mzTop{position:absolute;left:0;right:0;top:0;height:46px;z-index:60;display:flex;align-items:center;gap:8px;padding:0 14px;background:rgba(28,34,40,.94);border-bottom:1px solid rgba(255,255,255,.12);color:#e8edf2;font-family:system-ui,sans-serif;font-size:12px}'
    +'#mzTop .mz-brand{font-size:14px;font-weight:600;color:#7fd4e6;margin-right:6px}'
    +'#mzTop .mz-sub{color:#8b97a4;margin-right:auto}'
    +'#mzTop button,#mzLeft button,#mzRight button{font-family:system-ui,sans-serif;cursor:pointer;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.08);color:#dfe7ee;border-radius:7px;padding:5px 11px;font-size:11px;transition:all .15s}'
    +'#mzTop button:hover,#mzLeft button:hover,#mzRight button:hover{background:rgba(127,212,230,.2);border-color:#7fd4e6}'
    +'#mzTop button.on{background:#2f8fa3;border-color:#5fc4d8;color:#fff}'
    +'#mzLeft{position:absolute;left:0;top:46px;bottom:0;width:168px;z-index:55;background:rgba(30,36,42,.93);border-right:1px solid rgba(255,255,255,.1);overflow-y:auto;padding:12px 10px;color:#d7dee5;font-family:system-ui,sans-serif;font-size:12px}'
    +'#mzLeft .mz-gh{font-size:11px;color:#7f8d9b;margin:10px 0 6px;text-transform:uppercase;letter-spacing:.5px}'
    +'#mzLeft .mz-room{margin:8px 0 4px;color:#9fb0c0;font-size:11px;font-weight:600}'
    +'#mzLeft .mz-item{display:flex;justify-content:space-between;align-items:center;padding:6px 8px;margin:3px 0;border:1px solid rgba(255,255,255,.1);border-radius:7px;cursor:pointer;background:rgba(255,255,255,.04)}'
    +'#mzLeft .mz-item:hover{background:rgba(127,212,230,.14);border-color:#5fc4d8}'
    +'#mzLeft .mz-item.sel{background:rgba(47,143,163,.32);border-color:#7fd4e6;color:#fff}'
    +'#mzLeft .mz-item .mz-sz{font-size:10px;color:#7f9aa6}'
    +'#mzLeft .mz-tools{display:grid;grid-template-columns:1fr 1fr;gap:5px;margin-top:6px}'
    +'#mzRight{position:absolute;right:0;top:46px;bottom:0;width:230px;z-index:55;background:rgba(30,36,42,.93);border-left:1px solid rgba(255,255,255,.1);overflow-y:auto;padding:14px;color:#d7dee5;font-family:system-ui,sans-serif;font-size:12px}'
    +'#mzRight .mz-t{font-size:13px;font-weight:600;color:#fff;margin-bottom:4px}'
    +'#mzRight .mz-hint{font-size:10px;color:#7f8d9b;line-height:1.5;margin-bottom:14px}'
    +'#mzRight .mz-row{margin:12px 0}'
    +'#mzRight .mz-row label{display:flex;justify-content:space-between;font-size:11px;margin-bottom:5px;color:#aebbc7}'
    +'#mzRight .mz-row label b{color:#7fd4e6;font-weight:600}'
    +'#mzRight input[type=range]{width:100%;height:4px;accent-color:#5fc4d8;cursor:pointer}'
    +'#mzRight .mz-num{width:58px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);color:#fff;border-radius:5px;padding:2px 5px;font-size:11px;text-align:center}'
    +'#mzRight .mz-sec{border-top:1px solid rgba(255,255,255,.1);margin-top:16px;padding-top:12px;font-size:11px;color:#8b97a4}'
    +'#mzRight select,#mzRight input[type=color]{width:100%;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);color:#fff;border-radius:6px;padding:5px;font-size:11px;margin-top:5px}'
    +'#mzSave{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);z-index:60;background:rgba(28,34,40,.94);border:1px solid rgba(127,212,230,.4);border-radius:12px;padding:9px 16px;color:#7fd4e6;font-family:system-ui,sans-serif;font-size:11px}'
    +'#mzSave button{margin:0 5px;font-family:system-ui,sans-serif;cursor:pointer;border:1px solid #5fc4d8;background:#2f8fa3;color:#fff;border-radius:7px;padding:6px 14px;font-size:11px}'
    +'#mzSave button.gh{background:transparent;color:#9fb0c0;border-color:rgba(255,255,255,.2)}';
  var st=document.createElement('style');st.textContent=css;document.head.appendChild(st);

  // ---------- 3. 顶栏 ----------
  var top=document.createElement('div');top.id='mzTop';
  top.innerHTML='<span class="mz-brand">◈ 房间建模台</span>'
    +'<span class="mz-sub">仅房子建模 · 尺寸实时预览 · 导出后正式游戏通用</span>'
    +'<button id="mzDay" class="on">白天</button><button id="mzNight">夜晚</button>'
    +'<button id="mzF0" class="on">1F</button><button id="mzF1">2F</button>';
  document.body.appendChild(top);

  // ---------- 4. 左侧家具库 ----------
  var left=document.createElement('div');left.id='mzLeft';
  var ROOMS=[['living','客厅'],['kitchen','厨房'],['bedroom','卧室'],['bathroom','卫生间'],['balcony','户外']];
  var lh='<div class="mz-gh">家具库 · 点选调尺寸</div>';
  ROOMS.forEach(function(r){
    var items=Object.keys(LIB_BY_ID).filter(function(id){return LIB_BY_ID[id].room===r[0];});
    if(!items.length)return;
    lh+='<div class="mz-room">'+r[1]+' ('+items.length+')</div>';
    items.forEach(function(id){
      var d=LIB_BY_ID[id],ov=cfg.furnSize[id];
      var sz=ov?(ov.w+'×'+ov.d+'×'+ov.h):(d.w+'×'+d.d+'×'+d.h);
      lh+='<div class="mz-item" data-id="'+id+'"><span>'+d.name+'</span><span class="mz-sz">'+sz+'</span></div>';
    });
  });
  lh+='<div class="mz-gh">建造工具</div><div class="mz-tools" id="mzTools">'
    +'<button data-tool="wall">画墙</button><button data-tool="room">房间</button>'
    +'<button data-tool="door">门窗</button><button data-tool="paint">地板</button>'
    +'<button data-tool="stair">楼梯</button><button data-tool="erase">拆除</button>'
    +'</div>';
  left.innerHTML=lh;document.body.appendChild(left);

  // ---------- 5. 右侧属性面板 ----------
  var right=document.createElement('div');right.id='mzRight';
  right.innerHTML='<div class="mz-t">未选中家具</div><div class="mz-hint">从左侧点一个家具，这里会显示它的宽/深/高。拖动滑块即时改变屋里所有同名家具，所见即所得。</div><div id="mzProps"></div>'
    +'<div class="mz-sec">装修预览</div>'
    +'<div class="mz-row"><label>地板材质</label><select id="mzFloorKind"><option value="plain">纯色</option><option value="wood">木纹</option><option value="tile">瓷砖</option><option value="carpet">地毯</option><option value="cement">水泥</option><option value="wallpaper">壁纸</option><option value="panel">木饰面</option><option value="marble">大理石</option></select></div>'
    +'<div class="mz-row"><label>地板颜色 <input type="color" id="mzFloorColor" value="#c99a61" style="width:46px;height:22px;padding:0"></label></div>'
    +'<div class="mz-row"><label>墙面颜色 <input type="color" id="mzWallColor" value="#fbf8f2" style="width:46px;height:22px;padding:0"></label></div>';
  document.body.appendChild(right);

  // ---------- 6. 底部导出/导入 ----------
  var save=document.createElement('div');save.id='mzSave';
  save.innerHTML='<span id="mzStatus" style="margin-right:10px">改动自动存本地</span>'
    +'<button class="gh" id="mzExport">导出配置</button><button class="gh" id="mzImport">导入配置</button>'
    +'<button id="mzApplyGame">应用到正式游戏</button>';
  document.body.appendChild(save);

  // ---------- 7. 选中家具 → 显示尺寸滑块 ----------
  var selId=null;
  function rebuildSize(id,w,d,h){
    cfg.furnSize[id]={w:+w.toFixed(2),d:+d.toFixed(2),h:+h.toFixed(2)};
    // 重建所有同名实例（含副本）
    FURN.slice().forEach(function(f){
      var base=f.baseId||f.id;if(base!==id)return;
      var wasOn=f.lamp?!!f.lamp.on:false,hadManual=f.lamp?f.lamp.manual:null;
      if(f.lamp){if(f.lamp.light)scene.remove(f.lamp.light);if(f.lamp.bulb)room.remove(f.lamp.bulb);f.lamp=null;}
      if(f.node){room.remove(f.node);f.node=null;}
      pickables=pickables.filter(function(p){return p.userData.furn!==f;});
      f.w=cfg.furnSize[id].w;f.d=cfg.furnSize[id].d;f.h=cfg.furnSize[id].h;
      buildFurnNode(f);
      if(f.flag==='lamp'){addFurnLamp(f);f.lamp.on=wasOn;f.lamp.manual=hadManual;}
    });
    cfg.ts=Date.now();persist();
    refreshListSize(id);
  }
  function slider(row,key,val,min,max,step){
    return '<div class="mz-row"><label>'+key+' <span class="mz-num-w"><input class="mz-num" type="number" step="'+step+'" value="'+val+'" data-num="'+key+'"></span></label>'
      +'<input type="range" min="'+min+'" max="'+max+'" step="'+step+'" value="'+val+'" data-range="'+key+'"></div>';
  }
  function selectFurn(id){
    selId=id;
    Array.prototype.forEach.call(document.querySelectorAll('.mz-item'),function(e){e.classList.toggle('sel',e.getAttribute('data-id')===id);});
    var d=LIB_BY_ID[id],ov=cfg.furnSize[id]||{w:d.w,d:d.d,h:d.h};
    document.querySelector('#mzRight .mz-t').textContent=d.name;
    document.querySelector('#mzRight .mz-hint').textContent='原型 '+id+' · 拖动即时改所有同名家具';
    document.getElementById('mzProps').innerHTML=slider('', '宽 W',ov.w,0.3,4,0.05).replace('<label>宽 W','<label>宽 W')
      +slider('','深 D',ov.d,0.3,4,0.05)+slider('','高 H',ov.h,0.2,4,0.05)
      +'<button id="mzReset" style="margin-top:6px">恢复原型尺寸</button>';
    var ranges=document.querySelectorAll('#mzProps input[type=range]');
    var nums=document.querySelectorAll('#mzProps input[type=number]');
    function cur(){return{w:+ranges[0].value,d:+ranges[1].value,h:+ranges[2].value};}
    function onch(){var v=cur();nums[0].value=v.w;nums[1].value=v.d;nums[2].value=v.h;rebuildSize(id,v.w,v.d,v.h);}
    ranges.forEach(function(r){r.addEventListener('input',onch);});
    nums.forEach(function(n,i){n.addEventListener('change',function(){ranges[i].value=n.value;onch();});});
    document.getElementById('mzReset').onclick=function(){delete cfg.furnSize[id];rebuildSize(id,d.w,d.d,d.h);};
  }
  function refreshListSize(id){
    var e=document.querySelector('.mz-item[data-id="'+id+'"] .mz-sz');
    if(e&&cfg.furnSize[id]){var o=cfg.furnSize[id];e.textContent=o.w+'×'+o.d+'×'+o.h;}
  }
  Array.prototype.forEach.call(document.querySelectorAll('.mz-item'),function(e){
    e.addEventListener('click',function(){selectFurn(this.getAttribute('data-id'));});
  });
  // 工具按钮映射到已有建造工具
  Array.prototype.forEach.call(document.querySelectorAll('#mzTools button'),function(e){
    e.addEventListener('click',function(){
      if(typeof bmTool_==='function')bmTool_(this.getAttribute('data-tool'));
    });
  });

  // ---------- 8. 顶栏：白天/夜晚、楼层 ----------
  function setScene(night){
    document.getElementById('mzDay').classList.toggle('on',!night);
    document.getElementById('mzNight').classList.toggle('on',night);
    phaseOverride=night?5:2;lastPhase=-2;
    if(typeof setDayGoal==='function')setDayGoal();
    if(typeof tickDaylight==='function')tickDaylight();
  }
  document.getElementById('mzDay').onclick=function(){setScene(false);};
  document.getElementById('mzNight').onclick=function(){setScene(true);};
  document.getElementById('mzF0').onclick=function(){if(typeof bmSetFloor==='function')bmSetFloor(0);document.getElementById('mzF0').classList.add('on');document.getElementById('mzF1').classList.remove('on');};
  document.getElementById('mzF1').onclick=function(){if(typeof bmSetFloor==='function')bmSetFloor(1);document.getElementById('mzF1').classList.add('on');document.getElementById('mzF0').classList.remove('on');};

  // ---------- 9. 装修预览 ----------
  function hex2int(h){return parseInt(String(h).replace('#',''),16);}
  document.getElementById('mzFloorKind').onchange=function(){SHELL_CFG.floors.living.kind=this.value;if(typeof buildShell==='function')buildShell();cfg.shell=SHELL_CFG;persist();};
  document.getElementById('mzFloorColor').oninput=function(){SHELL_CFG.floors.living.color=hex2int(this.value);if(typeof buildShell==='function')buildShell();cfg.shell=SHELL_CFG;persist();};
  document.getElementById('mzWallColor').oninput=function(){SHELL_CFG.wall.color=hex2int(this.value);if(typeof buildShell==='function')buildShell();cfg.shell=SHELL_CFG;persist();};

  // ---------- 10. 持久化 / 导出 / 导入 / 应用游戏 ----------
  function persist(){
    cfg.ts=Date.now();
    try{
      if(window.modelCfg&&typeof window.modelCfg.writeModelCfg==='function')window.modelCfg.writeModelCfg(cfg);
    }catch(e){}
    try{localStorage.setItem(MKEY,JSON.stringify(cfg));}catch(e){}
    var st=document.getElementById('mzStatus');if(st)st.textContent='已保存 '+new Date().toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit'});
  }
  document.getElementById('mzExport').onclick=function(){
    var txt=JSON.stringify(cfg,null,2);
    try{navigator.clipboard.writeText(txt);}catch(e){}
    var ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();
    try{document.execCommand('copy');}catch(e){}
    document.body.removeChild(ta);
    var st=document.getElementById('mzStatus');if(st)st.textContent='配置已复制到剪贴板';
  };
  document.getElementById('mzImport').onclick=function(){
    var txt=prompt('粘贴建模配置 JSON：');
    if(!txt)return;
    try{
      var c=JSON.parse(txt);if(c&&c.v===1){cfg=c;localStorage.setItem(MKEY,JSON.stringify(cfg));location.reload();}
    }catch(e){alert('配置格式不对：'+e.message);}
  };
  document.getElementById('mzApplyGame').onclick=function(){
    cfg.shell=SHELL_CFG;persist();
    var st=document.getElementById('mzStatus');if(st)st.textContent='✓ 已写入共享配置，重启正式游戏即生效';
  };
  // 初始：把当前硬装带进配置
  cfg.shell=cfg.shell||SHELL_CFG;
  // 应用已有尺寸覆盖
  try{applyModelSizes();}catch(e){}
})();
