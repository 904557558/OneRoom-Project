const {chromium}=require('playwright-core');
(async()=>{
 const b=await chromium.launch({executablePath:'C://Program Files (x86)//Microsoft//Edge//Application//msedge.exe',headless:true,args:['--no-sandbox']});
 const p=await b.newPage({viewport:{width:1280,height:800},deviceScaleFactor:1});
 const errs=[];
 await p.goto('file:///Z:/WorkBuddy/yijianwu-game/room_full_layout.html',{waitUntil:'load',timeout:180000});
 await p.waitForTimeout(2200);

 const r=await p.evaluate(()=>{
   // 1) 共线相邻三段（每段1格）应合并成一段长3
   var segs=[{x:-1,z:0,w:1,d:0.14,h:2,k:'inner',wt:'full'},
             {x:0,z:0,w:1,d:0.14,h:2,k:'inner',wt:'full'},
             {x:1,z:0,w:1,d:0.14,h:2,k:'inner',wt:'full'}];
   var merged=mergeWallSegs(segs);
   // 2) 拐角（横+竖）不合并
   var corner=mergeWallSegs([{x:0,z:0,w:2,d:0.14,h:2,k:'inner',wt:'full'},
                             {x:1,z:0.5,w:0.14,d:1,h:2,k:'inner',wt:'full'}]);
   // 3) 不同类型/高度不合并
   var mixed=mergeWallSegs([{x:-0.5,z:0,w:1,d:0.14,h:2,k:'inner',wt:'full'},
                            {x:0.5,z:0,w:1,d:0.14,h:2,k:'inner',wt:'fence'},
                            {x:1.5,z:0,w:1,d:0.14,h:1,k:'inner',wt:'full'}]);
   // 4) 门窗洞仍切段：一根长墙中间有窗，切段后应剩两段、洞口保留
   var saved=SHELL_CFG.openings;
   SHELL_CFG.openings=[{x:0,z:0,w:1,d:0.14,h:1.6,floor:0,win:true}];
   var pieces=wallPiecesForOpenings({x:0,z:0,w:4,d:0.14,h:2,k:'inner',wt:'full'},0);
   SHELL_CFG.openings=saved;
   // 5) merge 不改原始数据
   var orig=[{x:-0.5,z:0,w:1,d:0.14,h:2,k:'inner',wt:'full'},
             {x:0.5,z:0,w:1,d:0.14,h:2,k:'inner',wt:'full'}];
   var snapshot=JSON.stringify(orig);
   mergeWallSegs(orig);
   var unchanged=snapshot===JSON.stringify(orig);
   // 6) 实际场景：默认北墙两段被门洞隔开，不应合并
   var north=mergeWallSegs((SHELL_CFG.walls||[]).filter(function(w){return Math.abs(w.z+3.08)<0.2;}));
   return{mergedCount:merged.length,mergedW:merged[0]&&+merged[0].w.toFixed(2),
          cornerCount:corner.length,mixedCount:mixed.length,
          pieces:pieces.length,pieceSpans:pieces.map(function(x){return +x.w.toFixed(2);}),
          unchanged:unchanged,northCount:north.length};
 });
 console.log('WALL_MERGE',JSON.stringify(r));
 if(r.mergedCount!==1||Math.abs(r.mergedW-3)>0.01)errs.push('共线相邻未合并成3');
 if(r.cornerCount!==2)errs.push('拐角被错误合并');
 if(r.mixedCount!==3)errs.push('不同类型/高度被错误合并');
 if(r.pieces!==2||Math.abs(r.pieceSpans[0]-1.5)>0.05||Math.abs(r.pieceSpans[1]-1.5)>0.05)errs.push('门窗洞切段异常');
 if(!r.unchanged)errs.push('merge 改写了原始数据');
 if(r.northCount!==2)errs.push('门洞两侧墙被错误合并');

 // 建造一段相邻墙：视觉段数应少于数据段数
 const live=await p.evaluate(()=>{
   SHELL_CFG=defaultShell();
   var arr=bmWalls();arr.length=0;
   for(var i=0;i<4;i++)arr.push({x:i-5,z:1.5,w:1,d:0.14,h:2,k:'inner',wt:'full'});
   buildShell();
   var dataSegs=arr.length,viewSegs=mergeWallSegs(arr).length;
   return{dataSegs,viewSegs};
 });
 console.log('LIVE',JSON.stringify(live));
 if(live.dataSegs!==4||live.viewSegs!==1)errs.push('实建墙未合并为单段');

 await b.close();
 console.log(errs.length?'FAIL '+errs.join(' | '):'PASS wall merge');
 process.exit(errs.length?1:0);
})().catch(e=>{console.error('ERROR',e);process.exit(1);});
