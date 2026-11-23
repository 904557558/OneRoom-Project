const {chromium}=require('playwright-core');
(async()=>{
 const b=await chromium.launch({executablePath:'C://Program Files (x86)//Microsoft//Edge//Application//msedge.exe',headless:true,args:['--no-sandbox']});
 const p=await b.newPage({viewport:{width:1080,height:640},deviceScaleFactor:1});
 const errs=[];
 await p.goto('file:///Z:/WorkBuddy/yijianwu-game/room_full_layout.html',{waitUntil:'load',timeout:180000});
 await p.waitForTimeout(2200);
 await p.evaluate(()=>{ if(typeof enterEdit==='function') enterEdit(null); else if(typeof toggleDeco==='function') toggleDeco(); });
 await p.waitForTimeout(900);
 const r=await p.evaluate(()=>{
   const box=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return{x:+b.x.toFixed(1),y:+b.y.toFixed(1),w:+b.width.toFixed(1),h:+b.height.toFixed(1),right:+b.right.toFixed(1),bottom:+b.bottom.toFixed(1)};};
   const disp=s=>{const e=document.querySelector(s);return e?getComputedStyle(e).display:'MISSING';};
   return{top:box('#buildTop'),lib:box('#libPanel'),editOps:disp('#editOps'),tools:disp('#tools'),clock:disp('#clock'),
          spacer:!!document.querySelector('#buildTop .bt-spacer'),soft:document.getElementById('stage').classList.contains('softmode')};
 });
 console.log('LAYOUT',JSON.stringify(r));
 if(!r.soft)errs.push('未进入软装态');
 if(!r.top||!r.lib)errs.push('顶栏或家具库缺失');
 else{
   if(r.top.h>90)errs.push('顶栏过高 h='+r.top.h);
   if(r.top.right>r.lib.x+1)errs.push('顶栏与家具库重叠');
   if(Math.abs(r.lib.right-1080)>3)errs.push('家具库未贴右缘 right='+r.lib.right);
   if(Math.abs(r.lib.y)>1||Math.abs(r.lib.bottom-640)>1)errs.push('家具库未布满右侧全高 y='+r.lib.y+' bottom='+r.lib.bottom);
 }
 if(r.editOps!=='none')errs.push('底部重复操作条仍显示: '+r.editOps);
 if(r.tools!=='none')errs.push('编辑态左侧跟随/楼层小按钮仍显示');
 if(r.clock!=='none')errs.push('编辑态时钟卡片仍显示');
 if(!r.spacer)errs.push('顶栏缺少右推 spacer');
 await p.screenshot({path:'Z:/WorkBuddy/yijianwu-game/_layout_clean.png'});
 // 硬装态同样检查一次
 await p.evaluate(()=>{ if(typeof switchEditTab==='function') switchEditTab('hard'); });
 await p.waitForTimeout(700);
 const r2=await p.evaluate(()=>{
   const e=document.querySelector('#buildTop'),b=e.getBoundingClientRect(),box=document.querySelector('#buildBox').getBoundingClientRect();
   return{top:{x:+b.x.toFixed(1),y:+b.y.toFixed(1),h:+b.height.toFixed(1),right:+b.right.toFixed(1)},boxRight:+box.right.toFixed(1),ops:getComputedStyle(document.querySelector('#editOps')).display};
 });
 console.log('LAYOUT_HARD',JSON.stringify(r2));
   if(r2.top.x<r2.boxRight)errs.push('硬装顶栏压住左侧工具箱');
 if(r2.top.h>90)errs.push('硬装顶栏过高 h='+r2.top.h);
 await p.screenshot({path:'Z:/WorkBuddy/yijianwu-game/_layout_clean_hard.png'});
 await b.close();
 console.log(errs.length?'FAIL '+errs.join(' | '):'PASS layout clean');
 process.exit(errs.length?1:0);
})().catch(e=>{console.error('ERROR',e);process.exit(1);});
