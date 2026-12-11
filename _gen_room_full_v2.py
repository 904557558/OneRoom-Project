# -*- coding: utf-8 -*-
"""《一间屋》完整 3D 布局 v2：恢复 V19 动作 + 家具旋转 + 网格寻路/碰撞/站位。"""
import argparse
import base64
import json
from pathlib import Path

from _make_modeler import make_modeler

BASE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--assets', type=Path, default=BASE, help='素材根目录（默认仓库根目录）')
parser.add_argument('--output', type=Path, default=BASE, help='页面产物根目录（默认仓库根目录）')
parser.add_argument('--prepare-desktop', action='store_true', help='同时生成建模台和两个 Electron 页面入口')
args = parser.parse_args()
ROOT = args.assets.resolve()

# 新合集：默认家具与装修可选库，统一从 glb_new 读取并内联
MODEL_NAMES = [
    'fridge','stove','bed','table','sofa','sink','dining','toilet','washbasin',
    'mirror','computer','shelf','tv','cabinet','drawer','nightstand','plant','plant2',
    'armchair','pcChair','chairL','chairR','table2',
    'barstool','roundTable','diningChair','showerSet','sideTable',
    'floorLamp','pendantLight','storageBench','coatRack','washingMachine',
]
required = [ROOT / name for name in ('three.min.js', 'GLTFLoader.js', '_sheet_q79.webp')]
required.extend(ROOT / 'glb_new' / (name + '.glb') for name in MODEL_NAMES)
missing = [str(path) for path in required if not path.is_file()]
if missing:
    parser.error('缺少游戏素材。请通过 --assets 指定原素材目录：\n  ' + '\n  '.join(missing))

THREE = (ROOT / 'three.min.js').read_text(encoding='utf-8')
GLTF = (ROOT / 'GLTFLoader.js').read_text(encoding='utf-8')

# 完整 V19 精灵表 + 扩建动作（37段×36帧，24列）内联，恢复全部动作姿态
# 精细原图 5184×12312 = 216px/帧；q79 = 原1104帧字节级保留 + 新增7段(轻快记录/余额6档)
# 新增段用 V20 同款算法(SCALE=0.53 + 脚底对齐199)，人物大小与原有段完全一致
SHEET_B64 = 'data:image/webp;base64,' + base64.b64encode(
    (ROOT / '_sheet_q79.webp').read_bytes()).decode()

# 外出场景插画：咖啡厅 / 看电影（512×512 webp，内嵌，供外出场景卡展示）
def _out_img(name):
    path = ROOT / ('_out_' + name + '.b64')
    return 'data:image/webp;base64,' + path.read_text(encoding='utf-8') if path.is_file() else ''
OUT_IMG = {'cafe': _out_img('cafe'), 'movie': _out_img('movie')}

GLBS = {}
for fn in MODEL_NAMES:
    raw = (ROOT / 'glb_new' / (fn + '.glb')).read_bytes()
    GLBS[fn] = 'data:model/gltf-binary;base64,' + base64.b64encode(raw).decode()

# 装修可选库规格：id, 名称, 房间, 占格w,d,h, 动作池, 持续段(1=持续), 效果rest, 标志
# 标志: on=坐/躺(动作发生在家具格) / lamp=可开关灯 / bathe=洗澡马赛克 / deco=纯摆件无动作
LIB_FURN = [
 ('barstool','吧台凳','living',1,1,0.75, ['sit_hum'],1, {'energy':3,'mood':2}, 'on'),
 ('diningChair','格纹餐椅','kitchen',1,1,0.95, ['sit_hum'],1, {'energy':3,'mood':2}, 'on'),
 ('storageBench','床尾凳','bedroom',2,1,0.45, ['sit_hum'],1, {'energy':4,'mood':2}, 'on'),
 ('roundTable','圆餐桌','kitchen',2,1,0.78, ['eat_lunch','eat_hotpot'],0, {'hunger':24,'mood':8}, ''),
 ('sideTable','边几','living',1,1,0.55, ['drink_shake'],0, {'thirst':28}, ''),
 ('showerSet','淋浴','bathroom',1,1,1.8, ['bathe'],0, {'hygiene':30,'mood':2}, 'bathe'),
 ('floorLamp','落地灯','lamp',1,1,1.5, ['lamp_toggle'],0, {}, 'lamp'),
 ('pendantLight','吊灯','lamp',1,1,1.2, ['lamp_toggle'],0, {}, 'lamp'),
 ('washingMachine','洗衣机','bathroom',1,1,1.0, [],0, {}, 'deco'),
 ('coatRack','衣帽架','bedroom',1,1,1.7, [],0, {}, 'deco'),
]

FURN = [
 ('fridge','冰箱','kitchen',-5.5,-2.5,1,1,1.6,1),
 ('sink','水槽','kitchen',-4.5,-2.5,1,1,1.0,1),
 ('stove','灶台','kitchen',-3.5,-2.5,1,1,1.0,1),
 ('chairL','餐椅L','kitchen',-5.5,-0.5,1,1,0.9,1),
 ('dining','餐桌','kitchen',-4.5,-0.5,1,1,0.8,1),
 ('chairR','餐椅R','kitchen',-3.5,-0.5,1,1,0.9,1),
 ('toilet','马桶','bathroom',-5.5,1.5,1,1,0.8,1),
 ('washbasin','洗手台','bathroom',-3.5,1.5,1,1,1.0,1),
 ('mirror','镜子','bathroom',-2.5,2.5,1,1,1.8,1),   # 让开卫生间门洞
 ('computer','电脑','living',0.5,-2.5,1,1,1.2,1),
 ('shelf','书架','living',1.5,-2.5,1,1,1.8,1),
 ('pcChair','电脑椅','living',0.5,-1.5,1,1,1.0,1),
 ('sofa','沙发','living',-1.5,0,1,2,0.9,1),
 ('table','茶几','living',-0.5,0.5,1,1,0.5,1),
 ('tv','电视','living',1.5,0.5,1,1,1.3,1),
 ('cabinet','柜子','living',1.5,2.5,1,1,1.5,1),    # 让开阳台门洞
 ('plant','绿植','living',-0.5,2.5,1,1,1.3,1),
 ('drawer','抽屉','bedroom',3.5,-2.5,1,1,0.8,1),
 ('bed','床','bedroom',4.5,-2,1,2,0.7,1),
 ('nightstand','床头柜','bedroom',5.5,-2.5,1,1,0.6,1),
 ('plant2','绿植2','balcony',3.5,2.5,1,1,1.3,1),  # 让开阳台门洞
 ('armchair','扶手椅','balcony',4.5,1.5,1,1,0.9,1),
 ('table2','茶几2','balcony',5.5,1.5,1,1,0.5,1),
]
furn_json = json.dumps([{'id':a,'name':b,'room':c,'x':d,'z':e,'w':f,'d':g,'h':h,'model':bool(i)} for a,b,c,d,e,f,g,h,i in FURN], ensure_ascii=False)
lib_json = json.dumps([{'id':a,'name':b,'room':c,'w':d,'d':e,'h':f,'acts':g,'cont':bool(h),'rest':i,'flag':j,'model':True} for a,b,c,d,e,f,g,h,i,j in LIB_FURN], ensure_ascii=False)
# 原有 23 件家具也作为「家具总览」可选家具：给几何与"坐/躺"标记，动作在 JS 端从 ACT_POOL 取
_ON_BASE = {'chairL','chairR','pcChair','sofa','armchair','bed','toilet'}
base_lib_json = json.dumps([{'id':r[0],'name':r[1],'room':r[2],'w':r[5],'d':r[6],'h':r[7],
                             'flag':('on' if r[0] in _ON_BASE else ''),'model':True} for r in FURN], ensure_ascii=False)
_glb_map = {a: GLBS[a] for a,b,c,d,e,f,g,h,i in FURN}
_glb_map.update({row[0]: GLBS[row[0]] for row in LIB_FURN})   # 可选库 GLB 也进 GLB_DATA
glb_json = json.dumps(_glb_map)

for name, content in [('three', THREE), ('gltf', GLTF)]:
    if '</script' in content.lower():
        raise SystemExit(name + ' has </script>')

HTML = r'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>一间屋 · 完整 3D 布局 v2</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
:root{--ui-ink:#4d3b2a;--ui-sub:#8a6c4a;--ui-line:rgba(196,163,118,.42);--ui-glass:rgba(255,252,246,.9);--ui-hi:#fff4e2;--ui-warm:#c47f36;--ui-ok:#6f9e4a;--ui-r:12px;
  --ui-shadow:0 6px 22px rgba(74,52,26,.14);--ui-shadow-sm:0 2px 8px rgba(74,52,26,.1);--ui-blur:blur(14px) saturate(1.1)}
html,body{height:100%;background:#17150f;color:var(--ui-ink);font-family:"PingFang SC","Microsoft YaHei",system-ui,sans-serif;overflow:hidden;-webkit-font-smoothing:antialiased}
#app{position:relative;height:100%;width:100%}
#stage{position:absolute;inset:0;cursor:grab;background:radial-gradient(ellipse 78% 62% at 50% 30%,#f4ead6 0%,#e5d4b5 56%,#cdb794 100%)}
#stage.drag{cursor:grabbing}
canvas{display:block;width:100%;height:100%}
/* 侧栏改为按需弹出的抽屉：默认收在右侧屏幕外 */
#panel{position:absolute;right:0;top:0;height:100%;width:340px;padding:0 0 26px;background:linear-gradient(180deg,#fdfaf3 0%,#f7efdf 100%);border-left:1px solid rgba(196,163,118,.35);overflow-y:auto;overflow-x:hidden;box-shadow:-12px 0 40px rgba(60,42,20,.26);transform:translateX(105%);transition:transform .32s cubic-bezier(.22,.8,.3,1);z-index:14}
#panel.on{transform:translateX(0)}
#panel::-webkit-scrollbar{width:7px}#panel::-webkit-scrollbar-thumb{background:#d9c39f;border-radius:4px}
.drawer-close{position:absolute;right:13px;top:15px;z-index:2;font-size:16px;color:#a98a5f;background:rgba(255,255,255,.6);border:1px solid #e3d4b8;border-radius:9px;width:28px;height:28px;cursor:pointer;transition:all .16s;line-height:1}
.drawer-close:hover{background:#c47f36;color:#fff;border-color:#b5742f;transform:rotate(90deg)}
.brand{padding:18px 16px 14px;border-bottom:1px solid rgba(196,163,118,.28);background:linear-gradient(135deg,#f6e4c2 0%,#fdf7e9 100%);position:sticky;top:0;z-index:5;overflow:hidden;box-shadow:0 4px 12px rgba(120,88,46,.06)}
.brand:after{content:'';position:absolute;right:-16px;top:-22px;width:96px;height:96px;border-radius:50%;background:radial-gradient(circle,rgba(226,163,92,.24),transparent 70%)}
h1{font-size:17px;font-weight:700;color:#7a4d20;letter-spacing:.3px;margin-bottom:5px;display:flex;align-items:center;gap:8px}
h1 .dot{width:9px;height:9px;border-radius:50%;background:#d98b3c;box-shadow:0 0 0 3px rgba(217,139,60,.22);animation:pulse 2.4s ease-in-out infinite}
@keyframes pulse{0%,100%{box-shadow:0 0 0 3px rgba(217,139,60,.22)}50%{box-shadow:0 0 0 6px rgba(217,139,60,.06)}}
.sub{font-size:10px;color:#9a8262;line-height:1.6;position:relative;z-index:1}
.grp{padding:12px 14px 0}
.grp.card{margin:12px 12px 0;padding:14px;background:rgba(255,253,248,.92);border:1px solid rgba(236,223,196,.9);border-radius:15px;box-shadow:0 4px 16px rgba(120,88,46,.08),inset 0 1px 0 rgba(255,255,255,.7)}
.lbl{font-size:11px;color:#6d5233;margin-bottom:10px;display:flex;align-items:center;gap:6px;font-weight:700}
.lbl .ico{font-size:13px;color:#c07c34}
.lbl .hint{margin-left:auto;font-size:9px;color:#a89070;font-weight:400}
.note{font-size:10px;line-height:1.85;color:#8b7355;background:linear-gradient(160deg,#fdf6e6,#faf1dd);border:1px solid rgba(236,220,187,.9);border-radius:13px;padding:11px 13px;margin:10px 12px 0}
.note b{color:#b5702c;font-weight:600}
.note .k{color:#4f86a0}
.stats{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}
.stat{background:linear-gradient(160deg,#fffdf8,#f9f0de);border:1px solid rgba(236,223,196,.9);border-radius:12px;padding:9px 2px 7px;text-align:center;position:relative;overflow:hidden;transition:transform .15s,border-color .3s,box-shadow .15s}
.stat.flash{transform:translateY(-3px);border-color:#d98b3c;box-shadow:0 5px 14px rgba(217,139,60,.32)}
.stat .ic{font-size:16px;line-height:1;filter:drop-shadow(0 1px 1px rgba(90,60,20,.12))}
.stat .v{font-size:16px;font-weight:700;margin-top:4px;transition:color .3s;font-variant-numeric:tabular-nums}
.stat .k{font-size:9px;color:#a08a6a;margin-top:2px}
.stat .bar{position:absolute;left:0;bottom:0;height:3px;background:#7fae5a;border-radius:0 3px 3px 0;transition:width .35s ease,background .3s}
.grouptitle{font-size:10px;color:#b5702c;margin:12px 0 6px;padding-bottom:5px;border-bottom:1px solid #ecdfc4;display:flex;align-items:center;gap:5px;font-weight:600}
.grouptitle .rd{width:5px;height:5px;border-radius:50%;background:#d9a45f}
.fbtns{display:flex;flex-wrap:wrap;gap:5px;align-items:center}
.fb{font-size:10px;color:#8a6c4a;background:#faf2e3;border:1px solid #ebdcc0;border-radius:8px;padding:5px 8px;cursor:pointer;transition:all .15s;position:relative;display:inline-flex;align-items:center;gap:4px}
.fb:before{content:'';width:5px;height:5px;border-radius:50%;background:#c9b599}
.fb.model:before{background:#7fae5a;box-shadow:0 0 5px rgba(127,174,90,.55)}
.fb:hover{background:#f3dfbb;color:#7a4d20;border-color:#d9a45f;transform:translateY(-1px)}
.fb.model{color:#5f8940}
.fb.on{background:linear-gradient(160deg,#8fd8e4,#5fb6c6);border-color:#4ba2b4;color:#fff;box-shadow:0 2px 8px rgba(95,182,198,.4)}
.fb.on:before{background:#fff}
.rot{font-size:11px;color:#b57a2e;background:#fbeed4;border:1px solid #e6c98f;border-radius:6px;padding:3px 5px;cursor:pointer;line-height:1;transition:all .15s}
.rot:hover{background:#d9a45f;color:#fff;transform:rotate(90deg)}
.actline{margin-top:9px;font-size:10px;color:#8b7355;background:#fbf3e4;border:1px dashed #e4d3af;border-radius:9px;padding:8px 10px;min-height:30px;line-height:1.55}
.actline .on{color:#c07a34;font-weight:600}
#hud{position:absolute;left:12px;top:11px;font-size:10px;color:#7a6244;background:rgba(255,251,242,.9);border:1px solid #e5d3b2;border-radius:9px;padding:6px 10px;pointer-events:none;backdrop-filter:blur(6px);letter-spacing:.3px;box-shadow:0 3px 10px rgba(92,64,28,.1)}
#hud .lock{color:#d9764f}
#hud .follow{color:#3f8fd0;font-weight:700}
#hud .editc{color:#c8813e}
.vbtn{font-size:11px;font-weight:600;color:#7d6244;background:var(--ui-glass);border:1px solid rgba(255,255,255,.62);border-radius:11px;padding:6px 12px;cursor:pointer;backdrop-filter:var(--ui-blur);box-shadow:var(--ui-shadow-sm);transition:all .16s}
.vbtn:hover{background:#fff6e6;color:#7a4d20;border-color:#dfae6a;transform:translateY(-2px);box-shadow:0 6px 16px rgba(196,127,54,.3)}
.vbtn.on{background:linear-gradient(160deg,#e7b069,#c47f36);border-color:#b5742f;color:#fff;box-shadow:0 4px 12px rgba(196,127,54,.34)}
#log{position:absolute;right:12px;bottom:12px;font-size:11px;color:#5f4a30;background:linear-gradient(135deg,rgba(255,253,248,.66),rgba(250,242,228,.42));border:1px solid rgba(255,255,255,.6);border-radius:14px;padding:9px 12px;max-width:300px;pointer-events:none;backdrop-filter:blur(10px) saturate(1.15);box-shadow:0 5px 20px rgba(74,52,26,.12),inset 0 1px 0 rgba(255,255,255,.7)}
/* 左下角常驻状态条：扁平 HUD（与人物抽屉的卡片式区分），点格子派它去补 */
#statDock{position:absolute;left:12px;bottom:12px;z-index:8;display:flex;align-items:stretch;gap:2px;padding:6px 6px 7px;background:var(--ui-glass);border:1px solid rgba(255,255,255,.62);border-radius:15px;box-shadow:var(--ui-shadow);backdrop-filter:var(--ui-blur)}
.qstat{position:relative;min-width:42px;padding:4px 8px 10px;text-align:center;cursor:pointer;border-radius:9px;transition:background .15s,transform .15s}
.qstat:hover{transform:translateY(-2px);background:rgba(196,127,54,.09)}
.qstat .qi{font-size:15px;line-height:1;opacity:.95;filter:drop-shadow(0 1px 1px rgba(90,60,20,.12))}
.qstat .qv{font-size:14px;font-weight:700;margin-top:3px;transition:color .3s;font-variant-numeric:tabular-nums}
.qstat .qk{display:none}
.qstat .qbar{position:absolute;left:8px;right:8px;bottom:4px;height:3px;border-radius:3px;background:rgba(120,90,50,.12);transition:background .3s;overflow:hidden}
.qstat .qbar:after{content:'';position:absolute;left:0;top:0;bottom:0;width:var(--qw,80%);border-radius:3px;background:var(--qc,#7fae5a);transition:width .35s ease,background .3s}
.logline{line-height:1.6;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.logline .tm{color:#ab936f;font-size:9px;margin-right:6px}
.logline.cur{color:#a9671f;font-weight:600}
.logline.old{opacity:.62;font-size:10px}
#bag{display:flex;gap:5px}
.bcell{width:25px;height:25px;border:1px solid #e6d6b8;border-radius:7px;background:#faf2e2;font-size:11px;color:#c1ac8c;display:flex;align-items:center;justify-content:center;transition:all .2s}
.bcell.on{border-color:#8fb96a;background:linear-gradient(135deg,#eef6df,#e2efcd);color:#5f8940;box-shadow:0 0 8px rgba(127,174,90,.25)}
details.miss{margin:10px 12px 0;border:1px solid #e9dabd;border-radius:12px;background:#fffcf5;overflow:hidden;box-shadow:0 2px 8px rgba(120,88,46,.05)}
details.miss summary{cursor:pointer;padding:10px 12px;font-size:10px;color:#b57a2e;font-weight:700;list-style:none;display:flex;align-items:center;gap:6px;user-select:none}
details.miss summary::-webkit-details-marker{display:none}
details.miss summary:after{content:'▸';margin-left:auto;color:#ab936f;transition:transform .2s}
details.miss[open] summary:after{transform:rotate(90deg)}
.missbody{padding:0 12px 11px;max-height:230px;overflow-y:auto}
.missbody::-webkit-scrollbar{width:5px}.missbody::-webkit-scrollbar-thumb{background:#d9c39f;border-radius:3px}
.mi{font-size:10px;color:#8b7355;padding:4px 0;border-bottom:1px solid #f0e6d3;display:flex;align-items:center;gap:6px;line-height:1.4}
.mi:last-child{border:none}
.mi .f{color:#5f93ad;font-family:monospace;font-size:9px}
.mi .rm{color:#7fae5a;font-size:9px}
.mi .rz{color:#d9764f;font-size:9px}
#prog{position:absolute;display:none;width:66px;height:5px;background:rgba(255,251,242,.9);border:1px solid #d9a45f;border-radius:3px;transform:translate(-50%,-50%);pointer-events:none;z-index:4}
#progfill{height:100%;width:0;background:linear-gradient(90deg,#e8b45f,#d98b3c);border-radius:2px;transition:width .08s linear}
/* AI 说话气泡：挂在人物头顶，暖色磨砂 + 小尾巴 */
#sayBubble{position:absolute;display:none;z-index:25;max-width:260px;min-width:80px;padding:10px 15px;transform:translate(-50%,-100%);pointer-events:none;background:linear-gradient(135deg,#fffdf8,#fff4e2);border:2px solid #cf9038;border-radius:14px;box-shadow:0 6px 20px rgba(60,38,12,.42),0 0 0 3px rgba(255,255,255,.35),inset 0 1px 0 rgba(255,255,255,.9);color:#6b4218;font-size:14px;font-weight:700;line-height:1.5;text-align:center;white-space:pre-wrap;word-break:break-word;transition:opacity .3s,filter .3s}
#sayBubble.on{display:block;animation:bubblePop .28s ease-out}
#sayBubble:after{content:'';position:absolute;left:50%;bottom:-10px;width:0;height:0;transform:translateX(-50%);border-left:9px solid transparent;border-right:9px solid transparent;border-top:11px solid #cf9038}
#sayBubble:before{content:'';position:absolute;left:50%;bottom:-6px;width:0;height:0;transform:translateX(-50%);border-left:6px solid transparent;border-right:6px solid transparent;border-top:8px solid #fff4e2;z-index:1}
@keyframes bubblePop{0%{opacity:0;filter:blur(3px)}100%{opacity:1;filter:blur(0)}}
/* 持续活动徽标：进行中显示在场景上方，点一下即停止 */
#loopBadge{position:absolute;left:50%;top:14px;transform:translateX(-50%);z-index:9;display:none;align-items:center;gap:8px;padding:6px 8px 6px 13px;background:rgba(255,251,242,.94);border:1px solid rgba(255,255,255,.7);border-radius:18px;box-shadow:0 4px 14px rgba(92,64,28,.2),inset 0 1px 0 rgba(255,255,255,.6);backdrop-filter:blur(10px);font-size:11px;color:#5f4a30;white-space:nowrap;pointer-events:auto}
#loopBadge.on{display:flex;animation:loopBreath 1.6s ease-in-out infinite}
@keyframes loopBreath{0%,100%{box-shadow:0 4px 14px rgba(92,64,28,.2),inset 0 1px 0 rgba(255,255,255,.6)}50%{box-shadow:0 5px 20px rgba(224,138,60,.4),inset 0 1px 0 rgba(255,255,255,.6)}}
#loopBadge .lb-dot{width:7px;height:7px;border-radius:50%;background:#e08a3c;box-shadow:0 0 0 3px rgba(224,138,60,.2);animation:pulse 1.6s ease-in-out infinite}
#loopBadge .lb-x{cursor:pointer;font-size:10px;color:#8a6c4a;background:#f0e4cf;border:1px solid #e0cfae;border-radius:12px;padding:3px 9px;transition:all .15s}
#loopBadge .lb-x:hover{background:#d9604b;color:#fff;border-color:#c14d3a}
/* 场景底部悬浮快捷栏（游戏技能栏风格） */
#hotbar{position:absolute;left:50%;bottom:14px;transform:translateX(-50%);z-index:8;display:flex;align-items:center;gap:9px;padding:9px 11px;background:linear-gradient(135deg,rgba(255,253,248,.66),rgba(250,242,228,.42));border:1px solid rgba(255,255,255,.6);border-radius:18px;box-shadow:0 5px 20px rgba(74,52,26,.12),inset 0 1px 0 rgba(255,255,255,.7);backdrop-filter:blur(10px) saturate(1.15)}
.hb-group{display:flex;gap:6px;align-items:center}
.hb-group.hb-mini{padding-left:11px;border-left:1px dashed #dcc6a2}
.hb{width:54px;height:50px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;background:linear-gradient(160deg,rgba(255,254,250,.9),rgba(250,240,222,.7));border:1px solid rgba(255,255,255,.7);border-radius:12px;color:#7d6244;cursor:pointer;transition:all .16s;box-shadow:0 2px 6px rgba(74,52,26,.09)}
.hb b{font-size:17px;line-height:1;color:#c07c34;filter:drop-shadow(0 1px 1px rgba(90,60,20,.1))}
.hb span{font-size:9px;font-weight:500;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
#btnMinigames[hidden]{display:none}
.hb:hover{transform:translateY(-3px);border-color:#e0b070;background:#fff6e6;box-shadow:0 7px 15px rgba(196,127,54,.26)}
.hb.on{background:linear-gradient(160deg,#98c96f,#72a24c);border-color:#659441;color:#fff;box-shadow:0 4px 12px rgba(111,158,74,.34)}
.hb.on b{color:#fff;filter:none}
#hotbar #savetag{max-width:62px;font-size:8px;color:#7fae5a;white-space:normal;text-align:center;line-height:1.3}
.autoinfo{margin-top:8px;font-size:10px;color:#8b7355;line-height:1.55;background:#fbf3e4;border-radius:9px;padding:7px 9px}
.autoinfo b{color:#c07a34;font-weight:600}
.autoinfo .warn{color:#d9604b}
.stat.warning{border-color:#d9604b;box-shadow:0 0 0 2px rgba(217,96,75,.18)}
#diaryView{position:absolute;inset:0;z-index:20;background:rgba(60,45,28,.72);backdrop-filter:blur(8px);display:none;overflow:auto;padding:24px}
#diaryView.on{display:block}
.diary-wrap{max-width:640px;margin:0 auto;background:#fffaf0;border:1px solid #e7d6b6;border-radius:18px;padding:22px;box-shadow:0 18px 50px rgba(60,40,18,.3)}
.diary-head{display:flex;align-items:center;gap:10px;margin-bottom:16px;padding-bottom:12px;border-bottom:2px dashed #eadabc}
.diary-head h2{font-size:17px;color:#8a5a2b;font-weight:700}
.diary-head button{margin-left:auto;font-size:11px;color:#fff;background:#d98b3c;border:1px solid #c97c30;border-radius:8px;padding:6px 11px;cursor:pointer;transition:all .15s}
.diary-head button:hover{background:#c97c30}
.dcard{border:1px solid #ecdfc6;border-left:3px solid #d98b3c;background:#fffdf7;border-radius:10px;padding:10px 13px;margin-bottom:8px;font-size:11px;line-height:1.6}
.dcard.human{border-left-color:#d9764f}.dcard.sys{border-left-color:#7fae5a}
.dcard.event{border-left-color:#dcaa4f;background:#fff9e9}.dcard.ach{border-left-color:#a985c9;background:#faf5fd}
.dcard .dt{color:#ab936f;font-size:9px;margin-right:8px}
.dcard .dtag{color:#5f93ad;font-size:9px;margin-left:8px;font-weight:600}
.dcard.human .dtag{color:#d9764f}.dcard.sys .dtag{color:#7fae5a}
.dcard.event .dtag{color:#c07a34}.dcard.ach .dtag{color:#a985c9}
.dcard .db{color:#8b7355;margin-top:2px}
/* P2：事件 / 成就浮层提示 */
#toast{position:absolute;left:50%;top:84px;transform:translate(-50%,-12px);z-index:16;display:none;pointer-events:none;background:linear-gradient(135deg,rgba(255,249,235,.98),rgba(250,238,214,.98));border:1px solid #dcb06a;border-radius:14px;padding:11px 20px;min-width:250px;max-width:400px;text-align:center;box-shadow:0 12px 32px rgba(92,64,28,.28);backdrop-filter:blur(8px);transition:opacity .25s,transform .25s}
#toast.on{display:block;opacity:1;transform:translate(-50%,0)}
#toast .ti{font-size:15px;color:#c07a34;letter-spacing:1px}
#toast .tt{font-size:13px;color:#7a4d20;font-weight:700;margin-top:3px}
#toast .tb{font-size:10px;color:#8b7355;margin-top:4px;line-height:1.5}
#toast.ach{background:linear-gradient(135deg,rgba(250,242,255,.98),rgba(238,228,248,.98));border-color:#a985c9}
#toast.ach .ti,#toast.ach .tt{color:#8e63b3}
/* P2：成就徽章 */
#achbar{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
#achbar .badge{font-size:16px;line-height:1;width:30px;height:30px;display:inline-flex;align-items:center;justify-content:center;border-radius:9px;background:#f2e7d2;border:1px solid #e6d5b4;opacity:.32;filter:grayscale(1);transition:all .3s}
#achbar .badge.on{opacity:1;filter:none;background:#fff2d8;border-color:#e0ac5f;box-shadow:0 2px 8px rgba(224,172,95,.35)}
#savetag{color:#7fae5a;white-space:nowrap;font-size:9px}
/* P1：时段指示 */
/* 时钟/天气卡片：细腻玻璃 + 清晰层级，白天深字、夜间浅字 */
#clock{position:absolute;left:14px;top:12px;width:230px;height:92px;border-radius:15px;cursor:pointer;z-index:7;
  color:#40301e;background:linear-gradient(135deg,rgba(255,253,248,.66),rgba(250,242,228,.42));
  border:1px solid rgba(255,255,255,.6);box-shadow:0 5px 20px rgba(74,52,26,.12),inset 0 1px 0 rgba(255,255,255,.7);
  backdrop-filter:blur(10px) saturate(1.15);transition:transform .16s,box-shadow .16s;overflow:hidden}
#clock:before{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(180deg,#e8b166,#c47f36)}
#clock:hover{transform:translateY(-2px);box-shadow:0 10px 26px rgba(74,52,26,.2),inset 0 1px 0 rgba(255,255,255,.8)}
#clock.night{color:#f6efe0;background:linear-gradient(135deg,rgba(38,32,60,.72),rgba(24,20,42,.62));border-color:rgba(255,255,255,.14);box-shadow:0 6px 24px rgba(10,8,24,.4)}
#clock.night:before{background:linear-gradient(180deg,#8ea8e0,#5f78b8)}
.clk-l{position:absolute;left:13px;top:0;right:86px;height:100%}
#clkTime{position:absolute;left:0;top:8px;font-size:40px;font-weight:250;line-height:1;letter-spacing:.5px;font-variant-numeric:tabular-nums}
#clkDate{position:absolute;left:2px;top:53px;font-size:10px;opacity:.9;letter-spacing:.2px;white-space:nowrap}
#clkPhase{position:absolute;left:-1px;top:69px;font-size:9px;font-weight:600;background:rgba(196,127,54,.14);color:#a96725;padding:2px 8px;border-radius:8px;border:1px solid rgba(196,127,54,.18)}
#clkPhase.custom{background:rgba(207,144,70,.28);color:#8c5418}
#clock.night #clkPhase{background:rgba(130,152,210,.2);color:#ffe0aa;border-color:rgba(255,224,170,.18)}
#clock.night #clkPhase.custom{color:#ffcb82}
.clk-r{position:absolute;right:12px;top:13px;text-align:center;width:72px;padding-left:10px;border-left:1px solid rgba(140,110,70,.18)}
#clock.night .clk-r{border-left-color:rgba(255,255,255,.14)}
#clkWIcon{font-size:28px;line-height:1;filter:drop-shadow(0 2px 3px rgba(90,60,20,.18))}
#clkWTemp{font-size:12px;margin-top:5px;opacity:.92;white-space:nowrap;font-weight:500}
.clk-hint{position:absolute;right:11px;bottom:5px;font-size:8px;opacity:.42;letter-spacing:.3px}
#clock.tuned:before{background:linear-gradient(180deg,#ffd08a,#e0953c);box-shadow:0 0 8px rgba(224,149,60,.6)}
/* 天气粒子：Canvas 绘制，雨丝带拖尾渐变、雪花随机大小与摆动，铺满场景不挡交互 */
#wxFx{position:absolute;inset:0;pointer-events:none;z-index:5;overflow:hidden}
#wxFx canvas{display:block;width:100%;height:100%}
/* 场景 / 天气 选择浮层 */
#scenePicker{position:absolute;left:12px;top:116px;width:250px;z-index:17;display:none;
  background:linear-gradient(160deg,rgba(40,32,66,.97),rgba(28,24,50,.97));color:#f2ecff;
  border:1px solid rgba(255,255,255,.16);border-radius:14px;padding:12px 12px 13px;
  box-shadow:0 14px 40px rgba(20,12,40,.5);backdrop-filter:blur(10px)}
#scenePicker.on{display:block;animation:spIn .18s ease-out}
@keyframes spIn{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:translateY(0)}}
.sp-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:4px}
.sp-head b{font-size:12px;font-weight:600;letter-spacing:.5px}
.sp-x{cursor:pointer;font-size:15px;opacity:.6;line-height:1;padding:0 3px}.sp-x:hover{opacity:1}
#sceneTag{font-size:9px;opacity:.6;margin-bottom:9px}
.sp-lbl{font-size:9px;opacity:.55;margin:8px 0 5px;letter-spacing:.5px}
#sceneGrid,#weatherGrid{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}
.sc,.wc{position:relative;display:flex;flex-direction:column;align-items:center;gap:2px;padding:6px 2px 5px;
  font-size:15px;line-height:1;color:#e8e0f8;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.1);
  border-radius:9px;cursor:pointer;transition:all .13s}
.sc b,.wc b{font-size:9px;font-weight:500;white-space:nowrap}
.sc i,.wc i{position:absolute;top:-4px;right:-3px;font-size:7px;font-style:normal;background:#e2a35c;color:#fff;border-radius:5px;padding:0 3px;opacity:.9}
.sc:hover,.wc:hover{background:rgba(255,255,255,.16);transform:translateY(-1px)}
.sc.on,.wc.on{background:linear-gradient(160deg,#f0b063,#d9863c);border-color:#ffd08a;color:#fff;box-shadow:0 3px 10px rgba(226,163,92,.4)}
.sc.real,.wc.real{grid-column:span 2;flex-direction:row;gap:5px;justify-content:center}
.sc.real i,.wc.real i{position:static}
/* P1：点选具体动作菜单 */
#actmenu{position:absolute;z-index:13;display:none;min-width:140px;background:rgba(255,252,244,.98);border:1px solid #e2cfac;border-radius:11px;padding:6px;box-shadow:0 10px 28px rgba(92,64,28,.25);backdrop-filter:blur(8px)}
#actmenu .mh{font-size:9px;color:#b57a2e;padding:4px 8px 6px;border-bottom:1px solid #ecdfc4;margin-bottom:5px;letter-spacing:.5px;font-weight:700}
#actmenu .mi{padding:6px 9px;font-size:11px;color:#5f4a30;border-radius:7px;cursor:pointer;display:flex;align-items:center;gap:6px;white-space:nowrap}
#actmenu .mi:hover{background:#f3dfbb;color:#7a4d20}
#actmenu .mi.auto{color:#c07a34;border-top:1px dashed #ecdfc4;margin-top:4px;border-radius:0 0 7px 7px}
/* P1：状态卡可派发 */
.stat{cursor:pointer}
.stat:hover{border-color:#d9a45f;transform:translateY(-1px);box-shadow:0 4px 12px rgba(217,164,95,.2)}
.stat .go{position:absolute;right:4px;top:3px;font-size:8px;color:#c8813e;opacity:0;transition:opacity .15s}
.stat:hover .go{opacity:1}
/* ===== UI3：左上工具列（齿轮设置 / 人物状态）===== */
#tools{position:absolute;left:12px;top:116px;z-index:6;display:flex;flex-direction:column;gap:7px}
.followchip{display:inline-flex;align-items:center;gap:5px;padding:7px 12px;background:var(--ui-glass);border:1px solid rgba(255,255,255,.6);border-radius:18px;color:#6a86a4;cursor:pointer;backdrop-filter:var(--ui-blur);box-shadow:var(--ui-shadow-sm);transition:all .16s;font-size:10px;font-weight:600}
.followchip b{font-size:14px;line-height:1;color:#7f9fc0}
.followchip span{white-space:nowrap;font-size:10px}
.followchip:hover{border-color:#8ab6dd;background:#eef6ff;transform:translateX(2px)}
.followchip.on{background:linear-gradient(160deg,#82bceb,#5f96cf);border-color:#5484b8;color:#fff;box-shadow:0 4px 13px rgba(78,126,180,.38)}
.followchip.on b{color:#fff}
.floorchip{display:inline-flex;align-items:center;gap:5px;padding:7px 12px;background:var(--ui-glass);border:1px solid rgba(255,255,255,.6);border-radius:18px;color:#8a6a3e;cursor:pointer;backdrop-filter:var(--ui-blur);box-shadow:var(--ui-shadow-sm);transition:all .16s;font-size:10px;font-weight:600}
.floorchip b{font-size:14px;line-height:1;color:#c08a3e}
.floorchip span{white-space:nowrap;font-size:10px;min-width:15px;text-align:center}
.floorchip:hover{border-color:#e0b070;background:#fff4e2;transform:translateX(2px)}
.floorchip.on{background:linear-gradient(160deg,#e9b56c,#cf8f3c);border-color:#b9792c;color:#fff;box-shadow:0 4px 13px rgba(180,116,47,.38)}
.floorchip.on b{color:#fff}
/* 旧 tbtn 规则保留给其它可能引用，但工具列已不再使用 */
.tbtn{width:40px;height:40px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;background:rgba(255,251,242,.94);border:1px solid #e5d3b2;border-radius:11px;color:#8a6c4a;cursor:pointer;backdrop-filter:blur(6px);box-shadow:0 3px 10px rgba(92,64,28,.14);transition:all .15s}
.tbtn b{font-size:16px;line-height:1;color:#c8813e}
.tbtn span{font-size:8px;white-space:nowrap}
.tbtn:hover{transform:translateX(3px);border-color:#d9a45f;background:#fff3dc}
.tbtn.on{background:linear-gradient(160deg,#93c26a,#72a24c);border-color:#659441;color:#fff}
.tbtn.on b{color:#fff}
/* ===== UI3：设置抽屉（保存/读取/说明，Esc 或齿轮打开）===== */
/* ===== 设置：左侧分类导航 + 右侧内容页（正规设置样式） ===== */
#settings{position:absolute;inset:0;z-index:22;background:rgba(28,24,18,.55);backdrop-filter:blur(6px);display:none;align-items:center;justify-content:center}
#settings.on{display:flex}
.set-wrap{width:min(860px,94vw);height:min(600px,88vh);display:flex;overflow:hidden;background:#fffaf0;border:1px solid #e0cda8;border-radius:18px;box-shadow:0 24px 70px rgba(30,20,8,.42)}
/* 左侧导航 */
.set-nav{width:186px;flex:none;background:linear-gradient(180deg,#f6ead2,#f1e2c6);border-right:1px solid #e2cfa9;display:flex;flex-direction:column}
.set-nav-hd{padding:20px 18px 14px;border-bottom:1px solid #e2cfa9}
.set-nav-hd h2{font-size:17px;color:#7a4d20;margin:0;font-weight:700}
.set-nav-hd p{font-size:10px;color:#a68d68;margin:4px 0 0}
.set-nav-list{flex:1;overflow:auto;padding:10px 9px}
.set-nav-item{display:flex;align-items:center;gap:10px;width:100%;text-align:left;font-size:13px;color:#7b6244;background:transparent;border:1px solid transparent;border-radius:10px;padding:11px 12px;margin-bottom:3px;cursor:pointer;transition:all .15s}
.set-nav-item:hover{background:#fdf4e2}
.set-nav-item.on{background:#fff;color:#7a4d20;font-weight:700;border-color:#e6d4b4;box-shadow:0 2px 8px rgba(120,90,40,.10)}
.set-nav-item .ni{font-size:16px;width:20px;text-align:center}
.set-nav-ft{padding:12px 14px;border-top:1px solid #e2cfa9;font-size:10px;color:#a68d68;line-height:1.6}
/* 右侧内容 */
.set-main{flex:1;min-width:0;display:flex;flex-direction:column}
.set-bar{height:52px;flex:none;display:flex;align-items:center;gap:10px;padding:0 22px;border-bottom:1px solid #ecdcbe}
.set-bar h3{font-size:15px;color:#8a5a2b;margin:0;font-weight:700}
.set-bar button{margin-left:auto;font-size:12px;color:#8a6c4a;background:#fffdf7;border:1px solid #e8d7b8;border-radius:9px;padding:7px 14px;cursor:pointer}
.set-bar button:hover{background:#fff3dc;border-color:#d9a45f}
.set-body{flex:1;overflow:auto;padding:18px 24px 26px}
.set-page{display:none}
.set-page.on{display:block}
.set-sec{font-size:12px;color:#b57a2e;font-weight:700;margin:6px 0 10px;display:flex;align-items:center;gap:6px}
.set-sec:not(:first-child){margin-top:22px}
.set-row{background:#fffdf7;border:1px solid #ecdfc6;border-radius:11px;padding:12px 14px;font-size:11px;color:#8b7355;line-height:1.75;margin-bottom:8px}
.set-btns{display:flex;gap:8px;flex-wrap:wrap}
.set-btns button{flex:1;min-width:120px;font-size:12px;color:#7a4d20;background:linear-gradient(160deg,#fffdf7,#f8eedb);border:1px solid #e8d7b8;border-radius:10px;padding:10px;cursor:pointer;transition:all .15s}
.set-btns button:hover{transform:translateY(-2px);border-color:#d9a45f;background:#fff3dc;box-shadow:0 4px 10px rgba(217,164,95,.25)}
.set-btns .primary{color:#fff;background:linear-gradient(160deg,#93c26a,#72a24c);border-color:#659441}
.set-btns .primary:hover{background:linear-gradient(160deg,#a3d07a,#7fb256)}
.set-time{color:#7fae5a;font-weight:600}
/* ===== 装修态：底部浮动操作条 + 右下角角色/完成（去掉右侧抽屉）===== */
.edit-actions{display:flex;gap:7px;padding:0;flex-wrap:wrap;justify-content:center}
.edit-actions button{font-size:11px;color:#2f7a8c;background:#e6f6f9;border:1px solid #bfe3ea;border-radius:9px;padding:8px 11px;cursor:pointer;transition:all .15s;font-weight:600}
.edit-actions button:hover{background:#7fc9d6;color:#fff;border-color:#5fb6c6;transform:translateY(-2px);box-shadow:0 4px 10px rgba(95,182,198,.4)}
.edit-actions button.done{background:linear-gradient(160deg,#93c26a,#72a24c);border-color:#659441;color:#fff}
.edit-actions button.cancel{background:linear-gradient(160deg,#f3e7d2,#e6d3b2);border-color:#cdb690;color:#7a6040}
.edit-actions button.cancel:hover{background:#e2c9a2;border-color:#b9996c;transform:translateY(-2px)}
.edit-actions button.lib{background:linear-gradient(160deg,#f6d9a8,#eab97a);border-color:#d59b52;color:#7a4a12}
.edit-actions button.lib:hover{background:#f0c381;border-color:#c98a3c;transform:translateY(-2px)}
.edit-actions button.del{background:linear-gradient(160deg,#f6c9c2,#e8a49a);border-color:#d48379;color:#8a3b30}
.edit-actions button.del:hover{background:#eaa79d;border-color:#c56e62;transform:translateY(-2px)}
/* 商城/仓库：软装态停靠在画面底部的横向面板（不挡顶部工具栏与场景上半部） */
#libPanel{position:absolute;left:0;right:0;bottom:0;top:auto;height:48%;min-height:290px;max-height:400px;z-index:20;
  background:linear-gradient(180deg,rgba(255,251,243,.97),rgba(250,242,228,.99));
  border-top:1px solid #e0cba4;border-radius:16px 16px 0 0;box-shadow:0 -8px 26px rgba(60,40,18,.18);
  display:none;flex-direction:column;overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;
  backdrop-filter:blur(8px);transition:height .2s ease}
#libPanel.on{display:flex}
#libPanel::-webkit-scrollbar{width:7px}#libPanel::-webkit-scrollbar-thumb{background:#e0c9a3;border-radius:4px}
#libPanel .lib-sticky{position:sticky;top:0;z-index:5;background:linear-gradient(180deg,#fff7e8 0%,#fffaf2 100%);margin:0;padding:8px 14px 7px;border-bottom:1px solid #ecdcbe;flex:none}
/* 软装态：顶部工具栏在底部面板之上，正常居中即可 */
#stage.softmode #buildTop{left:50%;transform:translateX(-50%);width:540px;max-width:540px}
/* 折叠成底部窄条把手 */
#libPanel.collapsed{height:42px;min-height:42px;max-height:42px;overflow:visible}
#libPanel.collapsed .lib-count,#libPanel.collapsed .lib-tools,#libPanel.collapsed .lib-hint,
#libPanel.collapsed #libSpecials,#libPanel.collapsed #libCats,#libPanel.collapsed #libGrid{display:none!important}
#libPanel.collapsed .lib-sticky{padding:6px 12px;border-bottom:none}
#libPanel.collapsed .lib-head{margin:0}
#libPanel.collapsed .lib-head h2{display:none}
#libPanel.collapsed .lib-head button,#libPanel.collapsed .lib-tabs,#libPanel.collapsed .lib-head #libSearch{display:none}
#libPanel.collapsed .lib-badge{cursor:pointer}
#libPanel.collapsed:after{content:'商 城 / 仓 库';position:absolute;right:16px;top:12px;font-size:12px;letter-spacing:3px;color:#8a5a2b;font-weight:700}
#libPanel .lib-grid{grid-template-columns:repeat(auto-fill,minmax(154px,1fr));gap:7px;padding:8px 12px 14px;align-content:start}
/* 商城紧凑卡片：图标+名称+价格排一行，一屏看全部 */
#libPanel .lib-card{display:flex;align-items:center;gap:7px;padding:6px 9px;border-radius:10px}
#libPanel .lib-card .lc-ic{width:30px;height:30px;flex:0 0 30px;font-size:17px;margin:0;border-radius:9px}
#libPanel .lib-card .lc-nm{font-size:12px;margin:0;flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#libPanel .lib-card .lc-ds,.lib-card .lc-tag{display:none}
#libPanel .lib-card .lc-price{position:static;flex:0 0 auto;font-size:11px}
#libPanel .lib-card .lib-star{position:static;order:-1;flex:0 0 auto;font-size:13px;padding-right:1px}
/* 搜索框嵌入标题栏 */
#libPanel .lib-head input#libSearch{flex:1;max-width:280px;margin-left:auto;font-size:11px;color:#6b4a24;background:#fffdf7;border:1px solid #e2cfac;border-radius:9px;padding:6px 10px;outline:none;transition:border-color .15s,box-shadow .15s}
#libPanel .lib-head input#libSearch:focus{border-color:#5fb6c6;box-shadow:0 0 0 2px rgba(95,182,198,.18)}
#libPanel .lib-head button{margin-left:0}
/* 分类横排 chips */
.lib-cats{display:flex;gap:6px;flex-wrap:wrap;padding:6px 0 1px}
.lib-cat{font-size:11px;color:#9a6a2f;background:#fff4e2;border:1px solid #e6c896;border-radius:9px;padding:4px 11px;cursor:pointer;transition:all .15s;white-space:nowrap}
.lib-cat:hover{background:#f0d9ab}
.lib-cat.on{color:#fff;background:linear-gradient(160deg,#e8b26e,#d99a4b);border-color:#c98a3c;box-shadow:0 2px 6px rgba(201,138,60,.25)}
/* 商城/仓库切换 tab */
#libPanel .lib-tabs{display:flex;gap:6px;margin-left:10px}
#libPanel .lib-tab{font-size:11px;color:#9a6a2f;background:#fff4e2;border:1px solid #e6c896;border-radius:9px;padding:5px 12px;cursor:pointer;transition:all .15s}
#libPanel .lib-tab:hover{background:#f0d9ab}
#libPanel .lib-tab.on{color:#fff;background:linear-gradient(160deg,#e8b26e,#d99a4b);border-color:#c98a3c;box-shadow:0 2px 6px rgba(201,138,60,.25)}
/* 仓库条目横排 */
#libPanel .wh-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px;padding:10px 12px 16px}
#libPanel .wh-item{display:flex;align-items:center;gap:9px;padding:9px 11px;border-radius:11px;background:linear-gradient(160deg,#fffdf7,#fff9ef);border:1px solid #ecdfc6}
#libPanel .wh-item .whi{font-size:20px}
#libPanel .wh-item .whm{flex:1;min-width:0}
#libPanel .wh-item .whn{font-size:12px;font-weight:700;color:#6b4218}
#libPanel .wh-item .whp{font-size:10px;color:#a08460}
#libPanel .wh-btns{display:flex;gap:5px}
#libPanel .wh-btns button{font-size:10px;border-radius:8px;padding:5px 8px;cursor:pointer;border:1px solid #e6c896;background:#fff4e2;color:#9a6a2f;transition:all .15s}
#libPanel .wh-btns button:hover{background:#e8b26e;color:#fff}
#libPanel .wh-btns button.sell{border-color:#e0b0a0;background:#fff0eb;color:#a14c36}
#libPanel .wh-btns button.sell:hover{background:#d9604b;color:#fff}
#libPanel .lib-card{padding:8px 9px;border-radius:11px;background:linear-gradient(160deg,#fffdf7,#fff9ef)}
#libPanel .lib-hint{display:block;font-size:10px;color:#a08460;line-height:1.5;margin:0}
#libPanel .lib-head{display:flex;align-items:center;gap:9px;margin-bottom:10px}
#libPanel .lib-badge{width:28px;height:28px;flex:0 0 28px;display:flex;align-items:center;justify-content:center;font-size:16px;background:linear-gradient(160deg,#f6d9a8,#eab97a);border:1px solid #d59b52;border-radius:9px;box-shadow:0 2px 6px rgba(213,155,82,.3)}
#libPanel .lib-count{font-size:10px;color:#a98a5f;background:#fff4e2;border:1px solid #ecdcbe;border-radius:8px;padding:2px 7px;white-space:nowrap}
#libPanel .lib-head button{margin-left:auto;font-size:11px;color:#9a6a2f;background:#fff4e2;border:1px solid #e6c896;border-radius:8px;padding:5px 9px;cursor:pointer;transition:all .15s}
#libPanel .lib-head button:hover{background:#e8b26e;color:#fff;border-color:#c98a3c}
#libPanel .lib-tip{font-size:11px;color:#a08460;line-height:1.6;margin:0 0 10px}
#libPanel #libSpecials{padding:10px 12px 0}
#libPanel .lib-sec{margin:2px 0 4px}
.lib-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.lib-card{background:#fffdf7;border:1px solid #ecdfc6;border-radius:12px;padding:10px 12px;cursor:pointer;transition:all .15s;position:relative}
.lib-card:hover{border-color:#d9a45f;background:#fff5e4;transform:translateY(-2px);box-shadow:0 4px 12px rgba(217,164,95,.25)}
.lib-card.in{opacity:.6;cursor:default;background:#f2efe8}
.lib-sec{grid-column:1/-1;display:flex;align-items:center;gap:7px;font-size:12px;font-weight:700;color:#8a5a2b;letter-spacing:.5px;padding:8px 10px 7px;margin:4px 0 2px;border-radius:10px;background:linear-gradient(100deg,rgba(246,228,194,.9),rgba(255,253,247,0));border-left:3px solid #d9a45f;cursor:pointer;user-select:none}
.lib-sec:first-child{margin-top:0}
.lib-sec:hover{background:linear-gradient(100deg,rgba(240,218,175,.95),rgba(255,250,238,.3))}
.lib-sec .rs-ic{font-size:14px;line-height:1}
.lib-sec .rs-ct{margin-left:auto;font-size:10px;font-weight:500;color:#b09168;background:#fff8ea;border:1px solid #ecdcbe;border-radius:8px;padding:1px 7px}
.lib-card.owned .lc-tag{background:#f0e4cf;color:#a5763f}
.lib-card.owned:hover{border-color:#d9a45f;background:#fff5e4}
.lib-card .lc-ic{width:36px;height:36px;display:flex;align-items:center;justify-content:center;font-size:19px;line-height:1;background:linear-gradient(160deg,#fff2d9,#ffe7bf);border:1px solid #f0dcb8;border-radius:11px;margin-bottom:7px}
.lib-card .lc-nm{font-size:12.5px;color:#6b4a24;font-weight:700;margin:0 0 3px}
.lib-card .lc-ds{font-size:10px;color:#a08460;line-height:1.5;padding-right:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lib-card .lc-tag{position:absolute;top:9px;right:9px;font-size:9px;padding:2px 6px;border-radius:8px;background:#e6f6f9;color:#2f7a8c}
.lib-card .lc-price{position:absolute;bottom:8px;right:9px;font-size:11px;font-weight:800;color:#c07a34}
.lib-card .lc-ds{padding-right:34px}
.lib-card.in .lc-tag{background:#e8e4d8;color:#9a8e78}
/* ===== 硬装设计面板 ===== */
#shellPanel{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%) scale(.96);z-index:21;width:min(640px,94vw);max-height:86vh;overflow:auto;background:#fffaf0;border:1px solid #e2cfac;border-radius:18px;padding:18px 20px;box-shadow:0 20px 55px rgba(60,40,18,.35);display:none;opacity:0;transition:all .18s}
#shellPanel.on{display:block;opacity:1;transform:translate(-50%,-50%) scale(1)}
#shellPanel .lib-head{margin-bottom:10px}
.sh-sec{font-size:11px;font-weight:700;color:#8a5a2b;margin:14px 0 8px;padding-bottom:5px;border-bottom:1px dashed #e6d5b8;display:flex;align-items:center;gap:6px}
.sh-sec:first-of-type{margin-top:6px}
.sh-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.sh-tab{font-size:11px;color:#8a6c4a;background:#faf2e3;border:1px solid #ebdcc0;border-radius:9px;padding:6px 11px;cursor:pointer;transition:all .15s}
.sh-tab:hover{background:#f3dfbb;transform:translateY(-1px)}
.sh-tab.on{color:#fff;background:linear-gradient(160deg,#e7b069,#c47f36);border-color:#b5742f}
.sh-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:9px;font-size:11px;color:#6d5233}
.sh-label{min-width:52px;font-weight:600;color:#7a5a36}
.sh-chips{display:flex;gap:5px;flex-wrap:wrap}
.sh-chip{font-size:10px;color:#7a6040;background:#faf2e3;border:1px solid #e6d5b8;border-radius:8px;padding:5px 9px;cursor:pointer;transition:all .14s}
.sh-chip:hover{background:#f3dfbb;transform:translateY(-1px)}
.sh-chip.on{color:#fff;background:linear-gradient(160deg,#8fd8e4,#5fb6c6);border-color:#4ba2b4}
.sh-chip.danger{color:#a13b2d;background:#fbe8e3;border-color:#eec3b8}
.sh-chip.danger:hover{background:#e8a79d;color:#fff}
.sh-chip.primary{color:#fff;background:linear-gradient(160deg,#93c26a,#72a24c);border-color:#659441}
.sh-color{width:30px;height:26px;border:1px solid #d9c39f;border-radius:7px;padding:0;cursor:pointer;background:none}
.sh-file{display:none}
.sh-note{font-size:10px;color:#a08460;line-height:1.7;background:#fdf6e6;border:1px solid #ecdcbe;border-radius:9px;padding:8px 10px;margin-top:6px}
.sh-wallitem{display:flex;align-items:center;gap:8px;font-size:10px;color:#7a6040;background:#fffdf7;border:1px solid #ecdfc6;border-radius:8px;padding:5px 9px;margin-bottom:5px}
.sh-wallitem .wtype{margin-left:auto;color:#a08460}
/* ===== 建造模式：工具箱 / 楼层 / 撤销 / 提示 ===== */
#buildBox{position:absolute;left:12px;top:12px;transform:none;z-index:19;width:178px;
  background:rgba(255,251,242,.95);border:1px solid #e2cfac;border-radius:16px;padding:10px 9px;
  box-shadow:0 6px 24px rgba(92,64,28,.2);backdrop-filter:blur(8px);display:none}
#buildBox.on{display:block}
#buildBox .bt{font-size:11px;font-weight:700;color:#8a5a2b;margin:1px 0 8px;padding-bottom:6px;border-bottom:1px dashed #e6d5b8;display:flex;align-items:center;gap:5px}
#buildBox .bt .x{margin-left:auto;font-size:13px;color:#b07a3e;cursor:pointer}
.bm-group{font-size:9px;color:#a97a43;letter-spacing:.5px;margin:9px 0 5px;padding-top:7px;border-top:1px dotted #e6d5b8}
.bm-group.first{margin-top:2px;padding-top:0;border-top:0}
.bm-row{display:grid;grid-template-columns:repeat(3,1fr);gap:5px}
.btool{display:flex;align-items:center;justify-content:center;gap:3px;width:100%;font-size:10px;color:#7a5a36;background:#faf2e3;border:1px solid #e6d5b8;
  border-radius:9px;padding:6px 3px;margin-bottom:5px;cursor:pointer;transition:all .14s;text-align:center}
.bm-row .btool{margin-bottom:0}
.btool:hover{background:#f3dfbb;transform:translateY(-1px)}
.btool.on{color:#fff;background:linear-gradient(160deg,#e7b069,#c47f36);border-color:#b5742f;box-shadow:0 3px 9px rgba(180,116,47,.35)}
.btool .ic{width:auto;text-align:center;font-size:12px;flex:none}
.bmat{margin-top:9px;padding-top:8px;border-top:1px dashed #e6d5b8}
.bmat .bl{font-size:10px;color:#a08460;margin-bottom:5px}
.bmat .bchips{display:flex;gap:4px;flex-wrap:wrap}
.bmat .bc{font-size:10px;color:#7a6040;background:#faf2e3;border:1px solid #e6d5b8;border-radius:7px;padding:4px 6px;cursor:pointer}
.bmat .bc.on{color:#fff;background:#5fb6c6;border-color:#4ba2b4}
.bmat input[type=color]{flex:1;min-width:0;height:26px;border:1px solid #d9c39f;border-radius:7px;padding:0;cursor:pointer;background:none}
.bmat .bcolorrow{display:flex;gap:5px;margin-top:6px;align-items:center}
.bmat .bcolorrow button{width:26px;height:26px;flex:0 0 26px;border-radius:7px;cursor:pointer;font-size:12px;border:1px solid #d9c39f;background:#faf2e3;color:#7a6040}
.bmat .bcolorrow .bcy{background:#5fb6c6;color:#fff;border-color:#4ba2b4}
#buildTop{position:absolute;top:11px;left:50%;transform:translateX(-50%);z-index:19;
  display:none;align-items:center;gap:9px;padding:6px 12px;background:rgba(255,251,242,.94);
  border:1px solid #e2cfac;border-radius:14px;box-shadow:0 5px 18px rgba(92,64,28,.16);backdrop-filter:blur(8px)}
#buildTop.on{display:flex}
#buildTop .fl{font-size:11px;color:#7a5a36;display:flex;align-items:center;gap:5px}
#buildTop .fb{font-size:11px;color:#8a6c4a;background:#faf2e3;border:1px solid #ebdcc0;border-radius:8px;padding:4px 9px;cursor:pointer}
#buildTop .fb.on{color:#fff;background:#c47f36;border-color:#b5742f}
#buildTop .sep{width:1px;height:18px;background:#e6d5b8}
#buildTop .ub{font-size:13px;color:#7a5a36;background:none;border:0;cursor:pointer;padding:2px 5px}
#buildTop .ub:hover{color:#c47f36}
#buildTop .adv{font-size:11px;color:#8a6c4a;background:#faf2e3;border:1px solid #ebdcc0;border-radius:8px;padding:4px 9px;cursor:pointer}
#buildTop .clr{font-size:11px;color:#a14832;background:#fff2ed;border:1px solid #e8b8a8;border-radius:8px;padding:4px 9px;cursor:pointer}
#buildTop .clr:hover{background:#ffe2d8;color:#8e2f1d}
#buildHint{position:absolute;left:50%;bottom:8px;transform:translateX(-50%);z-index:16;display:none;
  max-width:min(540px,84vw);text-align:center;font-size:10px;color:#5c452b;line-height:1.4;
  background:rgba(255,251,242,.68);border:1px solid rgba(226,207,172,.7);border-radius:10px;padding:4px 11px;
  box-shadow:0 3px 12px rgba(92,64,28,.1);backdrop-filter:blur(6px);pointer-events:none;
  transition:opacity .7s ease,transform .7s ease}
#buildHint.on{display:block}
#buildHint.dim{opacity:.13;transform:translateX(-50%) translateY(4px)}
#stage.buildmode #hotbar,#stage.buildmode #statDock,#stage.buildmode #log,
#stage.softmode #hotbar,#stage.softmode #statDock,#stage.softmode #log{display:none!important}
/* P0/P1：统一编辑态顶栏 */
#buildTop{max-width:94vw;flex-wrap:wrap;justify-content:center;row-gap:6px}
#buildTop .tab{font-size:11px;color:#7a6040;background:#faf2e3;border:1px solid #ebdcc0;border-radius:8px;padding:5px 11px;cursor:pointer;transition:all .15s}
#buildTop .tab:hover{background:#f3dfbb;transform:translateY(-1px)}
#buildTop .tab.on{color:#fff;background:linear-gradient(160deg,#5fb6c6,#3f96a8);border-color:#35879a;box-shadow:0 3px 9px rgba(63,150,168,.32)}
#buildTop .snap{font-size:10px;color:#7a6040;background:#fff8ea;border:1px solid #ecdcbe;border-radius:8px;padding:4px 9px;cursor:pointer}
#buildTop .snap:hover{background:#f3dfbb;border-color:#d9a45f}
#buildTop .done{font-size:11px;color:#fff;background:linear-gradient(160deg,#93c26a,#72a24c);border:1px solid #659441;border-radius:8px;padding:5px 11px;cursor:pointer}
#buildTop .done:hover{filter:brightness(1.08)}
/* ===== 装修态布局整理：顶栏与硬装同款居中双行，底部不放重复条，小控件让位 ===== */
#buildTop{top:11px;left:50%;right:auto;transform:translateX(-50%);width:auto;max-width:min(760px,94vw);
  flex-wrap:wrap;justify-content:center;column-gap:8px;row-gap:6px;padding:6px 12px}
#buildTop .bt-spacer{display:none}
#buildTop .fl{display:none}
#buildTop .sep{height:16px;margin:0 1px}
/* 硬装/软装时屏蔽时钟天气卡片与左侧跟随/楼层小按钮 */
#stage.editmode #clock,#stage.buildmode #clock,#stage.softmode #clock,
#stage.editmode #tools,#stage.buildmode #tools,#stage.softmode #tools{display:none!important}
/* 顶栏已含撤销/重做/完成：底部 #editOps 只保留 DOM 供兼容，不再显示第二条操作条 */
#editOps{display:none!important}
/* 选中家具跟随工具条 */
#floatingTools{position:absolute;z-index:20;display:none;align-items:center;gap:3px;padding:5px 6px;
  background:rgba(255,251,242,.96);border:1px solid #bfe3ea;border-radius:12px;
  box-shadow:0 6px 18px rgba(42,120,140,.28);backdrop-filter:blur(8px);pointer-events:auto}
#floatingTools.on{display:flex;animation:floatIn .14s ease-out}
@keyframes floatIn{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
#floatingTools button{width:27px;height:27px;display:flex;align-items:center;justify-content:center;
  font-size:13px;color:#2f7a8c;background:#e6f6f9;border:1px solid #bfe3ea;border-radius:8px;cursor:pointer;transition:all .14s}
#floatingTools button:hover{background:#7fc9d6;color:#fff;border-color:#5fb6c6;transform:translateY(-2px)}
#floatingTools button.on{color:#fff;background:linear-gradient(160deg,#5fb6c6,#3f96a8);border-color:#35879a}
#floatingTools button.del{color:#a14832;background:#fff2ed;border-color:#e8b8a8}
#floatingTools button.del:hover{background:#eaa79d;color:#fff;border-color:#c56e62}
/* 家具库：搜索 / 收藏 / 拖拽放置 */
#libPanel .lib-tools{display:flex;align-items:center;gap:8px;margin:0 0 7px}
#libSearch{flex:1;width:100%;font-size:11px;color:#6b4a24;background:#fffdf7;border:1px solid #e2cfac;border-radius:10px;padding:8px 11px;outline:none;transition:border-color .15s,box-shadow .15s}
#libSearch:focus{border-color:#5fb6c6;box-shadow:0 0 0 2px rgba(95,182,198,.18)}
#libPanel .lib-hint{font-size:10px;color:#a08460}
.lib-star{position:absolute;bottom:7px;right:9px;font-size:14px;line-height:1;color:#d9a45f;cursor:pointer;opacity:.72;transition:transform .12s,opacity .12s}
.lib-star:hover{opacity:1;transform:scale(1.18)}
.lib-card.dragging{opacity:.55;border-style:dashed}
#editOps{position:absolute;left:50%;bottom:14px;transform:translateX(-50%);z-index:18;display:none;align-items:center;gap:7px;padding:9px 12px;background:rgba(255,251,242,.94);border:1px solid #e2cfac;border-radius:16px;box-shadow:0 6px 22px rgba(92,64,28,.2);backdrop-filter:blur(8px)}
#editOps.on{display:flex}
#editCorner{position:absolute;right:14px;bottom:14px;z-index:18;display:none;flex-direction:row;align-items:flex-end;gap:9px;pointer-events:none}
#editCorner.on{display:flex}
#editCorner .edit-actions{pointer-events:auto;align-items:flex-end;gap:7px}
#stage.editmode #hotbar,
#stage.editmode #statDock,
#stage.editmode #log{display:none!important}
/* 编辑态：选中家具的跟随标签 */
#editTag{position:absolute;z-index:9;display:none;transform:translate(-50%,-100%);pointer-events:none;
  font-size:10px;font-weight:700;color:#fff;background:linear-gradient(160deg,#3fc6d8,#2aa8bd);
  border:1px solid #1d8fa2;border-radius:8px;padding:4px 10px;white-space:nowrap;
  box-shadow:0 4px 12px rgba(26,140,160,.5)}
#editTag.on{display:block;animation:tagPulse 1.15s ease-in-out infinite}
#editTag:after{content:'';position:absolute;left:50%;bottom:-5px;transform:translateX(-50%);border:5px solid transparent;border-top-color:#2aa8bd;border-bottom:0}
@keyframes tagPulse{0%,100%{transform:translate(-50%,-100%) scale(1)}50%{transform:translate(-50%,-100%) scale(1.07)}}
/* 编辑反馈：被操作家具的辉光 */
.fx-ring{position:absolute;pointer-events:none;z-index:6;border:3px solid #4fd8e8;border-radius:50%;transform:translate(-50%,-50%) scale(.3);opacity:0}
.fx-ring.go{animation:fxpop .55s ease-out}
@keyframes fxpop{0%{opacity:.95;transform:translate(-50%,-50%) scale(.3)}100%{opacity:0;transform:translate(-50%,-50%) scale(2.1)}}
/* ===== 编辑态角色右下角待机（跟「保存/取消」一起，收进 #editCorner）===== */
#buddy{position:static;z-index:auto;display:flex;flex-direction:column;align-items:center;pointer-events:none}
#buddy canvas{width:150px;height:150px;image-rendering:auto;transform:translate(10px,6px);filter:drop-shadow(0 8px 14px rgba(92,64,28,.34))}
#buddy .bt{display:none}
/* ===== UI7：右键环形动作菜单（模拟人生式）===== */
#radial{position:absolute;z-index:30;display:none;width:220px;height:220px;pointer-events:none}
#radial.on{display:block;animation:radialIn .16s ease-out}
@keyframes radialIn{from{opacity:0;transform:scale(.7)}to{opacity:1;transform:scale(1)}}
#radial .rhub{position:absolute;left:50%;top:50%;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;background:linear-gradient(160deg,#fffaf0,#f3e3c6);border:2px solid #d9a45f;box-shadow:0 6px 18px rgba(92,64,28,.3);display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:auto;cursor:pointer;text-align:center}
#radial .rhub b{font-size:15px;line-height:1;color:#b5732b}
#radial .rhub span{font-size:8px;color:#8a6c4a;margin-top:2px;max-width:58px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#radial .ritem{position:absolute;width:74px;height:74px;margin:-37px 0 0 -37px;border-radius:50%;background:rgba(255,252,244,.97);border:2px solid #e2cfac;box-shadow:0 5px 14px rgba(92,64,28,.22);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;pointer-events:auto;cursor:pointer;transition:transform .12s,background .12s,border-color .12s}
#radial .ritem:hover{transform:scale(1.14);background:#fff1d6;border-color:#d9a45f;z-index:2}
#radial .ritem .ic{font-size:19px;line-height:1}
#radial .ritem .tx{font-size:9px;color:#6a5236;max-width:68px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#radial .ritem.auto{background:rgba(240,246,255,.97);border-color:#b9cfe8}
/* ===== 统一按钮语言：同一底材 / 圆角 / 悬停 / 选中态 ===== */
.tbtn,.vbtn,.hb,.fb,.rot,.set-btns button,.edit-actions button,.diary-head button,.set-head button{
  font-family:inherit;font-size:11px;color:var(--ui-sub);background:var(--ui-glass);
  border:1px solid var(--ui-line);border-radius:var(--ui-r);backdrop-filter:blur(6px);
  box-shadow:0 3px 10px rgba(92,64,28,.12);
  transition:transform .16s ease,background .16s ease,border-color .16s ease,color .16s ease,box-shadow .16s ease,filter .16s ease}
.tbtn:not(.on):hover,.vbtn:hover,.hb:not(.on):hover,.fb:not(.on):hover,.rot:hover,
.set-btns button:not(.primary):hover,.edit-actions button:not(.done):hover,.diary-head button:hover,.set-head button:hover{
  transform:translateY(-2px);background:var(--ui-hi);border-color:#d9a45f;color:#7a4d20;box-shadow:0 5px 14px rgba(217,164,95,.28)}
.tbtn.on,.hb.on,.fb.on{color:#fff;border-color:#659441;background:linear-gradient(160deg,#93c26a,#72a24c);box-shadow:0 4px 12px rgba(111,158,74,.32)}
.tbtn.on b,.hb.on b{color:#fff}
.fb.on:before{background:#fff}
.tbtn.on:hover,.hb.on:hover,.fb.on:hover{filter:brightness(1.08)}
.sc,.wc{border-radius:var(--ui-r)}
/* ===== 正规游戏框架：开始菜单 / 壁纸三态 / 帮助 / 成就 / 设置扩展 / 存档导入导出 ===== */
/* 开始菜单 */
#startScreen{position:absolute;inset:0;z-index:90;display:flex;align-items:center;justify-content:center;background:radial-gradient(ellipse at 50% 40%,rgba(28,38,34,.55),rgba(12,16,15,.9));backdrop-filter:blur(7px);transition:opacity .5s}
#startScreen.hide{opacity:0;pointer-events:none}
.ss-card{width:min(460px,92vw);text-align:center;color:#f3ede0;font-family:system-ui,-apple-system,sans-serif;padding:10px}
.ss-logo{font-size:56px;line-height:1;margin-bottom:6px;filter:drop-shadow(0 6px 18px rgba(0,0,0,.5))}
.ss-title{font-size:42px;font-weight:200;letter-spacing:12px;margin:0 0 4px;text-indent:12px;text-shadow:0 4px 20px rgba(0,0,0,.6)}
.ss-sub{font-size:12px;letter-spacing:3px;color:#c9b58e;margin-bottom:30px}
.ss-btn{display:block;width:100%;max-width:280px;margin:0 auto 11px;padding:13px 18px;border-radius:12px;border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.08);color:#f3ede0;font-size:14px;letter-spacing:2px;cursor:pointer;transition:all .18s;backdrop-filter:blur(4px)}
.ss-btn:hover{transform:translateY(-2px);background:rgba(255,255,255,.16);border-color:#d9a45f}
.ss-btn.primary{background:linear-gradient(160deg,#93c26a,#72a24c);border-color:#8fbe64;color:#fff;font-weight:600;box-shadow:0 6px 20px rgba(114,162,76,.35)}
.ss-btn.primary:hover{filter:brightness(1.08)}
.ss-meta{margin-top:26px;font-size:10px;color:#8a9a90;letter-spacing:1px}
.ss-save{font-size:11px;color:#d9b98a;margin-bottom:18px;min-height:14px}
/* 壁纸三态：壁纸态隐藏全部 HUD，只留一个极淡的退出提示 */
body.wallpaper #hotbar,body.wallpaper #clock,body.wallpaper #statDock,body.wallpaper #log,
body.wallpaper #buildTop,body.wallpaper #buildBox,body.wallpaper #libPanel,body.wallpaper #editOps,body.wallpaper #editCorner,
body.wallpaper #sceneTag,body.wallpaper #companion,body.wallpaper #moodNow,body.wallpaper #sayBubble,body.wallpaper #prog,
body.wallpaper #speedExit,body.wallpaper #toast{display:none!important}
#wallExit{position:absolute;right:14px;top:14px;z-index:30;background:rgba(20,26,24,.5);color:#eaf2ed;border:1px solid rgba(255,255,255,.16);
  border-radius:20px;padding:7px 14px;font-size:11px;letter-spacing:1px;cursor:pointer;opacity:.25;transition:opacity .2s;display:none}
#wallExit:hover{opacity:1}
body.wallpaper #wallExit{display:block}
/* 成就与统计独立窗口 */
#achView{position:absolute;inset:0;z-index:41;background:rgba(60,45,28,.5);backdrop-filter:blur(5px);display:none;align-items:center;justify-content:center}
#achView.on{display:flex}
.ach-wrap{width:min(620px,92vw);max-height:86vh;overflow:auto;background:#fffaf0;border:1px solid #e7d6b6;border-radius:18px;padding:20px 24px;box-shadow:0 20px 55px rgba(60,40,18,.35);font-family:system-ui,sans-serif}
.ach-wrap h2{font-size:18px;color:#8a5a2b;margin:0 0 4px}
.ach-wrap .asub{font-size:11px;color:#b09a78;margin-bottom:16px}
.ach-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(88px,1fr));gap:9px;margin:8px 0 18px}
.ach-item{text-align:center;padding:11px 6px;border-radius:12px;border:1px solid #ecdfc6;background:#fffdf7}
.ach-item.got{background:linear-gradient(160deg,#fff6dd,#ffe9bf);border-color:#e6b866;box-shadow:0 3px 12px rgba(212,155,60,.25)}
.ach-item .ai{font-size:24px;filter:grayscale(1);opacity:.4}
.ach-item.got .ai{filter:none;opacity:1}
.ach-item .an{font-size:10px;color:#8b7355;margin-top:5px;line-height:1.3}
.ach-item.got .an{color:#7a4d20;font-weight:600}
.ach-stat{display:flex;justify-content:space-between;align-items:center;padding:8px 11px;margin:5px 0;border-radius:10px;background:#fffdf7;border:1px solid #ecdfc6;font-size:12px;color:#6f5b40}
.ach-stat b{color:#a96725;font-size:14px}
.ach-bar{height:6px;border-radius:4px;background:#efe3cc;margin-top:4px;overflow:hidden}
.ach-bar i{display:block;height:100%;background:linear-gradient(90deg,#93c26a,#e0b45a);border-radius:4px}
.ach-foot{margin-top:16px;padding-top:12px;border-top:1px dashed #eadabc;text-align:right}
.ach-foot button{font-size:11px;color:#fff;background:#d98b3c;border:1px solid #c97c30;border-radius:8px;padding:6px 12px;cursor:pointer}
/* 帮助弹窗 */
#helpView{position:absolute;inset:0;z-index:40;background:rgba(60,45,28,.5);backdrop-filter:blur(5px);display:none;align-items:center;justify-content:center}
#helpView.on{display:flex}
.help-wrap{width:min(680px,92vw);max-height:86vh;overflow:auto;background:#fffaf0;border:1px solid #e7d6b6;border-radius:18px;padding:20px 24px;box-shadow:0 20px 55px rgba(60,40,18,.35);font-family:system-ui,sans-serif}
.help-wrap h2{font-size:18px;color:#8a5a2b;margin:0 0 4px}
.help-wrap .hsub{font-size:11px;color:#b09a78;margin-bottom:14px}
.help-tabs{display:flex;gap:6px;margin-bottom:14px;border-bottom:1px solid #eadabc;padding-bottom:8px}
.help-tabs button{font-size:12px;padding:7px 13px;border:1px solid #e8d7b8;border-radius:9px;background:#fffdf7;color:#8b7355;cursor:pointer}
.help-tabs button.on{background:#8fbe64;border-color:#659441;color:#fff;font-weight:600}
.help-page{display:none;font-size:12px;color:#6f5b40;line-height:1.9}
.help-page.on{display:block}
.help-page h3{font-size:13px;color:#a96725;margin:14px 0 6px}
.help-page table{width:100%;border-collapse:collapse;font-size:11px}
.help-page td{padding:4px 8px;border-bottom:1px dashed #eadabc}
.help-page td:first-child{color:#b57a2e;font-weight:600;width:34%}
.help-foot{margin-top:16px;padding-top:12px;border-top:1px dashed #eadabc;font-size:10px;color:#a99880;display:flex;align-items:center}
.help-foot button{margin-left:auto;font-size:11px;color:#fff;background:#d98b3c;border:1px solid #c97c30;border-radius:8px;padding:6px 12px;cursor:pointer}
/* 设置扩展：滑杆与开关行 */
.set-range{display:flex;align-items:center;gap:9px;font-size:11px;color:#8b7355;margin:7px 0}
.set-range label{width:64px;flex:none;font-weight:600;color:#a96725}
.set-range input[type=range]{flex:1;accent-color:#8fbe64;cursor:pointer}
.set-range b{width:38px;text-align:right;color:#7fae5a;font-weight:600}
.set-chips{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}
.set-chips button{font-size:11px;color:#7a4d20;background:#fffdf7;border:1px solid #e8d7b8;border-radius:9px;padding:6px 11px;cursor:pointer}
.set-chips button.on{background:#8fbe64;border-color:#659441;color:#fff;font-weight:600}
/* toast 增强 */
#toast{z-index:70}
/* 购买确认弹窗：防误触乱花钱 */
#buyConfirm{position:absolute;inset:0;z-index:90;display:none;align-items:center;justify-content:center;background:rgba(40,28,14,.42);backdrop-filter:blur(3px)}
#buyConfirm.on{display:flex}
#buyConfirm .bc-card{width:300px;background:linear-gradient(160deg,#fffdf7,#fff6e6);border:1px solid #dcb06a;border-radius:18px;padding:22px 24px 18px;text-align:center;box-shadow:0 18px 50px rgba(60,40,18,.4);animation:bcPop .22s ease-out}
@keyframes bcPop{from{transform:scale(.9);opacity:0}to{transform:scale(1);opacity:1}}
#buyConfirm .bc-ic{font-size:42px;line-height:1;margin-bottom:8px}
#buyConfirm .bc-title{font-size:13px;color:#9a6a2f;margin-bottom:3px}
#buyConfirm .bc-name{font-size:18px;font-weight:700;color:#6b4218;margin-bottom:10px}
#buyConfirm .bc-price{font-size:24px;font-weight:800;color:#c07a34;margin-bottom:4px}
#buyConfirm .bc-bal{font-size:11px;color:#a08460;margin-bottom:18px}
#buyConfirm .bc-btns{display:flex;gap:10px}
#buyConfirm .bc-btns button{flex:1;padding:10px 0;border-radius:11px;font-size:13px;font-weight:700;cursor:pointer;transition:all .15s;border:1px solid #e0cfae}
#buyConfirm .bc-cancel{background:#fff4e2;color:#8a6c4a}
#buyConfirm .bc-cancel:hover{background:#e8dcc4}
#buyConfirm .bc-ok{background:linear-gradient(160deg,#98c96f,#72a24c);color:#fff;border-color:#5e8a3c}
#buyConfirm .bc-ok:hover{filter:brightness(1.08)}
#buyConfirm .bc-ok:disabled{background:#d8d2c4;color:#a49b8a;border-color:#cdc5b6;cursor:not-allowed;filter:none}
/* ===== 生活系统 ===== */
#walletHud{position:absolute;right:14px;top:14px;z-index:7;display:flex;align-items:center;gap:4px;padding:7px 13px;border-radius:12px;background:linear-gradient(160deg,rgba(255,250,238,.95),rgba(246,232,208,.95));border:1px solid #e6d3ae;box-shadow:0 3px 12px rgba(140,100,45,.14);cursor:pointer;font-size:12px;color:#7a4d20;transition:transform .15s}
#walletHud:hover{transform:translateY(-2px)}
#walletHud .wh-ic{font-size:15px}
#walletHud .wh-lab{color:#a08a6a;font-size:11px}
#walletHud b{font-size:16px;color:#b5761f;min-width:22px;text-align:right}
/* 外出场景卡：大肥鱼在户外时显示对应插画+地点+倒计时，回家自动隐藏 */
#outingCard{position:absolute;right:14px;top:60px;z-index:7;width:198px;display:none;flex-direction:column;gap:0;border-radius:14px;overflow:hidden;background:linear-gradient(160deg,rgba(255,251,242,.96),rgba(243,229,205,.96));border:1px solid #e6d3ae;box-shadow:0 6px 20px rgba(120,80,30,.22)}
#outingCard.on{display:flex;animation:oc-in .35s ease}
@keyframes oc-in{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:none}}
#outingCard .oc-pic{width:100%;height:132px;object-fit:cover;display:block;background:linear-gradient(135deg,#dce9f5,#f3e6cd)}
#outingCard .oc-emoji{width:100%;height:92px;display:flex;align-items:center;justify-content:center;font-size:52px;background:linear-gradient(135deg,#e8f2fb,#f7ead2)}
#outingCard .oc-body{padding:8px 11px 10px}
#outingCard .oc-t{font-size:13px;font-weight:700;color:#7a4d20;display:flex;align-items:center;gap:5px}
#outingCard .oc-t .dot{width:7px;height:7px;border-radius:50%;background:#57b56a;box-shadow:0 0 0 3px rgba(87,181,106,.18);animation:oc-pulse 1.8s infinite}
@keyframes oc-pulse{50%{opacity:.45}}
#outingCard .oc-sub{font-size:11px;color:#9c8460;margin-top:3px}
#outingCard .oc-bar{height:5px;border-radius:4px;background:#e9dcc0;margin-top:8px;overflow:hidden}
#outingCard .oc-bar i{display:block;height:100%;background:linear-gradient(90deg,#7fc98a,#4fae7a);border-radius:4px}
body.wallpaper #outingCard{display:none!important}
#walletHud .wh-sep{width:1px;height:15px;background:#dcc6a2;margin:0 4px}
#lifeView{position:absolute;inset:0;z-index:26;display:none;align-items:center;justify-content:center;background:rgba(50,34,18,.44);backdrop-filter:blur(5px)}
#lifeView.on{display:flex}
.lf-wrap{width:min(940px,94vw);height:min(680px,88vh);display:flex;flex-direction:column;background:linear-gradient(160deg,#fffaf0,#f7ecda);border:1px solid #e6d3ae;border-radius:20px;box-shadow:0 20px 60px rgba(60,40,20,.32);overflow:hidden}
.lf-head{display:flex;align-items:center;justify-content:space-between;padding:15px 22px 12px;border-bottom:1px solid #e9d9ba;background:linear-gradient(160deg,#fff8e9,#f5e7cd)}
.lf-head h2{margin:0;font-size:18px;color:#7a4d20;letter-spacing:.5px}
.lf-head .lf-sub{font-size:11px;color:#a08a6a;margin-top:3px}
.lf-close{border:none;background:#f0e2c8;color:#7a4d20;border-radius:9px;padding:7px 15px;cursor:pointer;font-size:13px;font-weight:600}
.lf-close:hover{background:#e6d1a8}
#lifeBody{display:flex;flex-direction:column;flex:1;min-height:0}
.lf-tabs{display:flex;gap:6px;padding:11px 20px;flex-wrap:wrap;border-bottom:1px solid #e9d9ba;background:rgba(255,252,244,.6)}
.lf-tab{border:1px solid transparent;background:transparent;color:#9a8262;padding:8px 15px;border-radius:10px;cursor:pointer;font-size:13px;font-weight:500}
.lf-tab:hover{background:#f5e8d0}
.lf-tab.on{background:linear-gradient(160deg,#98c96f,#72a24c);color:#fff;box-shadow:0 3px 10px rgba(114,162,76,.3)}
.lf-content{flex:1;overflow-y:auto;padding:16px 22px 24px}
.lf-note{font-size:12px;line-height:1.85;color:#8a6f4c;background:rgba(255,250,238,.85);border:1px solid #eddcc0;border-radius:10px;padding:10px 14px;margin-bottom:14px}
.lf-note b{color:#8a5a2b}
.lf-note.cool{background:#f3f0fb;border-color:#ddd4f0;color:#6d5b8a}
.lf-note.result{background:#eef6e6;border-color:#d3e8c0;color:#5a7a3a}
.lf-sechead{font-size:13px;font-weight:700;color:#8a5a2b;margin:18px 0 10px;padding-left:10px;border-left:3px solid #d9a441}
.lf-cards{display:flex;gap:14px;flex-wrap:wrap}
.lf-card{flex:1;min-width:220px;background:linear-gradient(160deg,#fff,#fbf3e4);border:1px solid #e6d3ae;border-radius:14px;padding:16px 18px;box-shadow:0 3px 12px rgba(140,100,45,.08)}
.lf-card.pet{background:linear-gradient(160deg,#fff,#eef6e6);border-color:#cfe3b8}
.lf-ct{font-size:12px;color:#a08a6a;margin-bottom:6px}
.lf-big{font-size:30px;font-weight:700;color:#b5761f;line-height:1.1}
.lf-card.pet .lf-big{color:#6f9a3a}
.lf-sub{font-size:11px;color:#a08a6a;margin-top:6px}
.lf-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:10px}
.lf-item{display:flex;flex-direction:column;align-items:center;gap:3px;padding:12px 8px;background:linear-gradient(160deg,#fffdf8,#f7ecd8);border:1px solid #e6d3ae;border-radius:12px;cursor:pointer;transition:transform .12s,box-shadow .12s;color:#7a4d20}
.lf-item:hover:not(:disabled){transform:translateY(-3px);box-shadow:0 6px 16px rgba(140,100,45,.16);border-color:#d9a441}
.lf-item:disabled{opacity:.42;cursor:not-allowed;filter:grayscale(.5)}
.lf-item.money{border-color:#8fc49a;background:linear-gradient(160deg,#fff,#eef7e9)}
.lf-item.drink{border-color:#a8d1b0;background:linear-gradient(160deg,#fff,#eef7e9)}
.lf-item.lack{opacity:.5;cursor:not-allowed}
.lf-ic{font-size:26px;line-height:1}
.lf-nm{font-size:12px;font-weight:600;margin-top:3px}
.lf-meta{font-size:10.5px;color:#a08a6a}
.lf-fx{font-size:10px;color:#5f9a3a;margin-top:2px}
.lf-progress{background:linear-gradient(160deg,#fff,#f7ecda);border:1px solid #e6d3ae;border-radius:12px;padding:13px 16px;margin-bottom:14px}
.lf-pt{font-size:13px;font-weight:600;color:#7a4d20;margin-bottom:9px}
.lf-bar{height:9px;border-radius:6px;background:#eadcc0;overflow:hidden}
.lf-bar i{display:block;height:100%;background:linear-gradient(90deg,#98c96f,#72a24c);border-radius:6px;transition:width .5s}
.lf-ledger{background:rgba(255,252,244,.7);border:1px solid #eddcc0;border-radius:10px;overflow:hidden}
.lf-row{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:8px 13px;border-bottom:1px dashed #eaddc4;font-size:12px;color:#6d5233}
.lf-row:last-child{border-bottom:none}
.lf-row .pos{color:#5f9a3a}
.lf-row .neg{color:#d4703a}
.lf-dim{color:#b09a78;font-size:11px}
.lf-empty{padding:16px;text-align:center;color:#b09a78;font-size:12px}
.lf-mini-btn{border:1px solid #dcc6a2;background:#fffaf0;color:#8a5a2b;border-radius:7px;padding:3px 10px;cursor:pointer;font-size:11px}
.lf-mini-btn:hover{background:#f0e2c8}
.lf-mini-btn.sell{border-color:#a8d1b0;color:#5f9a3a;background:#f2f8ec}
.lf-primary{display:block;width:100%;margin-top:12px;padding:10px;border:none;border-radius:10px;background:linear-gradient(160deg,#98c96f,#72a24c);color:#fff;font-size:13px;font-weight:600;cursor:pointer}
.lf-primary:hover{filter:brightness(1.06)}
.lf-chips{display:flex;gap:8px;flex-wrap:wrap}
.lf-chip{background:linear-gradient(160deg,#fff,#eef6e6);border:1px solid #cfe3b8;border-radius:20px;padding:5px 12px;font-size:12px;color:#5f7a3a}
.lf-plotgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:11px}
.lf-plot{background:linear-gradient(160deg,#fffdf8,#f3e6cd);border:1px solid #e0cba4;border-radius:12px;padding:11px;text-align:center}
.lf-plot.dry{border-color:#e6b892;background:linear-gradient(160deg,#fff8f0,#f7e2cf)}
.lf-plot.empty{opacity:.55;border-style:dashed}
.lf-pic{font-size:30px;line-height:1.2}
.lf-pl{font-size:11px;color:#8a6f4c;margin:4px 0 3px}
.lf-eta{font-size:10px;color:#5f9a3a;min-height:13px;margin-bottom:6px}
.lf-plot.dry .lf-eta{color:#c8753a}
.lf-mini{height:6px;border-radius:4px;background:#eadcc0;overflow:hidden}
.lf-mini i{display:block;height:100%;background:linear-gradient(90deg,#98c96f,#72a24c)}
.lf-btns{display:flex;gap:5px;justify-content:center;margin-top:8px}
.lf-btns button{border:1px solid #dcc6a2;background:#fffaf0;border-radius:7px;width:30px;height:26px;cursor:pointer;font-size:13px}
.lf-btns button:hover{background:#f0e2c8}
.lf-btns button.ok{border-color:#9cc47f;background:#eef7e6}
.lf-btns button.ok:hover{background:#dceec9}
.lf-btns button.sell{border-color:#e0b478;background:#fff1d9}
.lf-btns button.sell:hover{background:#ffe2b0}
body.wallpaper #walletHud,body.wallpaper #lifeView{display:none!important}

</style></head><body>
<div id="app"><div id="stage">
<div id="wxFx"><canvas id="wxCv"></canvas></div>
<div id="hud" style="top:106px"></div>
<button id="wallExit" onclick="exitWallpaper()" title="退出壁纸模式（Esc）">✕ 退出壁纸 · 双击画面也可退出</button>
<div id="clock" onclick="cyclePhase()" title="点击选择场景光照与天气（时间始终真实）">
  <div class="clk-l"><div id="clkTime">12:31</div><div id="clkDate">11月19日 · 周四</div><div id="clkPhase">☀正午</div></div>
  <div class="clk-r"><div id="clkWIcon">☁️</div><div id="clkWTemp">阴 20°C</div></div>
  <div class="clk-hint">点击换场景 / 天气</div>
</div>
<div id="scenePicker">
  <div class="sp-head"><b>场景 &amp; 天气</b><span class="sp-x" onclick="closeScenePicker()">✕</span></div>
  <div id="sceneTag">跟随实时时钟</div>
  <div class="sp-lbl">场景光照（时间不受影响）</div>
  <div id="sceneGrid"></div>
  <div class="sp-lbl">天气</div>
  <div id="weatherGrid"></div>
</div>
<div id="tools">
<button class="followchip" id="btnFollow" onclick="setFollow(!followChar)" title="跟随人物（点角色也可切换）"><b>◎</b><span>跟随</span></button>
<button class="floorchip" id="btnFloor" onclick="toggleViewFloor()" title="切换查看楼层：一楼 / 二楼（人物留在原层做事）"><b>⇅</b><span id="floorBtnLabel">1F</span></button>
</div>
<div id="prog"><div id="progfill"></div></div>
<div id="sayBubble"></div>
<div id="loopBadge"><span class="lb-dot"></span><span>持续：<b id="loopName">…</b></span><span class="lb-x" onclick="cancelLoop()">⏹ 停止</span></div>
<div id="actmenu"></div>
<div id="radial"><div class="rhub" onclick="closeRadial()"><b>✕</b><span></span></div></div>
<!-- 装修态：底部中间浮动操作条（选中家具后出现） -->
<div id="editOps" class="edit-actions">
<button onclick="unifiedUndo()" title="撤销 Ctrl+Z">↶ 撤销</button>
<button onclick="unifiedRedo()" title="重做 Ctrl+Y">↷ 重做</button>
<button class="done" onclick="exitEditSuite()" title="完成编辑">✓ 完成</button>
</div>
<div id="libPanel"><div class="lib-sticky">
<div class="lib-head"><span class="lib-badge" onclick="toggleLibCollapse()" title="点这里收起/展开">🛍</span><h2 id="libTitle">🛍 商城</h2><span class="lib-count" id="libCount">—</span><div class="lib-tabs"><button class="lib-tab on" data-lt="shop" onclick="switchLibTab('shop')">🛍 商城</button><button class="lib-tab" data-lt="store" onclick="switchLibTab('store')">📦 仓库</button></div><input id="libSearch" type="text" placeholder="🔍 搜索家具 / 房间…" oninput="renderLibPanel()" autocomplete="off"><button onclick="toggleLibCollapse()" title="收起面板">收起 ⌄</button></div>
<div class="lib-cats" id="libCats"></div>
</div>
<div class="lib-grid" id="libGrid"></div>
<div class="wh-list" id="libWarehouse" style="display:none"></div></div>
<!-- 硬装设计面板：地板 / 墙面 / 墙布局 / 楼梯二楼 -->
<div id="shellPanel"><div class="lib-head"><h2>🏠 硬装设计</h2><button onclick="toggleShellPanel()">关闭 ×</button></div>
<p class="lib-tip">改地板、墙面、墙体布局和楼梯二楼，点选即时预览，按右下角「✓ 应用」生效并可撤销。所有改动随存档保存。</p>
<div class="sh-tabs">
<button class="sh-tab on" data-tab="floor" onclick="shTab('floor')">🧱 地板</button>
<button class="sh-tab" data-tab="wall" onclick="shTab('wall')">🧱 墙面</button>
<button class="sh-tab" data-tab="layout" onclick="shTab('layout')">🚪 墙体布局</button>
<button class="sh-tab" data-tab="upper" onclick="shTab('upper')">⬆️ 楼梯二楼</button>
</div>
<div id="shBody"></div>
<div class="sh-row" style="margin-top:14px;justify-content:flex-end">
<button class="sh-chip" onclick="shRevert()">↶ 还原本次</button>
<button class="sh-chip primary" onclick="shApply()">✓ 应用</button>
</div>
</div>
<!-- 建造模式：左侧工具箱（按功能分区） -->
<div id="buildBox">
  <div class="bt">🏗 建造</div>
  <div class="bm-group first">选择 · 结构</div>
  <div class="bm-row">
    <button class="btool on" data-tool="select" onclick="bmTool_('select')"><span class="ic">➤</span>选择</button>
    <button class="btool" data-tool="wall" onclick="bmTool_('wall')"><span class="ic">▭</span>建造墙壁</button>
    <button class="btool" data-tool="floor" onclick="bmTool_('floor')"><span class="ic">▨</span>建造地板</button>
  </div>
  <div class="bm-group" id="wallTypeGroup">墙壁类型（建造墙壁时用）</div>
  <div class="bm-row" id="wallTypeRow">
    <button class="btool wt on" data-wt="full" onclick="bmWallType_('full')"><span class="ic">▮</span>全墙</button>
    <button class="btool wt" data-wt="half" onclick="bmWallType_('half')"><span class="ic">▬</span>半墙</button>
    <button class="btool wt" data-wt="fence" onclick="bmWallType_('fence')"><span class="ic">║</span>栅栏</button>
  </div>
  <div class="bm-group">拆除（二选一，绝不互相误删）</div>
  <div class="bm-row">
    <button class="btool" data-tool="wallErase" onclick="bmTool_('wallErase')"><span class="ic">⊟</span>拆墙</button>
    <button class="btool" data-tool="floorErase" onclick="bmTool_('floorErase')"><span class="ic">⌫</span>拆地板</button>
  </div>
  <div class="bm-group">通行 · 开口</div>
  <div class="bm-row">
    <button class="btool" data-tool="door" onclick="bmTool_('door')"><span class="ic">▣</span>门</button>
    <button class="btool" data-tool="window" onclick="bmTool_('window')"><span class="ic">⊞</span>窗</button>
    <button class="btool" data-tool="stair" onclick="bmTool_('stair')"><span class="ic">☰</span>楼梯</button>
  </div>
  <div class="bm-row">
    <button class="btool" data-tool="fixtureErase" onclick="bmTool_('fixtureErase')" title="拆除硬装：只删门/窗/楼梯，不拆墙壁和地板"><span class="ic">✕</span>拆硬装</button>
  </div>
  <div class="bm-group">辅助</div>
  <div class="bm-row">
    <button class="btool" data-tool="picker" onclick="bmTool_('picker')"><span class="ic">◈</span>滴管</button>
  </div>
  <div class="bmat"><div class="bl">材质（建造地板 / 滴管用）</div><div class="bchips" id="bmMats"></div>
    <div class="bcolorrow"><input type="color" id="bmColor" value="#c99a61" oninput="bmColorDraft=parseInt(this.value.slice(1),16)">
      <button class="bcy" onclick="applyBmColor()" title="应用这个颜色">✓</button>
      <button class="bcn" onclick="cancelBmColor()" title="取消，恢复原色">✕</button></div></div>
</div>
<!-- 建造模式：顶部楼层 / 撤销 / 高级 -->
<div id="buildTop">
  <button class="tab on" id="tabHard" onclick="switchEditTab('hard')">🧱 硬装</button>
  <button class="tab" id="tabSoft" onclick="switchEditTab('soft')">🛋 软装</button>
  <span class="sep"></span>
  <span class="fl">楼层</span>
  <button class="fb on" id="bmF0" onclick="setEditFloor(0)">1F</button>
  <button class="fb" id="bmF1" onclick="setEditFloor(1)">2F</button>
  <span class="sep"></span>
  <button class="snap" id="gridSnapBtn" onclick="cycleGridSnap()" title="网格吸附，快捷键 G">▦ 1格</button>
  <button class="snap" id="gridVisBtn" onclick="toggleRoomGrid()" title="显示/隐藏地板网格，快捷键 H">▦ 网格</button>
  <button class="snap" id="angleSnapBtn" onclick="cycleAngleSnap()" title="角度吸附，快捷键 R 旋转">⟳ 45°</button>
  <span class="bt-spacer"></span>
  <button class="ub" onclick="unifiedUndo()" title="撤销 Ctrl+Z">↶</button>
  <button class="ub" onclick="unifiedRedo()" title="重做 Ctrl+Y">↷</button>
  <span class="sep"></span>
  <button class="adv" onclick="toggleShellPanel()">高级参数</button>
  <button class="done" onclick="exitEditSuite()" title="完成编辑，快捷键 Esc">✓ 完成</button>
</div>
<div id="buildHint"></div>
<div id="editTag"></div>
<div id="floatingTools">
  <button onclick="editToolMove()" title="移动：直接拖家具，方向键微调">✥</button>
  <button onclick="editRotate(angleStep())" title="旋转，快捷键 R">↻</button>
  <button onclick="duplicateSelected()" title="复制一份，快捷键 Ctrl+D">⧉</button>
  <button id="btnFurnPicker" onclick="toggleFurnPicker()" title="滴管复制家具，快捷键 I">◈</button>
  <button class="del" onclick="delCurrentFurn()" title="删除，快捷键 Del">🗑</button>
</div>
<div id="outingCard"><div id="ocVisual"></div><div class="oc-body"><div class="oc-t"><span class="dot"></span><span id="ocName">外出中</span></div><div class="oc-sub" id="ocSub">它正在外面玩</div><div class="oc-bar"><i id="ocBar"></i></div></div></div>
<div id="toast"><div class="ti" id="toasti"></div><div class="tt" id="toastt"></div><div class="tb" id="toastb"></div></div>
<div id="buyConfirm"><div class="bc-card"><div class="bc-ic" id="bcIc">🪑</div><div class="bc-title">确认购买这件家具？</div><div class="bc-name" id="bcName">家具</div><div class="bc-price" id="bcPrice">¥0</div><div class="bc-bal" id="bcBal">钱包余额 ¥0</div><div class="bc-btns"><button class="bc-cancel" onclick="closeBuyConfirm()">取消</button><button class="bc-ok" id="bcOk" onclick="confirmBuyOk()">确认购买</button></div></div></div>
<div id="hotbar">
<div class="hb-group">
<button class="hb" id="btnLife" onclick="toggleLife()" title="生活菜单：钱包 / 打工 / 外出 / 种植 / 厨房 / 仓库（Esc 设置）"><b>☰</b><span>生活</span></button>
<button class="hb" id="btnMinigames" hidden title="看大肥鱼用大模型代打"><b>🎮</b><span>看大肥鱼玩</span></button>
<button class="hb" id="btnChar" onclick="togglePanel()" title="人物状态 / 背包 / 日记"><b>♟</b><span>人物</span></button>
<button class="hb" id="btnDeco" onclick="toggleDeco()" title="装修 / 编辑布局"><b>✎</b><span>装修</span></button>
<button class="hb" id="btnShell" onclick="toggleBuild()" title="建造模式 / 图形化设计房子"><b>▧</b><span>建造</span></button>
<button class="hb" id="btnDiary" onclick="showDiary()" title="查看日记"><b>▤</b><span>日记</span></button>
</div>
</div>

<!-- 生活系统：钱包常驻HUD + 生活面板 -->
<div id="walletHud" onclick="toggleLife(true)" title="点开生活面板">钱包：<b>30</b><span class="wh-sep"></span>零花钱：<b>0</b></div>
<div id="lifeView"><div class="lf-wrap">
<div class="lf-head"><div><h2>🏡 生活 · 一间屋的日子</h2><div class="lf-sub">钱包 · 打工 · 外出 · 种植 · 厨房 · 仓库</div></div><button class="lf-close" onclick="toggleLife(false)">关闭 ×</button></div>
<div id="lifeBody"></div>
</div></div>
<!-- 统一编辑态：软装时右下角只保留待机小人，保存/取消由撤销栈替代 -->
<div id="editCorner">
<div id="buddy"><canvas id="buddyCv" width="216" height="216"></canvas><div class="bt">🌙 编辑中 · 休息一下</div></div>
</div>
<div id="statDock"><div class="qstat" id="qst-hunger" onclick="dispatchNeed('hunger')" title="饱食：点一下派它去填饱肚子"><div class="qi">🍚</div><div class="qv" id="qv-hunger">80</div><div class="qk">饱食</div><div class="qbar" id="qbar-hunger"></div></div><div class="qstat" id="qst-thirst" onclick="dispatchNeed('thirst')" title="水分：点一下派它去喝水"><div class="qi">🥤</div><div class="qv" id="qv-thirst">80</div><div class="qk">水分</div><div class="qbar" id="qbar-thirst"></div></div><div class="qstat" id="qst-energy" onclick="dispatchNeed('energy')" title="精力：点一下派它去休息"><div class="qi">⚡</div><div class="qv" id="qv-energy">80</div><div class="qk">精力</div><div class="qbar" id="qbar-energy"></div></div><div class="qstat" id="qst-mood" onclick="dispatchNeed('mood')" title="心情：点一下派它去放松"><div class="qi">♥</div><div class="qv" id="qv-mood">80</div><div class="qk">心情</div><div class="qbar" id="qbar-mood"></div></div><div class="qstat" id="qst-hygiene" onclick="dispatchNeed('hygiene')" title="清洁：点一下派它去洗漱"><div class="qi">✿</div><div class="qv" id="qv-hygiene">80</div><div class="qk">清洁</div><div class="qbar" id="qbar-hygiene"></div></div></div>
<div id="log"><div class="logline cur" id="log0">右键家具=做事 · WASD=平移视角 · 点小人=跟随 · 底部✎=装修 · 滚轮=缩放</div></div>
</div>
<!-- 设置弹窗（Esc / 齿轮打开）：保存、读取、玩法说明 -->
<div id="settings"><div class="set-wrap">
<aside class="set-nav">
  <div class="set-nav-hd"><h2>⚙ 设置</h2><p>把这间屋调成你喜欢的样子</p></div>
  <div class="set-nav-list">
    <button class="set-nav-item on" data-sp="save" onclick="switchSetPage('save')"><span class="ni">💾</span>存档管理</button>
    <button class="set-nav-item" data-sp="display" onclick="switchSetPage('display')"><span class="ni">🖥</span>画面与显示</button>
    <button class="set-nav-item" data-sp="ach" onclick="switchSetPage('ach')"><span class="ni">🏅</span>成就与统计</button>
    <button class="set-nav-item" data-sp="help" onclick="switchSetPage('help')"><span class="ni">❓</span>帮助与快捷键</button>
    <button class="set-nav-item" data-sp="sys" onclick="switchSetPage('sys')"><span class="ni">🕐</span>时间与 AI</button>
    <button class="set-nav-item" data-sp="menu" onclick="backToMenu()"><span class="ni">↩</span>返回主菜单</button>
  </div>
  <div class="set-nav-ft">时间始终实时 · 无暂停倍速<br>进度自动保存在本机</div>
</aside>
<div class="set-main">
  <div class="set-bar"><h3 id="setTitle">💾 存档管理</h3><button onclick="toggleSettings(false)">关闭 ×</button></div>
  <div class="set-body">

    <!-- 存档管理 -->
    <div class="set-page on" data-sp="save">
      <div class="set-sec">💾 本机存档</div>
      <div class="set-row">进度会自动保存在本机，并额外写两份磁盘镜像防止丢失。当前状态：<span class="set-time" id="setTime">—</span></div>
      <div class="set-btns">
        <button class="primary" onclick="saveGame()">💾 保存到本机</button>
        <button onclick="loadGame(true)">📂 读取存档</button>
      </div>
      <div class="set-sec">📦 存档搬家（换机器 / 备份）</div>
      <div class="set-row">导出成一个 JSON 文件保存；换机器后在设置里导入这个文件，再点「读取存档」即可接着住。导入会同时写回磁盘镜像。</div>
      <div class="set-btns">
        <button onclick="exportSave()">⇩ 导出存档</button>
        <button onclick="importSave()">⇧ 导入存档</button>
      </div>
    </div>

    <!-- 画面与显示 -->
    <div class="set-page" data-sp="display">
      <div class="set-sec">🖥 画质与界面</div>
      <div class="set-row">
        <div class="set-range"><label>画面</label><input type="range" id="setQual" min="0" max="2" step="1" value="1" oninput="setQuality(this.value)"><b id="setQualVal">标准</b></div>
        <div class="set-range"><label>界面大小</label><input type="range" id="setUiScale" min="80" max="130" step="5" value="100" oninput="setUiScale(this.value)"><b id="setUiScaleVal">100%</b></div>
        <div class="set-chips">
          <button id="setFullBtn" onclick="toggleFullscreen()">⛶ 全屏</button>
          <button onclick="toggleWallpaper()">🖼 壁纸模式</button>
        </div>
      </div>
      <div class="set-row" style="font-size:10px">默认「标准」画质下，若检测到设备帧率偏低会自动降一档保流畅；你手动选过画质后不会再自动调整。</div>
    </div>

    <!-- 成就与统计 -->
    <div class="set-page" data-sp="ach">
      <div class="set-sec">🏅 成就</div>
      <div class="set-row" style="padding:8px 12px"><span id="achCount">— 已解锁</span></div>
      <div class="ach-grid" id="achGrid"></div>
      <div class="set-sec">▤ 这一屋子的日子</div>
      <div id="achStats"></div>
    </div>

    <!-- 帮助与快捷键 -->
    <div class="set-page" data-sp="help">
      <div class="help-tabs">
        <button data-hp="guide" class="on" onclick="switchHelpPage('guide')">玩法</button>
        <button data-hp="keys" onclick="switchHelpPage('keys')">快捷键</button>
        <button data-hp="about" onclick="switchHelpPage('about')">关于</button>
      </div>
      <div class="help-page on" data-hp="guide">
        <h3>它是什么</h3>
        一个小人在 3D 房间里自己过日子：吃饭、喝水、睡觉、看书、追剧，会因 AI 性格接入而有不同的习惯和语气。默认「自由生活」，不用一直指挥。
        <h3>怎么操作</h3>
        <b>右键家具</b> → 走过去做事（弹动作菜单）；<b>左键点家具</b> → 选中；<b>拖场景</b> 旋转视角；<b>滚轮</b> 缩放；<b>WASD / 方向键</b> 平移；<b>双击</b> 复位全屋。<br>
        <b>底部</b>生活 / 人物 / 装修 / 建造 / 日记；<b>装修 / 建造</b>顶部切硬装 / 软装，改动即时保存，Ctrl+Z 撤销。
        <h3>时间与壁纸</h3>
        时间永远跟着真实时钟走，小人自己过日子。想把它当<b>会动的桌面壁纸</b>：这里点「🖼 壁纸模式」，游戏会沉到桌面最底层、桌面图标和其他窗口照常显示在上面，人物照常生活；按 <b>Esc</b> 或托盘图标退出，按 <b>P</b> 截图。点窗口关闭可<b>缩到右下角托盘</b>，像微信一样驻留。
        <h3>成就与存档</h3>
        「成就与统计」页看徽章和生活统计；「存档管理」页可一键导出 / 导入存档文件，换机器也能接着住。
      </div>
      <div class="help-page" data-hp="keys">
        <h3>通用</h3>
        <table>
          <tr><td>Esc</td><td>打开设置 / 关闭弹窗 / 完成编辑 / 退出壁纸</td></tr>
          <tr><td>P</td><td>截图（壁纸态与非壁纸态都能用）</td></tr>
          <tr><td>?</td><td>打开/关闭设置</td></tr>
          <tr><td>WASD · 方向键</td><td>平移视角</td></tr>
          <tr><td>滚轮 · 双击</td><td>缩放 · 复位全屋（壁纸态双击=退出）</td></tr>
        </table>
        <h3>编辑</h3>
        <table>
          <tr><td>Ctrl+Z / Ctrl+Y</td><td>撤销 / 重做</td></tr>
          <tr><td>Ctrl+D</td><td>复制选中家具</td></tr>
          <tr><td>G / H</td><td>网格吸附档 / 网格显隐</td></tr>
          <tr><td>PageUp / PageDown</td><td>切换 1F / 2F</td></tr>
          <tr><td>R</td><td>软装态旋转选中家具</td></tr>
          <tr><td>Q / E</td><td>左右旋转视角（每次 15°）</td></tr>
          <tr><td>I</td><td>滴管取家具</td></tr>
          <tr><td>Delete / Backspace</td><td>删除选中家具</td></tr>
          <tr><td>0~8（建造态）</td><td>切换建造工具</td></tr>
        </table>
      </div>
      <div class="help-page" data-hp="about">
        <h3>一间屋 · One Room</h3>
        一个用 Three.js 制作、打包成桌面应用的生活沙盘小游戏。
        <h3>版本</h3>
        <div id="aboutVer">v1.0.0</div>
        <h3>存档说明</h3>
        进度自动保存在本机，并额外写两份磁盘镜像防止本地存储被清空。可在「存档管理」中导出 / 导入，换机器也能接着住。
        <h3>技术</h3>
        Three.js r128 · Electron 28 · 单文件 HTML · 本地 AI 文件桥接。
        <div class="help-foot"><span>做得开心，住得舒心 🏠</span><button onclick="toggleSettings(false)">知道了</button></div>
      </div>
    </div>

    <!-- 时间与 AI -->
    <div class="set-page" data-sp="sys">
      <div class="set-sec">🕐 时间 / 场景氛围</div>
      <div class="set-row">
        <b>时间</b>永远跟随真实时钟（卡片显示真实几点+日期）。<b>场景光照</b>和<b>天气</b>是独立氛围，点左上时钟卡片打开选择器单独挑，随时可撤回「跟随实时」/「自动天气」。
      </div>
      <div class="set-sec">📖 日记</div>
      <div class="set-row">
        只记偶发小事、心情起伏和你的真实互动；吃饭喝水走路这类日常动作只在右下角一闪而过、不保存。接入的 AI 若有自己的记忆系统，日记会同步给它。
      </div>
      <div class="set-sec">🤖 AI 接入</div>
      <div class="set-row">
        桌面版读取同目录下 <code>bridge/persona.json</code>（性格）、<code>command.json</code>（实时指令）、写出 <code>state.json</code>/<code>events.json</code>。详见 <code>AI接入说明书.md</code>。<br>
        <span id="bridgeStatus" style="color:#7fd1ff">桥接状态：检测中…</span>
      </div>
    </div>

  </div>
</div>
</div></div>
<!-- 帮助 / 快捷键 / 关于 -->
<div id="helpView"><div class="help-wrap">
<h2>❓ 一间屋 · 操作帮助</h2>
<div class="hsub">一份随时可查的快速手册。版本号见「关于」页。</div>
<div class="help-tabs">
  <button data-hp="guide" class="on" onclick="switchHelpPage('guide')">玩法</button>
  <button data-hp="keys" onclick="switchHelpPage('keys')">快捷键</button>
  <button data-hp="about" onclick="switchHelpPage('about')">关于</button>
</div>
<div class="help-page on" data-hp="guide">
  <h3>它是什么</h3>
  一个小人在 3D 房间里自己过日子：吃饭、喝水、睡觉、看书、追剧，会因你的 AI 性格接入而有不同的习惯和语气。默认「自由生活」，不用一直指挥。
  <h3>怎么操作</h3>
  <b>右键家具</b> → 走过去做事（弹动作菜单）；<b>左键点家具</b> → 选中；<b>拖场景</b> 旋转视角；<b>滚轮</b> 缩放；<b>WASD / 方向键</b> 平移；<b>双击</b> 复位全屋。<br>
  <b>底部</b>生活 / 人物 / 装修 / 建造 / 日记 五个入口；<b>装修 / 建造</b>顶部切硬装 / 软装，改动即时保存，Ctrl+Z 撤销。成就与帮助已收进设置里。
  <h3>时间与壁纸</h3>
  时间永远跟着真实时钟走，小人自己过日子。想把它当<b>会动的壁纸</b>：设置里点「🖼 壁纸模式」，界面全部隐藏、全屏置底，人物照常生活；按 <b>P</b> 截图存到"图片/一间屋"，按 <b>Esc</b> 或双击画面退出。点窗口关闭可<b>缩到右下角托盘</b>，像微信一样驻留，点托盘图标回到屋子。
  <h3>成就与存档</h3>
  设置 →「🏅 成就与统计」看徽章和生活统计；设置 →「💾 存档管理」可一键<b>导出 / 导入存档</b>文件，换机器也能接着住。
</div>
<div class="help-page" data-hp="keys">
  <h3>通用</h3>
  <table>
    <tr><td>Esc</td><td>打开设置 / 关闭弹窗 / 完成编辑 / 退出壁纸</td></tr>
    <tr><td>P</td><td>截图（壁纸态与非壁纸态都能用）</td></tr>
    <tr><td>?</td><td>打开设置 → 帮助与快捷键</td></tr>
    <tr><td>WASD · 方向键</td><td>平移视角</td></tr>
    <tr><td>滚轮 · 双击</td><td>缩放 · 复位全屋（壁纸态双击=退出）</td></tr>
  </table>
  <h3>编辑</h3>
  <table>
    <tr><td>Ctrl+Z / Ctrl+Y</td><td>撤销 / 重做</td></tr>
    <tr><td>Ctrl+D</td><td>复制选中家具</td></tr>
    <tr><td>G / H</td><td>网格吸附档 / 网格显隐</td></tr>
    <tr><td>PageUp / PageDown</td><td>切换 1F / 2F</td></tr>
    <tr><td>R</td><td>软装态旋转选中家具</td></tr>
    <tr><td>Q / E</td><td>左右旋转视角（每次 15°）</td></tr>
    <tr><td>I</td><td>滴管取家具</td></tr>
    <tr><td>Delete / Backspace</td><td>删除选中家具</td></tr>
    <tr><td>0~8（建造态）</td><td>切换建造工具</td></tr>
  </table>
</div>
<div class="help-page" data-hp="about">
  <h3>一间屋 · One Room</h3>
  一个用 Three.js 制作、打包成桌面应用的生活沙盘小游戏。
  <h3>版本</h3>
  <div id="aboutVer">v1.0.0</div>
  <h3>存档说明</h3>
  进度自动保存在本机，并额外写两份磁盘镜像防止本地存储被清空。可在「设置 → 存档管理」中导出 / 导入存档文件，换机器也能接着住。
  <h3>技术</h3>
  Three.js r128 · Electron 28 · 单文件 HTML · 本地 AI 文件桥接。
  <div class="help-foot"><span>做得开心，住得舒心 🏠</span><button onclick="toggleHelp(false)">知道了</button></div>
</div>
</div></div>
<!-- 成就与统计独立窗口 -->
<div id="achView"><div class="ach-wrap">
<h2>🏅 成就与统计</h2>
<div class="asub" id="achCount">— 已解锁</div>
<div class="ach-grid" id="achGrid"></div>
<div class="set-sec" style="margin-top:6px">▤ 这一屋子的日子</div>
<div id="achStats"></div>
<div class="ach-foot"><button onclick="toggleAch(false)">关闭</button></div>
</div></div>
<div id="panel">
<div class="brand">
<button class="drawer-close" onclick="togglePanel(false)" title="关闭">×</button>
<h1><span class="dot"></span>🏠 一间屋</h1>
<div class="sub">陪小人儿过日子 · 它会自己吃饭、喝水、睡觉、看书</div>
</div>

<div class="grp card"><div class="lbl"><span class="ico">◈</span>生存状态 <span class="hint">点卡片=派它去补</span></div><div class="stats">
<div class="stat" id="st-hunger" onclick="dispatchNeed('hunger')" title="点一下：走食物链填饱肚子"><span class="go">▸</span><div class="ic">🍚</div><div class="v" id="s-hunger">80</div><div class="k">饱食</div><div class="bar" id="bar-hunger"></div></div>
<div class="stat" id="st-thirst" onclick="dispatchNeed('thirst')" title="点一下：去水槽喝水"><span class="go">▸</span><div class="ic">🥤</div><div class="v" id="s-thirst">80</div><div class="k">水分</div><div class="bar" id="bar-thirst"></div></div>
<div class="stat" id="st-energy" onclick="dispatchNeed('energy')" title="点一下：去床/沙发休息"><span class="go">▸</span><div class="ic">⚡</div><div class="v" id="s-energy">80</div><div class="k">精力</div><div class="bar" id="bar-energy"></div></div>
<div class="stat" id="st-mood" onclick="dispatchNeed('mood')" title="点一下：去看书放松"><span class="go">▸</span><div class="ic">♥</div><div class="v" id="s-mood">80</div><div class="k">心情</div><div class="bar" id="bar-mood"></div></div>
<div class="stat" id="st-hygiene" onclick="dispatchNeed('hygiene')" title="点一下：去洗手台清洁"><span class="go">▸</span><div class="ic">✿</div><div class="v" id="s-hygiene">80</div><div class="k">清洁</div><div class="bar" id="bar-hygiene"></div></div>
</div>
<div class="lbl" style="margin-top:11px"><span class="ico">▣</span>背包 <span class="hint" id="bagcount">0/5</span></div><div id="bag"></div>
<div class="actline" id="actline">角色正在 <span class="on">待机</span> …</div>
</div>

<div class="grp card"><div class="lbl"><span class="ico">◉</span>今天过得怎么样 <span class="hint" id="modeTag">自主 (AI)</span></div>
<div class="autoinfo" id="autoinfo">第 1/11 步 · <b>清晨</b> · 下一步：冰箱</div>
<div class="lbl" style="margin-top:11px"><span class="ico">🏅</span>成就徽章</div>
<div id="achbar" title="灰暗=未解锁，发光=已解锁"></div>
</div>

<div class="grp card"><div class="lbl"><span class="ico">✦</span>陪伴设定 <span class="hint" id="compTag">自由生活</span></div>
<div class="set-row" style="font-size:11px;line-height:1.7">
性格：<span id="personaNow">温柔</span> · 心情：<span id="moodNow">平静</span><br>
<span id="personaDesc" style="color:#9c8567">安静黏人，喜欢待在熟悉的地方</span>
</div>
<div class="set-btns" style="flex-wrap:wrap;gap:6px;margin-top:8px">
<button onclick="cyclePersona()" title="切换预设性格">换个性格</button>
<button onclick="accompany()" title="陪它说说话">💛 陪它一会</button>
</div>
<div class="set-btns" style="flex-wrap:wrap;gap:6px;margin-top:6px">
<button onclick="setPlayMode('free')" id="pmFree">自由生活</button>
<button onclick="setPlayMode('schedule')" id="pmSched">旧日程</button>
</div>
<div class="set-row" style="font-size:10px;color:#a08a6d;margin-top:8px" id="memModeRow">日记：存本机</div>
</div>

</div></div>
<!-- 开始菜单：桌面版首启遮罩，进入后隐藏（浏览器版自动跳过，方便调试） -->
<div id="startScreen">
<div class="ss-card">
<div class="ss-logo">🏠</div>
<h1 class="ss-title">一间屋</h1>
<div class="ss-sub">陪小人儿过日子</div>
<div class="ss-save" id="ssSaveInfo"></div>
<button class="ss-btn primary" onclick="startGame('continue')">▸ 进入这间屋</button>
<button class="ss-btn" onclick="startGame('new')">✦ 新的一天</button>
<button class="ss-btn" onclick="toggleHelp()">❓ 操作指南</button>
<div class="ss-meta">Three.js · Electron · v1.0.0</div>
</div>
</div>
<div id="diaryView"><div class="diary-wrap">
<div class="diary-head"><h2 id="diaryTitle">Day 1 · 一间屋日记</h2><button onclick="hideDiary()">关闭 ×</button></div>
<div id="diaryList"></div>
</div></div>
<script>__THREE__</script>
<script>__GLTF__</script>
<script>
var SHEET_SRC='__SHEET__', FURN=__FURN__, GLB_DATA=__GLBS__, LIB_FURN=__LIB__, BASE_LIB=__BASELIB__;
var OUT_IMG=__OUTIMG__;   // 外出场景插画 {cafe,movie}
var stage=document.getElementById('stage');
var scene=new THREE.Scene();scene.background=new THREE.Color(0xefe3c9);
var W=stage.clientWidth||960,H=stage.clientHeight||540;
// 性能：高 DPI 屏限制像素比上限，避免 4K/Retina 上按 4 倍像素渲染拖慢帧率
var _dpr=Math.min(devicePixelRatio||1,1.5);
var renderer=new THREE.WebGLRenderer({antialias:_dpr<1.5});
renderer.setPixelRatio(_dpr);renderer.setSize(W,H);stage.appendChild(renderer.domElement);
// 阴影：普通 PCF + 按需更新（静止时冻结阴影贴图，场景变化时才重算）
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;
var shadowDirty=true;                       // 首帧必渲染阴影
function markShadowDirty(){shadowDirty=true;renderer.shadowMap.needsUpdate=true;}

function flatMat(c,opt){return new THREE.MeshBasicMaterial(Object.assign({color:c},opt||{}));}
var WOOD=0xc99a61, WOOD_LINE=0xba8b53, WALL=0xfbf8f2, TRIM=0xc1965f, WAINSCOT=0xb08a5e;
var ROOM_FLOOR={kitchen:0xe9dbc2,bathroom:0xd3e3e9,living:0xc99a61,bedroom:0xdcbd8e,balcony:0xeaddc5};
var ROOM_LABEL={kitchen:'厨房',bathroom:'卫生间',living:'客厅',bedroom:'卧室',balcony:'户外'};
var room=new THREE.Group();scene.add(room);
var SHELL=new THREE.Group();room.add(SHELL);   // 建筑层独立分组：重建时只清这里，不碰家具/角色
function addBox(w,h,d,c,x,y,z,opt){var m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),flatMat(c,opt));m.position.set(x,y,z);m.receiveShadow=true;room.add(m);return m;}

// ============ 硬装配置（可存档 / 可编辑）============
// 材质种类：plain 纯色 / wood 木纹 / tile 瓷砖 / carpet 地毯 / cement 水泥 / wallpaper 壁纸 / panel 木饰面 / marble 大理石 / image 自定义图片
var MAT_KINDS={plain:'纯色',wood:'木纹',tile:'瓷砖',carpet:'地毯',cement:'水泥',wallpaper:'壁纸',panel:'木饰面',marble:'大理石',image:'自定义图片'};
var _patCache={}, _imgCache={};
function patternTex(kind){
  if(_patCache[kind])return _patCache[kind];
  var cv=document.createElement('canvas');cv.width=cv.height=256;var x=cv.getContext('2d');
  x.fillStyle='#ffffff';x.fillRect(0,0,256,256);
  var i,px,y,g;
  if(kind==='wood'){
    for(i=0;i<110;i++){x.strokeStyle=(i%3)?'rgba(120,90,50,.11)':'rgba(90,60,30,.17)';
      x.globalAlpha=0.35+((i*37)%60)/100;x.lineWidth=0.3+(i%4)*0.35;
      y=(i*67)%256;x.beginPath();x.moveTo(0,y);
      for(px=0;px<=256;px+=16)x.lineTo(px,y+Math.sin(px*0.035+i*1.7)*2.2);
      x.stroke();}
  }else if(kind==='tile'){
    x.strokeStyle='rgba(80,80,80,.30)';x.lineWidth=3;
    for(g=0;g<=256;g+=64){x.beginPath();x.moveTo(g,0);x.lineTo(g,256);x.stroke();x.beginPath();x.moveTo(0,g);x.lineTo(256,g);x.stroke();}
    x.fillStyle='rgba(255,255,255,.38)';for(y=0;y<4;y++)for(px=0;px<4;px++)x.fillRect(px*64+4,y*64+4,56,56);
  }else if(kind==='carpet'){
    for(i=0;i<6000;i++){x.fillStyle=(i%2)?'rgba(0,0,0,.06)':'rgba(255,255,255,.07)';x.fillRect((i*97)%256,(i*53)%256,1.5,2.5);}
  }else if(kind==='cement'){
    for(i=0;i<4200;i++){x.fillStyle=(i%3)?'rgba(0,0,0,.05)':'rgba(255,255,255,.06)';x.fillRect((i*131)%256,(i*73)%256,2,2);}
  }else if(kind==='wallpaper'){
    x.strokeStyle='rgba(120,100,80,.11)';x.lineWidth=2;
    for(g=0;g<256;g+=32){x.beginPath();x.moveTo(g,0);x.lineTo(g,256);x.stroke();}
    x.fillStyle='rgba(140,110,80,.09)';for(y=16;y<256;y+=64)for(px=16;px<256;px+=64){x.beginPath();x.arc(px,y,4,0,6.28);x.fill();}
  }else if(kind==='panel'){
    x.fillStyle='rgba(0,0,0,.07)';for(g=0;g<256;g+=32)x.fillRect(g,0,2,256);
    x.fillStyle='rgba(255,255,255,.11)';for(g=0;g<256;g+=32)x.fillRect(g+3,0,1,256);
  }else if(kind==='marble'){
    for(i=0;i<26;i++){x.strokeStyle='rgba(120,120,130,.11)';x.lineWidth=0.5+(i%3)*0.5;x.beginPath();
      y=(i*47)%256;x.moveTo(0,y);for(px=0;px<=256;px+=12)x.lineTo(px,y+Math.sin(px*0.04+i)*8);x.stroke();}
  }
  x.globalAlpha=1;
  var t=new THREE.CanvasTexture(cv);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(2,2);
  _patCache[kind]=t;return t;
}
function imageTex(url){
  if(_imgCache[url])return _imgCache[url];
  var t=new THREE.TextureLoader().load(url);
  if(THREE.sRGBEncoding!==undefined)t.encoding=THREE.sRGBEncoding;
  t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(2,2);
  _imgCache[url]=t;return t;
}
function surfMat(cfg,isFloor){
  var img=(cfg&&cfg.kind==='image'&&cfg.img)?true:false;
  var col=(cfg&&typeof cfg.color==='number')?cfg.color:0xcccccc;
  var base=isImgBase(img,isFloor);
  var m=new THREE.MeshLambertMaterial({color:new THREE.Color(col).multiplyScalar(base)});
  if(img)m.map=imageTex(cfg.img);
  else if(cfg&&cfg.kind&&cfg.kind!=='plain')m.map=patternTex(cfg.kind);
  m.userData.tintable=true;return m;
}
function isImgBase(img,isFloor){return img?(isFloor?0.72:0.82):(isFloor?0.68:1);}
function defaultShell(){
  var H=2.0;
  return {
    floors:{kitchen:{kind:'tile',color:0xe9dbc2,img:null},bathroom:{kind:'tile',color:0xd3e3e9,img:null},
            living:{kind:'wood',color:0xc99a61,img:null},bedroom:{kind:'wood',color:0xdcbd8e,img:null},
            balcony:{kind:'wood',color:0xeaddc5,img:null}},
    wall:{kind:'plain',color:0xfbf8f2,img:null},
    wainscot:0xb08a5e, trim:0xc1965f,
    walls:[
      // 北墙中间留 1 格门洞（两侧各一段），一楼一进门就有门
      {x:-3.5,z:-3.08,w:5,d:0.16,h:H,k:'outer'},
      {x:3.5,z:-3.08,w:5,d:0.16,h:H,k:'outer'},
      {x:-6.08,z:0,w:0.16,d:6,h:H,k:'outer'},
      {x:6.08,z:0,w:0.16,d:6,h:H,k:'outer'},
      {x:-2,z:-2.5,w:0.12,d:1,h:H,k:'inner'},
      {x:-2,z:-0.5,w:0.12,d:1,h:H,k:'inner'},
      {x:-2,z:0.5,w:0.12,d:1,h:H,k:'inner'},
      {x:-2,z:2.5,w:0.12,d:1,h:H,k:'inner'},
      {x:2,z:-2.5,w:0.12,d:1,h:H,k:'inner'},
      {x:2,z:-0.5,w:0.12,d:1,h:H,k:'inner'},
      {x:2,z:0.5,w:0.12,d:1,h:H,k:'inner'},
      {x:2,z:2.5,w:0.12,d:1,h:H,k:'inner'},
      {x:-4,z:0.02,w:4,d:0.12,h:H,k:'inner'},
      {x:4,z:0.02,w:4,d:0.12,h:H,k:'inner'}
    ],
    stairs:[], upperOn:false, upper:null, levelH:H,
    floorCells:{}, upperFloorCells:{}, upperCellsOff:{}, upperWalls:[],
    openings:[{x:0,z:-3.08,w:1,d:0.16,h:H,floor:0,win:false}]
  };
}
var SHELL_CFG=defaultShell();

// ===== 楼梯 / 二楼几何（配置驱动）=====
var UPPER=new THREE.Group();    // 二楼内容：一楼视角整体隐藏（楼板、墙、灯）
var STAIRWAY=new THREE.Group(); // 楼梯独立分组：一楼也要看得见上楼路径
var upperPlates=[];             // 二楼楼板/柱子，切换楼层时统一实体化
room.add(UPPER);room.add(STAIRWAY);
// 预设二楼地板拆成逐格，才能被「拆除」逐格删掉；上色格子仍可覆盖它
// 楼梯行连廊：x 方向楼梯所在行铺一条窄连廊，把被挑空隔开的左右两半连通（否则上了二楼哪边都走不到）
function upperCorridorCell(gx,gz){
  return (SHELL_CFG.stairs||[]).some(function(st){
    return st.dir!=='z'&&st.gz===gz&&gx>=2&&gx<=9;
  });
}
function upperDefaultCfg(gx,gz){
  var u=SHELL_CFG.upper||{};
  if(upperCorridorCell(gx,gz))return u.corridor||{kind:'wood',color:0xd8b98a};
  if(gx>=0&&gx<=3&&gz>=0&&gz<=2)return u.bedA||{kind:'wood',color:0xdcc19a};
  if(gx>=0&&gx<=3&&gz>=3&&gz<=5)return u.bathA||{kind:'tile',color:0xd3e3e9};
  if(gx>=8&&gx<=11&&gz>=0&&gz<=2)return u.bedB||{kind:'wood',color:0xdcbd8e};
  if(gx>=8&&gx<=11&&gz>=3&&gz<=5)return u.balA||{kind:'wood',color:0xeaddc5};
  return null;
}
// 楼梯口格（含沿方向的相邻格）：不铺楼板，但作为上下楼落脚点可站立
function stairHoleCell(gx,gz){
  return (SHELL_CFG.stairs||[]).some(function(st){
    if(st.dir==='z')return st.gx===gx&&(st.gz===gz||st.gz+1===gz);
    return st.gz===gz&&(st.gx===gx||st.gx+1===gx);
  });
}
function upperCellPresent(gx,gz){
  var k=gx+','+gz;
  if((SHELL_CFG.upperCellsOff||{})[k])return false;
  if(stairHoleCell(gx,gz))return false;   // 楼梯口没有楼板（但寻路时视为可站立，见 buildBlocked）
  var custom=SHELL_CFG.upperFloorCells&&SHELL_CFG.upperFloorCells[k];
  return !!custom||!!upperDefaultCfg(gx,gz);
}
function buildUpper(){
  if(UPPER.parent)room.remove(UPPER);
  while(STAIRWAY.children.length)STAIRWAY.remove(STAIRWAY.children[0]);
  UPPER=new THREE.Group();room.add(UPPER);upperPlates.length=0;
  for(var fi=fadeWalls.length-1;fi>=0;fi--)if(fadeWalls[fi].floor===1)fadeWalls.splice(fi,1);
  for(var di=doorLeaves.length-1;di>=0;di--)if(doorLeaves[di].floor===1)doorLeaves.splice(di,1);
  if(!SHELL_CFG.upperOn)return;
  var H=SHELL_CFG.levelH||2.0, _uf=SHELL_CFG.upperFloorCells||{}, _off=SHELL_CFG.upperCellsOff||{}, cellHas={};
  // 楼梯口：楼梯所在格及沿方向的相邻格不铺二楼地板，避免楼板盖住楼梯上半段、挡住上楼
  var stairHole={};
  (SHELL_CFG.stairs||[]).forEach(function(st){
    stairHole[st.gx+','+st.gz]=true;
    if(st.dir==='z')stairHole[st.gx+','+(st.gz+1)]=true;
    else stairHole[(st.gx+1)+','+st.gz]=true;
  });
  // 二楼地板：逐格生成，删掉的格子不再出现；中间 x=4..7 保持挑空
  for(var gx=0;gx<12;gx++)for(var gz=0;gz<6;gz++){
    var k=gx+','+gz;
    if(_off[k])continue;
    if(stairHole[k])continue;
    var cfg=_uf[k]||upperDefaultCfg(gx,gz);
    if(!cfg)continue;
    cellHas[k]=true;
    var mt=meshSurf(cfg,true);mt.transparent=true;mt.opacity=0.32;
    var m=new THREE.Mesh(new THREE.BoxGeometry(1,0.12,1),mt);
    m.position.set(gx-5.5,H+0.06,gz-2.5);m.receiveShadow=true;UPPER.add(m);upperPlates.push(m);
  }
  // 支撑柱：只在该角楼板还在时生成，拆掉角格柱子也一起消失
  [[0,0,3,2],[0,3,3,5],[8,0,11,2],[8,3,11,5]].forEach(function(z){
    [[z[0],z[1]],[z[0],z[3]],[z[2],z[1]],[z[2],z[3]]].forEach(function(p){
      var x=p[0],z2=p[1];if(!cellHas[x+','+z2])return;
      var pillarMat=new THREE.MeshLambertMaterial({color:new THREE.Color(SHELL_CFG.trim||0xc1965f).multiplyScalar(0.92)});
      var pl=new THREE.Mesh(new THREE.BoxGeometry(0.12,H,0.12),pillarMat);
      pl.position.set((x-5.5)+(x===z[0]?-0.38:0.38),H/2,(z2-2.5)+(z2===z[1]?-0.38:0.38));
      UPPER.add(pl);upperPlates.push(pl);
    });
  });
  // 栏杆：已移除自动生成（用户不需要，避免一楼隔墙上方凭空出现栏杆）
  // 二楼墙（独立于一楼墙段，建造模式在 2F 画的墙存这里）
  // 二楼墙：实体墙按墙线几何融合成一体；栅栏因 y 基高特殊，保留原逐段绘制
  var _uFence=(SHELL_CFG.upperWalls||[]).filter(function(s){return s.wt==='fence';});
  var _uSolid=(SHELL_CFG.upperWalls||[]).filter(function(s){return s.wt!=='fence';});
  buildFusedWalls(_uSolid,1,UPPER,H);
  _uFence.forEach(function(seg){
    var wh=seg.h||H,items=[];
    var fm=new THREE.MeshLambertMaterial({color:new THREE.Color(0x9c7442)});
    function fbox(w,h,d,x,y,z){var b=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),fm);b.position.set(x,y,z);b.castShadow=true;UPPER.add(b);items.push(b);}
    drawFence(seg,H,wh,fbox);   // 统一收口绘制，横杆不穿楼板
    regFadeWall(seg.x,seg.z,items,seg.k,1);
  });
  // 二楼门 / 窗：同样真正建模
  (SHELL_CFG.openings||[]).forEach(function(op){
    if(op.floor!==1)return;
    buildDoorWindow(op,UPPER,op.h||H,H);
  });
  // 楼梯：单独渲染，一楼视角也保留可走的上楼路径；清空二楼时 stairs 会被一并清掉
  // 贴合修正：楼梯正好填满楼梯口两格(-0.5..+1.5)，最高一级顶面 = 二楼地板顶面 H+0.12，不再留缝
  (SHELL_CFG.stairs||[]).forEach(function(st){
    var steps=10, run=0.2;                               // 10 级 × 0.2 = 2.0，正好两格楼梯口
    var deckTop=H+0.12;                                  // 二楼地板上表面（地板盒高 0.12，中心 H+0.06）
    var rise=deckTop/steps;                              // 让最高一级顶面恰好落在地板上表面，衔接无缝
    var x0=st.gx-5.5, z0=st.gz-2.5, alongX=(st.dir!=='z');
    for(var i=0;i<steps;i++){
      var step=new THREE.Mesh(new THREE.BoxGeometry(alongX?run:0.9,rise,alongX?0.9:run),
        new THREE.MeshLambertMaterial({color:new THREE.Color(0xcaa06a).multiplyScalar(0.9)}));
      // 从楼梯口近端 -0.5 起步，沿方向爬升到远端 +1.5，正好接住连廊楼板
      var off=-0.5+(i+0.5)*run;
      step.position.set(x0+(alongX?off:0),rise*(i+0.5),z0+(alongX?0:off));
      step.receiveShadow=true;step.castShadow=true;STAIRWAY.add(step);
    }
    var pl=new THREE.PointLight(0xffd08a,0.25,4,2);pl.position.set(x0,deckTop+1,z0);STAIRWAY.add(pl);
  });
  refreshTintSafe();
}
// 二楼/楼梯用的材质（独立于地面 surfMat，避免复用时 base 不一致）
function meshSurf(cfg,isFloor){
  var img=(cfg&&cfg.kind==='image'&&cfg.img)?true:false;
  var col=(cfg&&typeof cfg.color==='number')?cfg.color:0xcccccc;
  var base=img?(isFloor?0.72:0.82):(isFloor?0.68:1);
  var m=new THREE.MeshLambertMaterial({color:new THREE.Color(col).multiplyScalar(base)});
  if(img)m.map=imageTex(cfg.img);
  else if(cfg&&cfg.kind&&cfg.kind!=='plain')m.map=patternTex(cfg.kind);
  m.userData.tintable=true;return m;
}
function refreshTintSafe(){if(typeof tintMats!=='undefined'&&typeof refreshTint==='function')refreshTint();}

// 墙段 → 淡出注册（靠近镜头的墙半透，室内隔断常驻半透）
var fadeWalls=[];
function regFadeWall(px,pz,items,kind,floor){fadeWalls.push({px:px,pz:pz,items:items,cur:1,kind:kind||'outer',floor:floor||0});}
function updateFadeWalls(){
  var a=az*Math.PI/180, cx=Math.sin(a), cz=Math.cos(a);
  var editAll=!!editing;
  // 当前查看楼层：二楼视角 / 二楼建造 = 1，否则 0
  // 建造态只看编辑楼层 bmFloor，常态只看视角楼层 viewFloor；两者不再用 || 混算
  // （混算会在一楼建造却残留 viewFloor=1 时把一楼墙全实体、二楼全屏蔽）
  var floor2=(typeof building!=='undefined'&&building)?(bmFloor===1):
             ((typeof viewFloor!=='undefined')&&viewFloor===1);
  for(var i=0;i<fadeWalls.length;i++){
    var fw=fadeWalls[i];
    var proj=(fw.px-camTarget.x)*cx+(fw.pz-camTarget.z)*cz;
    var target;
    var thisFloor2=!!fw.floor;
    if(thisFloor2!==floor2){
      // 非当前楼层的墙：一楼建造时二楼整组已隐藏；二楼视角下一楼墙仍按常规半屏蔽，不再强制全实体
      if(!floor2)target=(fw.kind==='inner')?0.28:((proj>0)?0.10:1);
      else target=1;
    }
    else if(fw.kind==='inner'){
      // 内墙（含用户新建的墙）：常态下背向镜头的墙实体、只有挡住室内视线的近侧墙半透，
      // 不再"永远半透明"。仅软装选中家具编辑时才整体淡出方便点选。
      if(editAll)target=0.10;
      else target=(proj>0.2)?0.12:1;
    }
    else target=editAll?0.10:((proj>0)?0.10:1);
    fw.cur+=(target-fw.cur)*0.16;
    var tr=fw.cur<0.99;
    for(var j=0;j<fw.items.length;j++){
      var m=fw.items[j].material;if(!m)continue;
      if(m.transparent!==tr){m.transparent=tr;m.needsUpdate=true;}
      m.opacity=fw.cur;m.depthWrite=!tr;
    }
  }
}
// ===== 门 / 窗 建模（图片级还原）=====
// 门扇动画注册表：每个门一扇可绕铰链旋转的门板，人物靠近自动开、离开自动关
var doorLeaves=[];   // {group, baseY, hx,hz(铰链世界坐标), open, ang, horiz, floor}
// 修复畸形门洞：某些情况下门洞主轴宽度被算成 0，导致门扇宽度为负、只剩门框。
// 这里把过窄的门洞补成合法宽度（至少 0.9），并纠正 0 厚度，保证门扇/窗玻璃正常生成。
function sanitizeOpenings(cfg){
  var arr=cfg.openings||[];var fixed=0;
  for(var i=0;i<arr.length;i++){
    var op=arr[i];
    var horiz=(op.w||0)>=(op.d||0);
    var span=horiz?op.w:op.d, th=horiz?op.d:op.w;
    // 主轴宽度过小：门/窗都至少给 0.9 格
    if(!isFinite(span)||span<0.9){
      var ns=0.9;
      if(horiz)op.w=ns;else op.d=ns;
      fixed++;
    }
    // 厚度 0 或过小：补成 0.14（标准墙厚）
    if(!isFinite(th)||th<0.08){
      if(horiz)op.d=0.14;else op.w=0.14;
      fixed++;
    }
    if(!isFinite(op.x))op.x=0;
    if(!isFinite(op.z))op.z=0;
    if(!isFinite(op.h)||op.h<0.5)op.h=cfg.levelH||2.0;
  }
  if(fixed)cfg.openings=arr;
  return fixed;
}
function buildDoorWindow(op,parent,H,baseY){
  var ox=op.x,oz=op.z;
  // 防御：主轴宽度至少 0.9，保证门扇宽度 (span-0.16) 恒为正；厚度维度固定 0.16
  // 畸形存档（门洞宽度被算成 0）此前会让门扇几何体宽度为负 → 只剩门框。
  var ow=(op.w>=op.d?Math.max(0.9,op.w||0):0.16), od=(op.w>=op.d?0.16:Math.max(0.9,op.d||0));
  var horiz=ow>=od, oh=op.h||1.6;
  var trim=SHELL_CFG.trim||0xc1965f;
  var frameMat=new THREE.MeshLambertMaterial({color:trim});
  var leafMat=new THREE.MeshLambertMaterial({color:new THREE.Color(0xb98a5a)});
  var g=new THREE.Group();parent.add(g);
  function box(w,h,d,m,x,y,z){var b=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m);b.position.set(x,y,z);b.castShadow=true;g.add(b);return b;}
  if(op.win){
    // 窗：外框 + 内玻璃 + 十字窗棂
    var fw=horiz?ow:od, dep=0.10;
    var glass=new THREE.MeshLambertMaterial({color:0x9fd8ea,transparent:true,opacity:0.42,depthWrite:false});
    if(horiz){
      box(ow,0.10,dep,frameMat,ox,baseY+0.10,oz);
      box(ow,0.10,dep,frameMat,ox,baseY+oh-0.10,oz);
      box(0.10,oh,dep,frameMat,ox-ow/2+0.05,baseY+oh/2,oz);
      box(0.10,oh,dep,frameMat,ox+ow/2-0.05,baseY+oh/2,oz);
      box(ow-0.16,oh-0.16,0.05,glass,ox,baseY+oh/2,oz);
      box(0.06,oh-0.16,0.07,frameMat,ox,baseY+oh/2,oz);
      box(ow-0.16,0.06,0.07,frameMat,ox,baseY+oh/2,oz);
    }else{
      box(dep,0.10,od,frameMat,ox,baseY+0.10,oz);
      box(dep,0.10,od,frameMat,ox,baseY+oh-0.10,oz);
      box(dep,oh,0.10,frameMat,ox,baseY+oh/2,oz-od/2+0.05);
      box(dep,oh,0.10,frameMat,ox,baseY+oh/2,oz+od/2-0.05);
      box(0.05,oh-0.16,od-0.16,glass,ox,baseY+oh/2,oz);
      box(0.07,oh-0.16,0.06,frameMat,ox,baseY+oh/2,oz);
      box(0.07,0.06,od-0.16,frameMat,ox,baseY+oh/2,oz);
    }
    return;
  }
  // 门：左右门柱 + 门楣 + 可旋转门扇（绕一侧铰链）
  var hingeX=horiz?(ox-ow/2+0.06):ox;
  var hingeZ=horiz?oz:(oz-od/2+0.06);
  if(horiz){
    box(0.12,oh,0.20,frameMat,ox-ow/2+0.06,baseY+oh/2,oz);
    box(0.12,oh,0.20,frameMat,ox+ow/2-0.06,baseY+oh/2,oz);
    box(ow,0.14,0.20,frameMat,ox,baseY+oh-0.07,oz);
  }else{
    box(0.20,oh,0.12,frameMat,ox,baseY+oh/2,oz-od/2+0.06);
    box(0.20,oh,0.12,frameMat,ox,baseY+oh/2,oz+od/2-0.06);
    box(0.20,0.14,od,frameMat,ox,baseY+oh-0.07,oz);
  }
  var leafW=(horiz?ow:od)-0.16, leafH=oh-0.20;
  var pivot=new THREE.Group();
  pivot.position.set(hingeX,baseY,hingeZ);parent.add(pivot);
  var leaf=new THREE.Mesh(new THREE.BoxGeometry(horiz?leafW:0.05,leafH,horiz?0.05:leafW),leafMat);
  if(horiz)leaf.position.set(leafW/2,leafH/2+0.06,0);
  else leaf.position.set(0,leafH/2+0.06,leafW/2);
  leaf.castShadow=true;pivot.add(leaf);
  // 门把手
  var knob=new THREE.Mesh(new THREE.SphereGeometry(0.045,8,6),new THREE.MeshLambertMaterial({color:0xe8c873}));
  if(horiz)knob.position.set(leafW-0.10,leafH/2+0.06,0.05);
  else knob.position.set(0.05,leafH/2+0.06,leafW-0.10);
  pivot.add(knob);
  doorLeaves.push({pivot:pivot,ox:ox,oz:oz,horiz:horiz,ang:0,floor:op.floor||0});
}
var doorAnimating=false;   // 本帧是否有门扇在开合动画中（用于阴影按需更新，静止不重算）
function updateDoors(){
  doorAnimating=false;
  for(var i=0;i<doorLeaves.length;i++){
    var d=doorLeaves[i];
    // 大肥鱼外出时屋里没人：门全部关上，不因"隐藏人物残留的位置"还开着
    var near=!(typeof outingAway==='function'&&outingAway())&&
             (typeof curFloor!=='undefined'&&curFloor===d.floor)&&
             Math.hypot(spr.position.x-d.ox,spr.position.z-d.oz)<1.15;
    var target=near?(d.horiz?-1.35:1.35):0;
    // 静止时直接吸附到目标角，不再每帧产生亚像素抖动；只有真正接近过程才标记动画中
    if(Math.abs(target-d.ang)<0.004){
      if(d.ang!==target){d.ang=target;d.pivot.rotation.y=d.ang;}
    }else{
      d.ang+=(target-d.ang)*0.14;
      d.pivot.rotation.y=d.ang;
      doorAnimating=true;
    }
  }
}

// 墙/半墙/栅栏渲染前按门窗洞切开：避免已有栅栏横穿门洞、窗洞（旧存档也会自动修好）
// 统一栅栏绘制：横杆内缩到两端立柱之间（端点收口，杜绝悬空穿楼板），
// 竖条等距分布且两端各有一根，高度正好连接上下横杆。baseY 为该层地板顶面高度。
// addBoxFn(w,h,d,x,y,z) 由调用方提供（一楼加到 SHELL、二楼加到 UPPER）。
function drawFence(seg,baseY,wh,addBoxFn){
  var horiz=seg.w>=seg.d, span=horiz?seg.w:seg.d, thick=horiz?(seg.d||0.14):(seg.w||0.14);
  var railH=0.10, postW=0.09;
  var yLo=baseY+0.12, yHi=baseY+wh-0.06;          // 下/上横杆中心高度
  var n=Math.max(1,Math.round(span/0.5));          // 立柱间距约 0.5（半格），疏密适中
  var lo=(horiz?seg.x:seg.z)-span/2, hi=lo+span;
  var inset=postW/2;                               // 横杆两端内缩到首末立柱中心
  var railLen=Math.max(0.1,span-postW);
  if(horiz){
    addBoxFn(railLen,railH,thick,seg.x,yLo,seg.z);
    addBoxFn(railLen,railH,thick,seg.x,yHi,seg.z);
    for(var i=0;i<=n;i++){
      var px=lo+span*i/n;
      addBoxFn(postW,Math.max(0.12,yHi-yLo),thick,px,(yLo+yHi)/2,seg.z);
    }
  }else{
    addBoxFn(thick,railH,railLen,seg.x,yLo,seg.z);
    addBoxFn(thick,railH,railLen,seg.x,yHi,seg.z);
    for(var j=0;j<=n;j++){
      var pz=lo+span*j/n;
      addBoxFn(thick,Math.max(0.12,yHi-yLo),postW,seg.x,(yLo+yHi)/2,pz);
    }
  }
}
// 渲染前合并：同一条墙线上、端点相接（缝隙 < 0.22）、同类型同类别同高的墙段合为一段，
// 消除相邻段各自描边造成的竖直接缝。只用于显示，不改 SHELL_CFG 原始数据（点选/拆除/存档照旧）。
// 门窗开口仍由 wallPiecesForOpenings 切出，开口两侧保留端头，属于真实分段。
function mergeWallSegs(arr){
  var out=[],EPS=0.22;
  (arr||[]).forEach(function(s){
    var horiz=(s.w>=s.d),line=horiz?s.z:s.x,thick=horiz?s.d:s.w;
    var a0=horiz?(s.x-s.w/2):(s.z-s.d/2),a1=horiz?(s.x+s.w/2):(s.z+s.d/2),hit=null;
    for(var i=0;i<out.length;i++){
      var o=out[i];
      if((o.w>=o.d)!==horiz)continue;
      if(Math.abs((horiz?o.z:o.x)-line)>EPS)continue;
      if(Math.abs((horiz?o.d:o.w)-thick)>0.10)continue;
      if((o.wt||'full')!==(s.wt||'full'))continue;
      if((o.k||'inner')!==(s.k||'inner'))continue;
      if(Math.abs((o.h||2)-(s.h||2))>0.05)continue;
      var o0=horiz?(o.x-o.w/2):(o.z-o.d/2),o1=horiz?(o.x+o.w/2):(o.z+o.d/2);
      if(Math.max(o0,a0)-Math.min(o1,a1)<=EPS){hit=o;break;}
    }
    if(!hit){out.push({x:s.x,z:s.z,w:s.w,d:s.d,h:s.h,k:s.k,wt:s.wt});return;}
    var h0=horiz?(hit.x-hit.w/2):(hit.z-hit.d/2),h1=horiz?(hit.x+hit.w/2):(hit.z+hit.d/2);
    var n0=Math.min(h0,a0),n1=Math.max(h1,a1),mid=(n0+n1)/2;
    if(horiz){hit.x=mid;hit.w=n1-n0;hit.z=(hit.z+line)/2;hit.d=(hit.d+thick)/2;}
    else{hit.z=mid;hit.d=n1-n0;hit.x=(hit.x+line)/2;hit.w=(hit.w+thick)/2;}
  });
  return out;
}
function wallPiecesForOpenings(seg,floor){
  var horiz=seg.w>=seg.d,line=horiz?seg.z:seg.x,pieces=[seg];
  (SHELL_CFG.openings||[]).forEach(function(op){
    if((op.floor||0)!==floor)return;
    if((op.w>=op.d)!==horiz)return;
    if(Math.abs((horiz?op.z:op.x)-line)>0.25)return;
    var oa=horiz?(op.x-op.w/2):(op.z-op.d/2),ob=horiz?(op.x+op.w/2):(op.z+op.d/2),next=[];
    pieces.forEach(function(p){
      var pa=horiz?(p.x-p.w/2):(p.z-p.d/2),pb=horiz?(p.x+p.w/2):(p.z+p.d/2);
      if(Math.min(pb,ob)-Math.max(pa,oa)<=0.05){next.push(p);return;}
      function piece(a0,a1){var q={x:p.x,z:p.z,w:p.w,d:p.d,h:p.h,k:p.k,wt:p.wt};
        if(horiz){q.x=(a0+a1)/2;q.w=a1-a0;}else{q.z=(a0+a1)/2;q.d=a1-a0;}return q;}
      if(pa<oa-0.05)next.push(piece(pa,oa));
      if(pb>ob+0.05)next.push(piece(ob,pb));
    });
    pieces=next;
  });
  return pieces;
}
// ===== 墙体几何融合：把同一墙线上相连/重叠的墙段真正合成一个几何体 =====
// 用户一格格搭出来的墙、以及被门窗切开的墙段，识别为同一墙线后融合成单一 mesh，
// 内部贴合端面不生成 —— 从几何层面"融为一体"，而非删描边的视觉伪装。
// 数据层 SHELL_CFG.walls 完全不动（点选/拆除/存档照旧）。
// boxes: [{a0,a1}] 沿长轴的区间；axis 长轴；y0/y1 高度；lo/hi 厚度方向范围
function fuseWallBoxes(boxes,axis,y0,y1,lo,hi){
  var pos=[],nor=[],uv=[],flip=(axis==='z');
  function pt(a,y,t){return axis==='x'?[a,y,t]:[t,y,a];}
  function quad(p0,p1,p2,p3,n){
    var vs=flip?[p0,p3,p2,p0,p2,p1]:[p0,p1,p2,p0,p2,p3];
    for(var i=0;i<6;i++){var v=vs[i];pos.push(v[0],v[1],v[2]);nor.push(n[0],n[1],n[2]);uv.push(v[0],v[1]);}
  }
  // 端点统计：同一坐标既有段左端又有段右端 => 内部贴合面，跳过不生成
  var em={};
  boxes.forEach(function(b){
    var k0=b.a0.toFixed(3),k1=b.a1.toFixed(3);
    if(!em[k0])em[k0]={L:0,R:0};
    if(!em[k1])em[k1]={L:0,R:0};
    em[k0].L++;em[k1].R++;
  });
  var nLo=axis==='x'?[0,0,-1]:[-1,0,0],nHi=axis==='x'?[0,0,1]:[1,0,0];
  var nA0=axis==='x'?[-1,0,0]:[0,0,-1],nA1=axis==='x'?[1,0,0]:[0,0,1];
  boxes.forEach(function(b){
    var a0=b.a0,a1=b.a1;
    // 顶面(+Y) / 底面(-Y)
    quad(pt(a0,y1,lo),pt(a0,y1,hi),pt(a1,y1,hi),pt(a1,y1,lo),[0,1,0]);
    quad(pt(a0,y0,lo),pt(a1,y0,lo),pt(a1,y0,hi),pt(a0,y0,hi),[0,-1,0]);
    // 厚度方向两面
    quad(pt(a0,y0,lo),pt(a0,y1,lo),pt(a1,y1,lo),pt(a1,y0,lo),nLo);
    quad(pt(a0,y0,hi),pt(a1,y0,hi),pt(a1,y1,hi),pt(a0,y1,hi),nHi);
    // 长轴两端面：只在真正外端/洞口边缘生成，内部贴合面跳过
    if(!(em[a0.toFixed(3)].L>0&&em[a0.toFixed(3)].R>0))
      quad(pt(a0,y0,lo),pt(a0,y0,hi),pt(a0,y1,hi),pt(a0,y1,lo),nA0);
    if(!(em[a1.toFixed(3)].L>0&&em[a1.toFixed(3)].R>0))
      quad(pt(a1,y0,hi),pt(a1,y0,lo),pt(a1,y1,lo),pt(a1,y1,hi),nA1);
  });
  var g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  return g;
}
// 按"墙线"分组：同方向、同共线坐标、同厚度、同类别、同类型、同高 → 一组。
// 用户一格格搭出来的相邻墙、被门洞分开的两段，都会归到同一墙线 → 融合成一个 mesh。
function groupWallLines(arr){
  var out=[],EPS=0.22;
  (arr||[]).forEach(function(s){
    var horiz=(s.w>=s.d),line=horiz?s.z:s.x,thick=horiz?s.d:s.w;
    var k=s.k||'inner',wt=s.wt||'full',h=s.h||2,hit=null;
    // 容差匹配：用户逐格搭出来的墙常有微小坐标偏差，不能靠精确 key 分组，
    // 否则同一墙线上差 0.05 的两段会被拆成两个 mesh，融合失效。
    for(var i=0;i<out.length;i++){
      var G=out[i];
      if(G.horiz!==horiz)continue;
      if(Math.abs(G.line-line)>EPS)continue;
      if(Math.abs(G.thick-thick)>0.10)continue;
      if(G.k!==k||G.wt!==wt)continue;
      if(Math.abs(G.h-h)>0.05)continue;
      hit=G;break;
    }
    if(!hit){hit={horiz:horiz,line:line,thick:thick,k:k,wt:wt,h:h,segs:[]};out.push(hit);}
    hit.segs.push(s);
  });
  return out;
}
// 一条墙线(G.groupWallLines 输出) → 融合成一个 mesh
function buildFusedWallLine(G,floor,parent,yBase){
  var horiz=G.horiz,axis=horiz?'x':'z';
  var line=G.line,thick=G.thick,H=G.h||2.0,wt=G.wt||'full';
  var y0=yBase||0,y1=y0+H,lo=line-thick/2,hi=line+thick/2;
  var items=[];
  if(wt==='fence'){ G.segs.forEach(function(s){buildWallMesh(s,items);}); return items; } // 栅栏结构特殊，保留原绘制
  // 每段先按门窗切开，再投影成区间；相邻/重叠区间(<=0.22)合并，门窗洞作为真实缺口保留
  var ivs=[];
  G.segs.forEach(function(s){
    wallPiecesForOpenings(s,floor).forEach(function(p){
      var a0=horiz?(p.x-p.w/2):(p.z-p.d/2),a1=horiz?(p.x+p.w/2):(p.z+p.d/2),hit=null;
      for(var i=0;i<ivs.length;i++)if(Math.max(ivs[i][0],a0)-Math.min(ivs[i][1],a1)<=0.22){hit=ivs[i];break;}
      if(hit){hit[0]=Math.min(hit[0],a0);hit[1]=Math.max(hit[1],a1);}
      else ivs.push([a0,a1]);
    });
  });
  var boxes=ivs.map(function(iv){return {a0:iv[0],a1:iv[1]};});
  if(!boxes.length)return items;
  var mat=yBase?meshSurf(SHELL_CFG.wall,false):surfMat(SHELL_CFG.wall,false);
  var body=new THREE.Mesh(fuseWallBoxes(boxes,axis,y0,y1,lo,hi),mat);
  body.castShadow=true;body.receiveShadow=true;parent.add(body);items.push(body);
  // 装饰条：相邻区间合并成连续 run，逐 run 生成一条长装饰（踢脚/腰线同样一体，不在拼接处断头）
  var runs=[];
  boxes.slice().sort(function(a,b){return a.a0-b.a0;}).forEach(function(b){
    var last=runs[runs.length-1];
    if(last&&b.a0-last.a1<=0.22)last.a1=Math.max(last.a1,b.a1);
    else runs.push({a0:b.a0,a1:b.a1});
  });
  var tc=SHELL_CFG.trim||0xc1965f,wc=SHELL_CFG.wainscot||0xb08a5e;
  function deco(c,w,h,d,cx,cy,cz){
    var m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),flatMat(c));
    m.position.set(cx,cy,cz);m.receiveShadow=true;parent.add(m);items.push(m);
  }
  runs.forEach(function(r){
    var mid=(r.a0+r.a1)/2,len=r.a1-r.a0;
    if(wt==='half'){
      if(horiz)deco(tc,len,0.07,thick+0.05,mid,y1,line);
      else deco(tc,thick+0.05,0.07,len,line,y1,mid);
      return;
    }
    if(yBase)return;   // 二楼墙不带一楼踢脚/腰线装饰，保持原样
    if(G.k==='outer'){
      if(horiz){
        deco(tc,len,0.09,0.09,mid,0.09,line+0.10);
        deco(tc,len,0.06,0.06,mid,H-0.08,line+0.10);
        deco(wc,len,0.52,0.05,mid,0.36,line+0.09);
      }else{
        deco(tc,0.09,0.09,len,line+0.10,0.09,mid);
        deco(wc,0.05,0.52,len,line+0.09,0.36,mid);
      }
    }else{
      if(horiz)deco(wc,len,0.52,0.06,mid,0.36,line);
      else deco(wc,0.06,0.52,len,line,0.36,mid);
    }
  });
  // 淡化代表点取整条墙线中心
  var cx=0,cz=0;G.segs.forEach(function(s){cx+=s.x;cz+=s.z;});cx/=G.segs.length;cz/=G.segs.length;
  if(floor===1)regFadeWall(cx,cz,items,G.k,1);
  else regFadeWall(cx,cz,items,G.k);
  return items;
}
// 融合入口：一批墙段 → 按墙线分组 → 每条墙线融合成一个 mesh
function buildFusedWalls(arr,floor,parent,yBase){
  groupWallLines(arr).forEach(function(G){buildFusedWallLine(G,floor,parent,yBase);});
}
// 墙体轮廓线：只取顶面/底面的水平边，去掉四条竖直棱。
// 相邻墙段贴合时竖直棱会在接缝处叠成一条突兀竖条，让整面墙看着像"一段段拼的"。
function wallOutlineGeo(w,h,d){
  var x=w/2,z=d/2,y1=h/2,y0=-h/2,corners=[[x,z],[-x,z],[-x,-z],[x,-z]],pts=[];
  for(var i=0;i<4;i++){
    var a=corners[i],b=corners[(i+1)%4];
    pts.push(a[0],y1,a[1], b[0],y1,b[1]);   // 顶面四边
    pts.push(a[0],y0,a[1], b[0],y0,b[1]);   // 底面四边
  }
  var g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pts,3));return g;
}
function buildWallMesh(seg,items){
  var horiz=seg.w>=seg.d, span=horiz?seg.w:seg.d, H=seg.h||2.0;
  var tc=SHELL_CFG.trim||0xc1965f, wc=SHELL_CFG.wainscot||0xb08a5e;
  var wt=seg.wt||'full';
  if(wt==='fence'){
    // 栅栏：统一绘制——横杆收口到立柱内，杜绝端点悬空穿楼板/墙
    var fm=new THREE.MeshLambertMaterial({color:new THREE.Color(0x9c7442)});
    function fb(w,h,d,x,y,z){var b=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),fm);b.position.set(x,y,z);b.castShadow=true;SHELL.add(b);items.push(b);return b;}
    drawFence(seg,0,H,fb);
    return;
  }
  // 全墙 / 半墙：纯实体墙，完全不画描边线。
  // 之前每段墙都画 wallOutlineGeo 的顶面/底面轮廓，相邻段贴合时描边叠加、断头、墙角交汇成白线，
  // 正是"一段段拼接"突兀感的根源。墙体靠 Lambert 明暗面 + 阴影 + 墙裙/踢脚装饰条体现体积即可。
  // 两端沿长轴各延长 ov 让相邻段/拐角端面几何咬合；装饰条同步用延长尺寸，接缝处不断头。
  var ov=0.06;
  var rw=seg.w+(horiz?ov*2:0), rd=seg.d+(horiz?0:ov*2);
  var m=new THREE.Mesh(new THREE.BoxGeometry(rw,H,rd),surfMat(SHELL_CFG.wall,false));
  m.position.set(seg.x,H/2,seg.z);SHELL.add(m);items.push(m);
  if(wt==='half'){
    if(horiz)items.push(addShellBox(rw,0.07,rd+0.05,tc,seg.x,H,seg.z));
    else items.push(addShellBox(rw+0.05,0.07,rd,tc,seg.x,H,seg.z));
    return;
  }
  if(seg.k==='outer'){
    if(horiz){
      items.push(addShellBox(rw,0.09,0.09,tc,seg.x,0.09,seg.z+0.10));
      items.push(addShellBox(rw,0.06,0.06,tc,seg.x,H-0.08,seg.z+0.10));
      items.push(addShellBox(rw,0.52,0.05,wc,seg.x,0.36,seg.z+0.09));
    }else{
      items.push(addShellBox(0.09,0.09,rd,tc,seg.x+0.10,0.09,seg.z));
      items.push(addShellBox(0.05,0.52,rd,wc,seg.x+0.09,0.36,seg.z));
    }
  }else{
    if(horiz)items.push(addShellBox(rw,0.52,0.06,wc,seg.x,0.36,seg.z));
    else items.push(addShellBox(0.06,0.52,rd,wc,seg.x,0.36,seg.z));
  }
}
function addShellBox(w,h,d,c,x,y,z){
  var m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),flatMat(c));m.position.set(x,y,z);m.receiveShadow=true;SHELL.add(m);return m;
}
function floorZone(x,z,w,d,cfg){
  var m=new THREE.Mesh(new THREE.BoxGeometry(w,0.12,d),surfMat(cfg,true));
  m.position.set(x,-0.06,z);m.receiveShadow=true;SHELL.add(m);return m;
}
function buildShell(){
  // 墙高统一跟随层高：旧存档里 1.5 的室内隔墙也会在这里被拉齐
  var LH=SHELL_CFG.levelH||2.0;
  (SHELL_CFG.walls||[]).forEach(function(w){if(!w.wt||w.wt==='full')w.h=LH;else w.h=wallTypeH(w.wt);});
  (SHELL_CFG.upperWalls||[]).forEach(function(w){if(!w.wt||w.wt==='full')w.h=LH;else w.h=wallTypeH(w.wt);});
  while(SHELL.children.length)SHELL.remove(SHELL.children[0]);
  fadeWalls.length=0;doorLeaves.length=0;
  sanitizeOpenings(SHELL_CFG);   // 修复旧存档里的 0 宽畸形门窗，避免只剩门框
  var f=SHELL_CFG.floors||{};
  // 一楼地板：逐格单层渲染。每格只画一层，有涂色用涂色材质、否则用所属分区材质。
  // 这样刷材质时新旧格各自独立，不再有基础分区与覆盖层共面造成的重影/闪烁。
  var _fc=SHELL_CFG.floorCells||{};
  function zoneCfgFor(gx,gz){
    if(gx>=0&&gx<=3&&gz>=0&&gz<=2)return f.kitchen;
    if(gx>=0&&gx<=3&&gz>=3&&gz<=5)return f.bathroom;
    if(gx>=4&&gx<=7)return f.living;
    if(gx>=8&&gx<=11&&gz>=0&&gz<=2)return f.bedroom;
    return f.balcony;
  }
  for(var fx=0;fx<12;fx++)for(var fz=0;fz<6;fz++){
    var fk=fx+','+fz, fcfg=_fc[fk]||zoneCfgFor(fx,fz);
    if(!fcfg)continue;
    var fm=new THREE.Mesh(new THREE.BoxGeometry(1,0.12,1),meshSurf(fcfg,true));
    fm.position.set(fx-5.5,-0.06,fz-2.5);fm.receiveShadow=true;SHELL.add(fm);
  }
  var plank=[];for(var i=-3;i<=3;i+=0.5)plank.push(-2,0.008,i,2,0.008,i);
  var pg=new THREE.BufferGeometry();pg.setAttribute('position',new THREE.Float32BufferAttribute(plank,3));
  SHELL.add(new THREE.LineSegments(pg,new THREE.LineBasicMaterial({color:0x9c7442,transparent:true,opacity:0.22})));
  // 地板网格线已移除：网格显隐全部交给 roomGrid / roomGrid2（H 键与网格按钮统一控制），
  // 避免"未开网格却残留一层淡白网格印记"。
  buildFusedWalls(SHELL_CFG.walls,0,SHELL,0);   // 同墙线相连墙段几何融合成一体（数据层不动）
  // 门 / 窗：真正建模（门框+可开合门扇、窗框+玻璃），不再用橙色实心块填门洞
  (SHELL_CFG.openings||[]).forEach(function(op){
    if(op.floor&&op.floor!==0)return;
    buildDoorWindow(op,SHELL,op.h||1.6,0);
  });
  if(typeof buildUpper==='function')buildUpper();
  if(typeof tintMats!=='undefined'&&typeof refreshTint==='function')refreshTint();
  if(typeof markShadowDirty==='function')markShadowDirty();   // 建筑/墙/门窗变了：下一帧重算阴影
}
buildShell();

// ===== 屋外环境：氛围天空背景 + 浮空小岛底座 + 少量近景（纯视觉，不参与寻路/拾取） =====
var OUTDOOR=new THREE.Group();scene.add(OUTDOOR);
// --- 天空：CanvasTexture 作为场景背景（屏幕空间铺满，方向可控），渐变 + 远山 + 云 + 夜星，随昼夜/天气重绘 ---
var skyCv=document.createElement('canvas');skyCv.width=1024;skyCv.height=512;
var skyCtx=skyCv.getContext('2d');
var skyTex=new THREE.CanvasTexture(skyCv);
if(THREE.sRGBEncoding!==undefined)skyTex.encoding=THREE.sRGBEncoding;
scene.background=skyTex;   // 用纹理背景替代纯色（tickDaylight 里会对 Color 背景的 copy 做保护）
function hex(c){return '#'+('000000'+c.toString(16)).slice(-6);}
function arrHex(a){return hex((a[0]<<16)|(a[1]<<8)|a[2]);}
function mixHex(a,b,t){var ar=(a>>16)&255,ag=(a>>8)&255,ab=a&255,br=(b>>16)&255,bg=(b>>8)&255,bb=b&255;
  return [Math.round(ar+(br-ar)*t),Math.round(ag+(bg-ag)*t),Math.round(ab+(bb-ab)*t)];}
function paintSky(){
  var ix=phaseIndex(),w=weather(),c=LIGHT_CFG[ix],night=(ix===5||ix===6);
  var horizon=mixHex(c.bg,w.fog,0.25);                 // 地平线偏天气雾色
  var hzNum=(horizon[0]<<16)|(horizon[1]<<8)|horizon[2];
  var top=mixHex(night?0x0a1030:hzNum,night?0x14224a:0x9ec8f0,0.55);
  var g=skyCtx.createLinearGradient(0,0,0,512);
  g.addColorStop(0,arrHex(top));
  g.addColorStop(0.52,arrHex(horizon));
  g.addColorStop(1,arrHex(mixHex(w.fog,0xffffff,0.25)));
  skyCtx.fillStyle=g;skyCtx.fillRect(0,0,1024,512);
  // 夜空星点
  if(night){skyCtx.fillStyle='rgba(255,255,235,.9)';
    for(var i=0;i<70;i++){var sx=(i*137.5)%1024,sy=(i*73.3)%250+8,r=(i%5===0)?1.6:0.9;
      skyCtx.globalAlpha=0.3+((i*37)%60)/100;skyCtx.beginPath();skyCtx.arc(sx,sy,r,0,6.28);skyCtx.fill();}
    skyCtx.globalAlpha=1;
  }else if(w.particle!=='snow'&&!night){
    // 云：3 团柔和云朵，每团由几个大小不一的圆叠成，低透明度不抢戏
    var clouds=[[150,110,1],[520,72,0.8],[830,140,0.9]];
    clouds.forEach(function(cl){
      var cx=cl[0],cy=cl[1],s=cl[2];
      skyCtx.fillStyle='rgba(255,255,255,0.16)';
      [[0,0,58],[46,8,42],[-44,10,40],[18,-20,38],[-16,-14,34]].forEach(function(p){
        skyCtx.beginPath();skyCtx.ellipse(cx+p[0]*s,cy+p[1]*s,p[2]*s,p[2]*0.62*s,0,0,6.28);skyCtx.fill();});
    });
  }
  // 底部只留一层柔和渐变色带：天色自然过渡到地平线雾色，不加建筑/远山剪影
  var lowG=skyCtx.createLinearGradient(0,320,0,512);
  lowG.addColorStop(0,'rgba(255,255,255,0)');
  lowG.addColorStop(1,arrHex(mixHex(w.fog,0xffffff,night?0.08:0.45)));
  skyCtx.fillStyle=lowG;skyCtx.fillRect(0,320,1024,192);
  skyTex.needsUpdate=true;
}
// paintSky() 首次调用在 LIGHT_CFG/WEATHER_CFG 定义之后（见 weather 系统下方）
// --- 简洁地台：屋子坐落在一块薄薄的展示底座上（不悬空、不做浮岛锥体；像 MakeRoom 的立体透视小屋） ---
var ISLAND=new THREE.Group();room.add(ISLAND);
function islandBox(w,h,d,c,x,y,z){var m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),flatMat(c));m.position.set(x,y,z);ISLAND.add(m);return m;}
islandBox(12.3,0.10,6.3,0xd9c9a8,0,-0.16,0);      // 底座台面（浅砂岩色，微露一圈边）
islandBox(12.3,0.22,6.3,0xb9a482,0,-0.32,0);      // 底座厚度（薄，不抢戏）
// 屋顶外沿挂灯串感的小暖点（夜里亮）
var outdoorLamps=[];
[[-5.6,2.2,-3.2],[-2.8,2.2,-3.2],[0,2.2,-3.2],[2.8,2.2,-3.2],[5.6,2.2,-3.2]].forEach(function(p){
  var q=new THREE.Mesh(new THREE.SphereGeometry(0.07,8,6),new THREE.MeshBasicMaterial({color:0xffd99a}));q.position.set(p[0],p[1],p[2]);q.visible=false;OUTDOOR.add(q);outdoorLamps.push(q);});
function updateOutdoor(){
  var night=(phaseIndex()===5||phaseIndex()===6);
  for(var i=0;i<outdoorLamps.length;i++){outdoorLamps[i].visible=night;outdoorLamps[i].material.color.setRGB(dayNow.lamp,dayNow.lamp*0.8,dayNow.lamp*0.5);}
}
// ===== P1：昼夜光照 + 真实阴影 + 夜间台灯 =====
var amb=new THREE.AmbientLight(0xffffff,0.85);scene.add(amb);
var dl=new THREE.DirectionalLight(0xffffff,0.5);dl.position.set(-5,12,5);
dl.castShadow=true;dl.shadow.mapSize.set(768,768);
var dsc=dl.shadow.camera;dsc.left=-8;dsc.right=8;dsc.top=8;dsc.bottom=-8;dsc.near=0.5;dsc.far=32;
dl.shadow.bias=-0.0012;dl.shadow.normalBias=0.03;
scene.add(dl);scene.add(dl.target);
// 背景色：白天用暖米色（配温馨面板），入夜转深蓝（保留静谧夜色）
var LIGHT_CFG=[
 {n:'清晨',icon:'🌅',amb:0xfff0dd,ai:0.78,dir:0xffe0bd,di:0.50,bg:0xf3e3c8,tint:0xfff3e4,lamp:0.12},
 {n:'上午',icon:'🌤', amb:0xffffff,ai:0.86,dir:0xfff3df,di:0.55,bg:0xeee0c4,tint:0xffffff,lamp:0},
 {n:'正午',icon:'☀', amb:0xffffff,ai:1.0, dir:0xffffff,di:0.68,bg:0xf1e4ca,tint:0xffffff,lamp:0},
 {n:'午后',icon:'🌤', amb:0xfff2dc,ai:0.92,dir:0xffe4b5,di:0.58,bg:0xf0dfbf,tint:0xfff6e8,lamp:0},
 {n:'黄昏',icon:'🌇', amb:0xffe0c0,ai:0.80,dir:0xffb877,di:0.58,bg:0xc9a98a,tint:0xffd6b0,lamp:0.32},
 {n:'夜',  icon:'🌙', amb:0x8fa9d6,ai:0.46,dir:0x7896cc,di:0.18,bg:0x1e2740,tint:0x8fa4c6,lamp:1},
 {n:'深夜',icon:'🌃', amb:0x6685b8,ai:0.36,dir:0x5d7bb2,di:0.12,bg:0x141a2e,tint:0x7186ad,lamp:1}
];
// ===== 天气系统 =====
// 每种天气：光照乘数(ai/di/tint)、背景雾色、温度偏移、粒子、图标。时段决定基调，天气在其上叠加。
var WEATHER_CFG=[
 {k:'clear',   n:'晴',   icon:'☀️',ai:1.00,di:1.00,tint:0xffffff,fog:0xffffff,temp:2, particle:'none'},
 {k:'cloudy',  n:'多云', icon:'⛅',ai:0.90,di:0.80,tint:0xe8ecf2,fog:0xd9dee6,temp:0, particle:'none'},
 {k:'overcast',n:'阴',   icon:'☁️',ai:0.78,di:0.55,tint:0xcdd2da,fog:0xbcc2cc,temp:-3,particle:'none'},
 {k:'rain',    n:'小雨', icon:'🌦️',ai:0.72,di:0.45,tint:0xc2cfd8,fog:0xaab8c4,temp:-5,particle:'rain'},
 {k:'storm',   n:'大雨', icon:'🌧️',ai:0.60,di:0.32,tint:0xaab8c6,fog:0x93a3b2,temp:-7,particle:'rain'},
 {k:'snow',    n:'雪',   icon:'🌨️',ai:0.86,di:0.62,tint:0xf2f6f8,fog:0xe6edf0,temp:-10,particle:'snow'},
 {k:'fog',     n:'雾',   icon:'🌫️',ai:0.82,di:0.42,tint:0xdfe3e0,fog:0xcfd4d0,temp:-2,particle:'none'}
];
// 天气默认随机生成（不跟真实天气一致）；可选"锁定"某个天气保持不变
var weatherIdx=0, weatherMode='random';   // 'random'=随机生成/演变 / 'fixed'=锁定
function randomWeather(){weatherIdx=Math.floor(Math.random()*WEATHER_CFG.length);}
randomWeather();  // 启动即随机一个
function weather(){return WEATHER_CFG[weatherIdx];}
if(typeof paintSky==='function')paintSky();   // 首次绘制天空（此时 LIGHT_CFG/WEATHER_CFG 已就绪）
var lamps=[];
function makeLamp(x,y,z){
  var pl=new THREE.PointLight(0xffc46b,0,9,2);pl.position.set(x,y,z);scene.add(pl);
  var bulb=new THREE.Mesh(new THREE.SphereGeometry(0.085,12,10),new THREE.MeshBasicMaterial({color:0x33291a}));
  bulb.material.userData.noTint=true;
  bulb.position.set(x,y,z);room.add(bulb);lamps.push({light:pl,bulb:bulb});
}
makeLamp(5.1,1.28,-2.1);makeLamp(-0.5,1.05,0.5);
// 内建静态材质参与昼夜色调（角色贴图 / 半透明影子 / 高亮环排除）
var tintMats=[];
function refreshTint(){
  tintMats.length=0;
  room.traverse(function(o){
    var m=o.material;
    if(m&&(m.isMeshBasicMaterial||m.isMeshLambertMaterial)&&!m.transparent&&m.color&&
       (m.userData.tintable||!m.map)&&!m.userData.noTint)
      tintMats.push({mat:m,base:m.color.clone()});
  });
}
refreshTint();
var phaseOverride=-1, lastPhase=-2;
// 时间模式：'realtime'=跟随真实时钟（默认） / 'manual'=手动指定场景时段
var timeMode='realtime';
// 真实小时 → 时段索引（清晨/上午/正午/午后/黄昏/夜/深夜）
function realtimePhase(){
  var h=new Date().getHours();
  if(h<5)return 6;        // 深夜 0-4
  if(h<8)return 0;        // 清晨 5-7
  if(h<11)return 1;       // 上午 8-10
  if(h<13)return 2;       // 正午 11-12
  if(h<17)return 3;       // 午后 13-16
  if(h<19)return 4;       // 黄昏 17-18
  if(h<22)return 5;       // 夜 19-21
  return 6;               // 深夜 22-23
}
function phaseIndex(){
  if(timeMode==='realtime')return realtimePhase();
  if(phaseOverride>=0)return phaseOverride;
  // manual 但无覆盖时退回真实时间
  return realtimePhase();
}
function setTimeMode(mode){
  timeMode=mode;
  if(mode==='realtime')phaseOverride=-1;
  setDayGoal();updateClock();updateAutoUI();
  log(mode==='realtime'?'时间已跟随实时时钟':'时间已切换为手动场景','sys');
  autoSave();
}
var dayNow={ai:0.85,di:0.5,lamp:0,amb:new THREE.Color(0xffffff),dir:new THREE.Color(0xffffff),bg:new THREE.Color(0x0b1016),tint:new THREE.Color(0xffffff)};
var dayGoal={ai:0.85,di:0.5,lamp:0,amb:new THREE.Color(0xffffff),dir:new THREE.Color(0xffffff),bg:new THREE.Color(0x0b1016),tint:new THREE.Color(0xffffff)};
function setDayGoal(){
  var c=LIGHT_CFG[phaseIndex()], w=weather();
  dayGoal.ai=c.ai*w.ai;dayGoal.di=c.di*w.di;dayGoal.lamp=c.lamp;
  dayGoal.amb.setHex(c.amb);dayGoal.dir.setHex(c.dir);
  var wg=(w.particle!=='none')?0.34:0.14;   // 有降水的天气染色更明显
  dayGoal.bg.setHex(c.bg).lerp(new THREE.Color(w.fog),wg);   // 天气雾色染色
  dayGoal.tint.setHex(c.tint).multiply(new THREE.Color(w.tint)); // 天气色调叠加
  dayGoal.t0=performance.now();
}
// 温度：按时段起伏（正午最高、深夜最低）+ 天气偏移，模拟真实体感
function temperature(){
  var h=new Date().getHours();
  var base=18+7*Math.sin((h-8)/24*Math.PI*2);   // 8点附近升温、14点前后达峰、凌晨最低
  return Math.round(base+weather().temp);
}
var WEEK=['周日','周一','周二','周三','周四','周五','周六'];
function clockStamp(){
  var d=new Date();
  return {hh:('0'+d.getHours()).slice(-2),mm:('0'+d.getMinutes()).slice(-2),
    date:(d.getMonth()+1)+'月'+d.getDate()+'日 · '+WEEK[d.getDay()]};
}
// 锁屏风格时钟卡片：时间永远真实，右侧显示天气+温度；场景/天气是叠加的氛围，点卡片进选择器
function updateClock(){
  var t=clockStamp(), w=weather(), c=LIGHT_CFG[phaseIndex()];
  var e=document.getElementById('clock');if(!e)return;
  var tm=document.getElementById('clkTime');if(tm)tm.textContent=t.hh+':'+t.mm;
  var dt=document.getElementById('clkDate');if(dt)dt.textContent=t.date;
  var wi=document.getElementById('clkWIcon');if(wi)wi.textContent=w.icon;
  var wt=document.getElementById('clkWTemp');if(wt)wt.textContent=w.n+' '+temperature()+'°C';
  var ph=document.getElementById('clkPhase');
  if(ph){var manual=(timeMode==='manual');
    ph.textContent=manual?(c.icon+c.n+'场景'):(c.icon+c.n);
    ph.classList.toggle('custom',manual);}
  // 背景偏暗的时段自动切浅色字，保证无背板时依然可读
  var bg=c.bg,lum=((bg>>16&255)*.299+(bg>>8&255)*.587+(bg&255)*.114)/255;
  e.classList.toggle('night',lum<.42);
  // 天气粒子层（雨/雪）：交给 Canvas，按天气强度选择粒子形态
  wxSetFx(w.particle==='rain'?(w.k==='storm'?'storm':'rain'):(w.particle==='snow'?'snow':''));
  // 场景/天气被锁定时给卡片左侧一条暖色竖线，提示"当前非默认氛围"
  e.classList.toggle('tuned',(timeMode==='manual'||weatherMode==='fixed'));
}
// ===== 自然天气粒子：随机尺寸/速度/透明度 + 缓慢风场 + 雨丝拖尾渐变 =====
var wxCv=null,wxCtx=null,wxW=0,wxH=0,wxDpr=1,wxParts=[],wxType='',wxRAF=0,wxLast=0;
function wxResize(){
  var cv=document.getElementById('wxCv');if(!cv)return;
  wxCv=cv;wxW=cv.clientWidth;wxH=cv.clientHeight;
  if(!wxW||!wxH)return;
  wxDpr=Math.min(window.devicePixelRatio||1,2);
  cv.width=Math.round(wxW*wxDpr);cv.height=Math.round(wxH*wxDpr);
  wxCtx=cv.getContext('2d');wxCtx.setTransform(wxDpr,0,0,wxDpr,0,0);
}
function wxNew(type,seed){
  var heavy=(type==='storm');
  if(type==='rain'||heavy){
    var len=(heavy?16:10)+Math.random()*(heavy?20:13);
    return {x:Math.random()*(wxW+140)-70,y:seed?Math.random()*wxH:-Math.random()*wxH*.4,
      z:.4+Math.random()*.6,len:len,sp:(heavy?760:520)+Math.random()*(heavy?380:280),
      a:.22+Math.random()*(heavy?.34:.28),ph:Math.random()*6.28,sw:6+Math.random()*12};
  }
  return {x:Math.random()*wxW,y:seed?Math.random()*wxH:-12,
    z:.35+Math.random()*.65,r:1.1+Math.random()*2.3,
    sp:20+Math.random()*42,a:.32+Math.random()*.5,ph:Math.random()*6.28,
    sw:10+Math.random()*22,drift:(Math.random()-.5)*10};
}
function wxSetFx(type){
  var heavy=(type==='storm'),sig=(type==='rain'&&heavy)?'storm':type;
  if(wxType===sig){if(!wxCtx)wxResize();return;}
  wxType=sig;
  wxResize();
  if(wxRAF){cancelAnimationFrame(wxRAF);wxRAF=0;}
  wxParts=[];
  if(!sig||!wxCtx){if(wxCtx&&wxW&&wxH)wxCtx.clearRect(0,0,wxW,wxH);return;}
  var n=(sig==='storm')?260:(sig==='rain'?190:85);
  for(var i=0;i<n;i++)wxParts.push(wxNew(sig,true));
  wxLast=performance.now();wxRAF=requestAnimationFrame(wxFrame);
}
function wxFrame(now){
  wxRAF=0;
  var dt=Math.min((now-wxLast)/1000,.05);wxLast=now;
  var ctx=wxCtx;if(!ctx||!wxW||!wxH)return;
  ctx.clearRect(0,0,wxW,wxH);
  var t=now/1000,wind=Math.sin(t*.21)*17+Math.sin(t*.073)*11,rain=(wxType!=='snow');
  for(var i=0;i<wxParts.length;i++){
    var p=wxParts[i];
    p.y+=p.sp*p.z*dt;
    p.x+=(wind*.7+Math.sin(t*1.1+p.ph)*p.sw)*dt;
    if(!rain)p.x+=p.drift*dt;
    if(p.y>wxH+36||p.x<-90||p.x>wxW+90){wxParts[i]=wxNew(wxType,false);continue;}
    var a=(p.a*p.z).toFixed(3);
    if(rain){
      var back=wind*1.5*p.z+p.sw*.25,up=p.len*p.z;
      var g=ctx.createLinearGradient(p.x,p.y,p.x-back,p.y-up);
      g.addColorStop(0,'rgba(222,238,252,'+a+')');
      g.addColorStop(1,'rgba(214,232,248,0)');
      ctx.strokeStyle=g;ctx.lineWidth=(.9+1.05*p.z);ctx.lineCap='round';
      ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(p.x-back,p.y-up);ctx.stroke();
    }else{
      ctx.beginPath();ctx.arc(p.x,p.y,p.r*p.z,0,6.2832);
      ctx.fillStyle='rgba(255,255,255,'+a+')';
      ctx.shadowBlur=3.5*p.z;ctx.shadowColor='rgba(226,240,255,.6)';
      ctx.fill();ctx.shadowBlur=0;
    }
  }
  wxRAF=requestAnimationFrame(wxFrame);
}
// 点时钟卡片：打开「场景 / 天气」选择浮层（时间始终真实，不参与切换）
function cyclePhase(){openScenePicker();}
function openScenePicker(){
  var p=document.getElementById('scenePicker');if(!p)return;
  renderScenePicker();
  p.classList.add('on');
}
function closeScenePicker(){var p=document.getElementById('scenePicker');if(p)p.classList.remove('on');}
function renderScenePicker(){
  var real=realtimePhase(), cur=phaseIndex();
  // 场景时段按钮
  var gh=document.getElementById('sceneGrid');
  if(gh){var h='';
    LIGHT_CFG.forEach(function(c,i){
      var on=(timeMode!=='realtime'&&cur===i);
      h+='<button class="sc'+(on?' on':'')+'" onclick="pickScene('+i+')">'+c.icon+'<b>'+c.n+'</b>'+(i===real?'<i>实时</i>':'')+'</button>';
    });
    h+='<button class="sc real'+(timeMode==='realtime'?' on':'')+'" onclick="pickScene(-1)">🕐<b>跟随实时</b><i>真实时间</i></button>';
    gh.innerHTML=h;
  }
  // 天气按钮
  var gw=document.getElementById('weatherGrid');
  if(gw){var h2='';
    WEATHER_CFG.forEach(function(w,i){
      h2+='<button class="wc'+((weatherMode==='fixed'&&i===weatherIdx)?' on':'')+'" onclick="pickWeather('+i+')">'+w.icon+'<b>'+w.n+'</b></button>';
    });
    h2+='<button class="wc real'+(weatherMode==='random'?' on':'')+'" onclick="pickWeather(-1)">🎲<b>随机天气</b><i>默认</i></button>';
    gw.innerHTML=h2;
  }
  var tag=document.getElementById('sceneTag');
  if(tag)tag.textContent=(timeMode==='realtime'?'跟随实时时钟 · ':'自定义场景 · ')+(weatherMode==='random'?'天气随机生成':'天气已锁定');
}
function pickScene(i){
  if(i<0){setTimeMode('realtime');}
  else{timeMode='manual';phaseOverride=i;setDayGoal();updateClock();updateAutoUI();autoSave();
    log('场景切到「'+LIGHT_CFG[i].n+'」（时间仍为真实时钟）','sys');}
  renderScenePicker();
}
function pickWeather(i){
  if(i<0){weatherMode='random';randomWeather();setDayGoal();updateClock();log('天气恢复随机生成','sys');}
  else{weatherMode='fixed';weatherIdx=i;setDayGoal();updateClock();log('天气锁定为「'+WEATHER_CFG[i].n+'」','sys');}
  autoSave();renderScenePicker();
}
// 随机天气：默认模式，每隔约 4~8 分钟随机换一次；锁定模式不变
var weatherAcc=0;
function weatherTick(sec){
  if(weatherMode==='fixed')return;
  weatherAcc+=sec;
  if(weatherAcc<(240+Math.random()*240))return;   // 4~8 分钟冷却
  weatherAcc=0;
  var next=Math.floor(Math.random()*WEATHER_CFG.length);
  if(next===weatherIdx)next=(next+1)%WEATHER_CFG.length;  // 保证有变化
  var prevGood=(weatherIdx===0||weatherIdx===5);   // 晴/雪
  weatherIdx=next;setDayGoal();updateClock();
  var w=weather(), good=(weatherIdx===0||weatherIdx===5);
  // 天气联动心情：转晴好心情，转阴雨闷一点；偶尔写一句日记
  if(good!==prevGood){
    var dm=good?4:-3;clampStat('mood',stats.mood+dm);updateStats();
    if(good)moodEcho.mood='开心';else moodEcho.mood='有点低落';
    moodEcho.until=Date.now()+20000;
    noteOccasion('weather_'+w.k,'天气变成了'+w.n,
      good?(w.icon+' 天色亮起来，心情也跟着好一点'):(w.icon+' 天色暗下来，屋里有点闷'),'ai',0.55);
  }
  log('天气随机转为「'+w.n+'」','sys');autoSave();
}
var _lastSkyKey='';
function tickDaylight(){
  var ix=phaseIndex();
  if(ix!==lastPhase){lastPhase=ix;setDayGoal();updateClock();
    // 天色变化：清掉所有灯的手动覆盖，恢复自动（天黑亮/白天灭）
    FURN.forEach(function(f){if(f.lamp)f.lamp.manual=null;});
  }
  // 屋外：天空随昼夜/天气重绘，夜灯随台灯亮度
  var _skyKey=ix+'_'+weatherIdx;
  if(_skyKey!==_lastSkyKey){_lastSkyKey=_skyKey;if(typeof paintSky==='function')paintSky();}
  if(typeof updateOutdoor==='function')updateOutdoor();
  // 时间兜底：低帧率下 0.9 秒内仍收敛到位，避免切时段后迟迟不变
  var k=(performance.now()-(dayGoal.t0||0)>900)?1:0.13;
  dayNow.ai+=(dayGoal.ai-dayNow.ai)*k;
  dayNow.di+=(dayGoal.di-dayNow.di)*k;
  dayNow.lamp+=(dayGoal.lamp-dayNow.lamp)*k;
  dayNow.amb.lerp(dayGoal.amb,k);dayNow.dir.lerp(dayGoal.dir,k);
  dayNow.bg.lerp(dayGoal.bg,k);dayNow.tint.lerp(dayGoal.tint,k);
  if(blackout){   // P2：停电时覆盖主光/台灯，恢复后自然渐亮
    dayNow.ai=0.03;dayNow.di=0.03;dayNow.lamp=0;
    dayNow.bg.setHex(0x14100c);dayNow.tint.setHex(0x4a3c30);
  }
  amb.intensity=dayNow.ai;amb.color.copy(dayNow.amb);
  dl.intensity=dayNow.di;dl.color.copy(dayNow.dir);
  if(scene.background&&scene.background.isColor)scene.background.copy(dayNow.bg);   // 屋外纹理背景时跳过
  for(var i=0;i<tintMats.length;i++)tintMats[i].mat.color.copy(tintMats[i].base).multiply(dayNow.tint);
  for(var j=0;j<lamps.length;j++){
    lamps[j].light.intensity=dayNow.lamp*3.2;
    var g=Math.min(1,0.2+dayNow.lamp*0.8);
    lamps[j].bulb.material.color.setRGB(g,g*0.82,g*0.55);
  }
  // 装修库灯：默认跟随昼夜自动（天黑亮/白天灭），手动点灯临时覆盖到下次切时段；停电时强制灭
  FURN.forEach(function(f){
    if(!f.lamp)return;
    var on=lampEffective(f)&&!blackout;
    f.lamp.on=on;   // 保持 on 与实际一致，供存档/读取
    f.lamp.light.intensity=on?3.4:0;
    var lg=on?1:0.2;f.lamp.bulb.material.color.setRGB(lg,lg*0.82,lg*0.55);
  });
}
setDayGoal();
dayNow.ai=dayGoal.ai;dayNow.di=dayGoal.di;dayNow.lamp=dayGoal.lamp;
dayNow.amb.copy(dayGoal.amb);dayNow.dir.copy(dayGoal.dir);dayNow.bg.copy(dayGoal.bg);dayNow.tint.copy(dayGoal.tint);

// ===== 角色动作系统（V19 30段，与主原型一致）=====
var ACT_SEG={take_fridge:[0,36],drink_shake:[36,36],cook_toss:[72,36],cook_noodle:[108,36],cook_pull:[144,36],cook_salt:[180,36],eat_white:[216,36],eat_lunch:[252,36],eat_hotpot:[288,36],eat_crab:[324,36],sleep_nap:[360,36],sit_hum:[396,36],pc_game:[432,36],pc_code:[468,36],phone_scroll:[432,36],read_tidy:[504,36],wash_dishes:[540,36],wash_face:[576,36],wash_brush:[612,36],mirror_look:[648,36],mirror_pony:[684,36],mirror_bangs:[720,36],plant_flower:[756,36],plant_pick:[792,36],plant_bloom:[828,36],idle_breath:[864,36],idle_look:[900,36],idle_doze:[936,36],walk_run:[972,36],walk_space:[1008,36],back_spin:[1044,36],wave_hand:[1068,36],bathe:[576,36],lamp_toggle:[1068,36],
 // 扩建7段（轻快记录 + 余额6档，帧1104起，与原有段同款缩放/脚底对齐）
 write_note:[1104,36],bal_empty:[1140,36],bal_frown:[1176,36],bal_pouch:[1212,36],bal_jingle:[1248,36],bal_normal:[1284,36],bal_full:[1320,36]};
var ACT_DUR=240, ACT_STEP=6, IDLE_STEP=10, IDLE_GAP=360;
var ACT_POOL={
  fridge:['take_fridge'], sink:['drink_shake'], stove:['cook_toss','cook_noodle','cook_pull','cook_salt'],
  dining:['eat_white','eat_lunch','eat_hotpot','eat_crab'],
  computer:['pc_game','pc_code'], shelf:['read_tidy','write_note'],
  washbasin:['wash_dishes','wash_face','wash_brush'], mirror:['mirror_look','mirror_pony','mirror_bangs'],
  plant:['plant_flower','plant_pick','plant_bloom'], plant2:['plant_flower','plant_pick','plant_bloom'],
  chairL:['sit_hum'],chairR:['sit_hum'],pcChair:['sit_hum'],sofa:['sit_hum','phone_scroll'],
  table:['sit_hum'],table2:['sit_hum'],nightstand:['sit_hum'],armchair:['sit_hum','phone_scroll'],
  bed:['sleep_nap','phone_scroll'],
  cabinet:['idle_breath'],drawer:['idle_breath'],toilet:['idle_breath'],tv:['idle_breath']
};
// 持续性活动：进入后一直做（循环动画），不显示进度条；随机时间弹随机事件，否则缓慢涨心情
// 只有两种情况结束：①生理需求告急（饿了/渴了…）自动打断去做  ②用户手动停止（徽标⏹ / 圆轮停止 / 下新指令）
var CONT_SEGS={sit_hum:1,pc_game:1,pc_code:1,sleep_nap:1,phone_scroll:1};
// 持续期间每 5 秒给一点该活动的主收益（睡眠回精力，坐/发呆回一点），不再靠"完成一轮"结算
var CONT_GAIN={sit_hum:{energy:1},pc_game:{},pc_code:{},phone_scroll:{},sleep_nap:{energy:3}};
var loopState=null;   // {f,seg,nextEvAt,moodClock,gainClock}
function cancelLoop(silent,reason){
  if(!loopState)return;
  var nm=ACT_CN[loopState.seg]||loopState.seg;loopState=null;
  // 立即中断，回到待机（而非等它做完）
  anim.actSeg=null;anim.actFrames=0;anim.actFurn=null;anim.actSrc='ai';anim.actDemand=false;
  document.getElementById('prog').style.display='none';
  document.getElementById('loopBadge').classList.remove('on');
  if(!silent&&autoMode==='DIRECTED'){autoMode='AUTONOMOUS';}
  updateAutoUI();
  if(!silent){
    var tail=reason?('（'+reason+'）'):'';
    log('「'+nm+'」结束'+tail+'，继续过日子…','sys');
    setAct('「'+nm+'」结束'+(reason?' · '+reason:'')+'，角色回到 <span class="on">待机</span> …');
  }
}
// 最紧急的需求（未过冷却且低于阈值），供持续活动打断判定
function mostUrgentNeed(){
  var keys=['thirst','hunger','energy','hygiene','mood'],low=null,now=Date.now();
  keys.forEach(function(k){
    if((needCool[k]||0)>now)return;
    if(stats[k]<NEED_TH&&(!low||stats[k]<low.v))low={k:k,v:stats[k]};
  });
  return low;
}
// 待机动作池：东张西望 / 坐着哼歌 / 打瞌睡 / 轻快记录(写日记)；金额动作按小金库余额档位随机插入
var IDLE_ACTION_POOL=['idle_look','sit_hum','idle_doze','write_note'];
// 小金库余额档位 -> 余额动作段（按大肥鱼自己的零花钱展示，非家钱包）
function balanceIdleSeg(){
  var c=(typeof LIFE!=='undefined'&&LIFE.pet)?Math.floor(LIFE.pet.coins||0):0;
  if(c<=0)return 'bal_empty';        // 分文不剩
  if(c<10)return 'bal_pouch';        // 袋空如洗
  if(c<30)return 'bal_frown';        // 数金皱眉（还不够 goals 目标）
  if(c<100)return 'bal_normal';      // 钱袋如常
  if(c<300)return 'bal_jingle';      // 金袋叮当
  return 'bal_full';                 // 钱袋满溢
}
// 抽待机段：约 1/5 概率展示当前余额动作，其余从基础池随机
function pickIdleSeg(){
  if(Math.random()<0.2)return balanceIdleSeg();
  return IDLE_ACTION_POOL[Math.floor(Math.random()*IDLE_ACTION_POOL.length)];
}
var SHEET_COLS=24, FW=216, FH=216;   // 精细原图 216px/帧：放大不糊（旧版 128px 发虚）
var sheetImg=new Image(), sheetReady=false;
sheetImg.onload=function(){sheetReady=true;drawPet(currentFrame(!!target));};
sheetImg.src=SHEET_SRC;
var petCv=document.createElement('canvas');petCv.width=FW;petCv.height=FH;
var pctx=petCv.getContext('2d');
var petTex=new THREE.CanvasTexture(petCv);
petTex.wrapS=THREE.RepeatWrapping;petTex.wrapT=THREE.ClampToEdgeWrapping;
petTex.magFilter=THREE.LinearFilter;petTex.minFilter=THREE.LinearFilter;
if(THREE.sRGBEncoding!==undefined)petTex.encoding=THREE.sRGBEncoding;
// 角色用竖直 Plane（非 Sprite）：逐顶点深度，墙能正确遮挡角色下部；每帧对齐相机朝向
var CHAR_H=1.45;   // 角色高度（相对 1×1 家具格），脚底贴地
var spr=new THREE.Mesh(new THREE.PlaneGeometry(CHAR_H,CHAR_H),
  new THREE.MeshBasicMaterial({map:petTex,transparent:true,alphaTest:0.06,depthTest:true,depthWrite:true,side:THREE.DoubleSide}));
spr.position.set(0.5,CHAR_H/2,0.5);room.add(spr);   // y=CHAR_H/2 让脚底落在地面
var sh=new THREE.Mesh(new THREE.CircleGeometry(0.28,24),flatMat(0x000000,{transparent:true,opacity:0.2}));
sh.rotation.x=-Math.PI/2;sh.position.set(0.5,0.03,0.5);room.add(sh);
var anim={tick:0,idleClock:0,idleNext:IDLE_GAP,idlePause:0,idleSeg:'idle_breath',actSeg:null,actFrames:0,actFurn:null,actSrc:'ai',actDemand:false,loop:false};
var walkFace=1;
function segFrame(key,clock,step){var q=ACT_SEG[key]||ACT_SEG.idle_breath;return q[0]+(Math.floor(Math.max(0,clock)/step)%q[1]);}
function currentFrame(moving){
  if(moving)return segFrame('walk_run',anim.tick,6);
  if(anim.actSeg)return segFrame(anim.actSeg,anim.actFrames,ACT_STEP);
  return segFrame(anim.idleSeg,anim.idleClock,IDLE_STEP);
}
function drawPet(fi){
  if(!sheetReady)return;
  var col=fi%SHEET_COLS, row=Math.floor(fi/SHEET_COLS);
  pctx.clearRect(0,0,FW,FH);
  pctx.drawImage(sheetImg,col*FW,row*FH,FW,FH,0,0,FW,FH);
  // 洗澡：给躯干打马赛克（含蓄表达），避开脸和脚；顶部两格会挡脸，已从采样区去掉
  if(anim.actSeg==='bathe'){
    var bx=Math.round(FW*70/216),by=Math.round(FH*134/216),bw=Math.round(FW*80/216),bh=Math.round(FH*44/216);
    var tmp=document.createElement('canvas');tmp.width=7;tmp.height=4;
    var tc=tmp.getContext('2d');tc.imageSmoothingEnabled=false;
    tc.drawImage(petCv,bx,by,bw,bh,0,0,7,4);
    pctx.imageSmoothingEnabled=false;
    pctx.drawImage(tmp,0,0,7,4,bx,by,bw,bh);
    pctx.imageSmoothingEnabled=true;
  }
  var mir=(anim.actSeg||!target)?1:walkFace;   // 仅走路镜像，做事/待机保持正向
  petTex.repeat.x=mir;petTex.offset.x=mir<0?1:0;
  petTex.needsUpdate=true;
}
function animTick(moving){
  anim.tick++;
  if(moving){if(anim.idleNext>0)anim.idleNext--;return;}
  if(anim.actSeg){
    anim.actFrames++;
    // 持续活动：动画循环播放，不显示进度条、不触发完成结算（由 loopTick 随机事件 / 涨心情 / 需求打断驱动）
    if(!(loopState&&loopState.f===anim.actFurn&&CONT_SEGS[anim.actSeg])){
      document.getElementById('progfill').style.width=Math.min(100,anim.actFrames/ACT_DUR*100)+'%';
      if(anim.actFrames>=ACT_DUR)finishAction();
    }
    return;
  }
  if(anim.idleNext>0){anim.idleNext--;return;}
  anim.idleClock++;
  if(anim.idlePause>0){
    anim.idlePause--;
    if(anim.idlePause<=0){anim.idleSeg='idle_breath';anim.idleClock=0;anim.idleNext=IDLE_GAP;}
    return;
  }
  anim.idleSeg=pickIdleSeg();
  anim.idleClock=0;anim.idlePause=36*IDLE_STEP;
}
var ACT_CN={take_fridge:'翻找吃的',drink_shake:'喝饮料',cook_toss:'抛锅',cook_noodle:'煮面',cook_pull:'甩面',cook_salt:'撒盐',
  eat_white:'吃白饭',eat_lunch:'吃便当',eat_hotpot:'涮火锅',eat_crab:'吃大闸蟹',sleep_nap:'小憩',sit_hum:'坐着哼歌',
  pc_game:'打游戏',pc_code:'写代码',phone_scroll:'刷手机',read_tidy:'看书',wash_dishes:'洗碗',wash_face:'洗脸',wash_brush:'刷牙',
  mirror_look:'照镜子',mirror_pony:'扎马尾',mirror_bangs:'剪刘海',plant_flower:'包花',plant_pick:'摘花',plant_bloom:'赏花',
  idle_breath:'发呆',idle_look:'东张西望',idle_doze:'打瞌睡',bathe:'冲了个澡',lamp_toggle:'开关灯',
  write_note:'写日记',bal_empty:'钱包空空',bal_pouch:'囊中羞涩',bal_frown:'数钱发愁',bal_jingle:'钱袋叮当',bal_normal:'清点钱袋',bal_full:'钱袋满溢'};
function startAction(f,src,demand,seg){
  var pool=poolOf(f);
  anim.actSeg=(seg&&pool.indexOf(seg)>=0)?seg:pool[Math.floor(Math.random()*pool.length)];
  anim.actFrames=0;anim.actFurn=f;anim.actSrc=src||'ai';anim.actDemand=!!demand;
  // 指挥的持续类动作（坐/玩电脑/刷手机/睡）→ 进入持续状态（一直做，随机事件，慢慢放松）；自主的单次做完即止
  var isLoop=(anim.actSrc==='human'&&CONT_SEGS[anim.actSeg]);
  if(isLoop){
    var now=Date.now();
    loopState={f:f,seg:anim.actSeg,startAt:now,nextEvAt:now+5000+Math.random()*9000,moodClock:0,gainClock:0};
    document.getElementById('prog').style.display='none';   // 持续活动不显示进度条
    document.getElementById('loopBadge').classList.add('on');
    document.getElementById('loopName').textContent=ACT_CN[anim.actSeg]||anim.actSeg;
  }
  var tag=isLoop?'<span style="color:#ff9d5c">[持续中]</span>':(anim.actSrc==='human'?'<span style="color:#ff9d5c">[指挥]</span>':(demand?'<span style="color:#ffd479">[需求]</span>':'<span style="color:#7fd1ff">[自主]</span>'));
  if(!isLoop){document.getElementById('prog').style.display='block';document.getElementById('progfill').style.width='0%';}
  setAct('在 <span class="on">'+f.name+'</span> · <span class="on">'+(ACT_CN[anim.actSeg]||anim.actSeg)+'</span> 中… '+tag);
  log('在 '+f.name+'：'+(ACT_CN[anim.actSeg]||anim.actSeg)+'…'+(isLoop?'（一直持续：偶尔遇到随机小事件，没事就慢慢放松涨心情；有需求或你喊停才结束）':''),anim.actSrc);
}
function finishAction(){
  var f=anim.actFurn,src=anim.actSrc||'ai',demand=anim.actDemand,seg=anim.actSeg;
  anim.actSeg=null;anim.actFrames=0;anim.actFurn=null;anim.actSrc='ai';anim.actDemand=false;
  document.getElementById('prog').style.display='none';
  if(f)applyFurn(f,src,seg);
  // 注：持续类活动（坐/玩电脑/刷手机/睡）不会走到这里——animTick 里已拦截，交给 loopTick 处理
  // 非持续的玩电脑 / 刷手机（自主单次）：随机小事件，不再固定涨心情
  if(seg&&LEISURE[seg]&&f&&!(loopState&&loopState.f===f))leisureEvent(seg,f);
  if(src==='human'){
    autoMode='AUTONOMOUS';
    log('指令完成，回到自主模式','sys');
  }
  // 需求插队完成的动作不占日程步数；11 步走完即结算当天，并自动进入下一天，循环生活
  if(!demand&&src!=='human'){
    aiStep++;
    if(aiStep>=AI_SCRIPT.length){
      COUNTERS.days++;
      if(redHit){COUNTERS.cleanDays=0;log('第 '+COUNTERS.days+' 天有状态告急，连续无告急中断','sys');}
      else{COUNTERS.cleanDays++;log('第 '+COUNTERS.days+' 天五项全程未告急 · 连续 '+COUNTERS.cleanDays+' 天','sys');}
      redHit=false;
      checkAch();
      var _lastStep=aiStep;aiStep=AI_SCRIPT.length-1;   // 日记里记为当天第 11 步
      pushEvent('第 '+COUNTERS.days+' 天结束','11 步日程完成 · 自动开始新的一天','sys');
      aiStep=_lastStep;
      log('第 '+COUNTERS.days+' 天结束，继续新的一天…','sys');
      aiStep=0;dayDone=false;   // 循环：不停摆，接着自己过日子
    }
  }
  rollEvent();
  updateAutoUI();autoSave();
  setAct('刚在 <span class="on">'+(f?f.name:'别处')+'</span> 忙完，第 '+(COUNTERS.days+1)+' 天 · 继续过日子…');
}
// 持续活动心跳（每秒调用一次）：需求打断 / 随机事件 / 没事缓慢涨心情 / 慢慢回精力
// 注意：没有"到点自结束"——它可以一直持续，只有需求告急或用户手动才结束
function loopTick(sec){
  if(!loopState||!loopState.f)return;
  var f=loopState.f,seg=loopState.seg,nm=ACT_CN[seg]||seg,now=Date.now();
  // ① 需求告急打断（进入 6 秒后才允许，避免刚坐下就被打断）：饿了去吃、渴了喝水…
  if(now-(loopState.startAt||now)>6000){
    var urg=mostUrgentNeed();
    if(urg){
      var ukey=urg.k;
      needCool[ukey]=now+15000;   // 冷却保护：避免派发到的动作（如睡觉）又立刻被同一需求打断
      cancelLoop(false,NEED_LABEL[ukey]||'有需求');
      log('持续「'+nm+'」被打断：'+(NEED_LABEL[ukey]||ukey)+'，先去处理需求','ai');
      setTimeout(function(){dispatchNeed(ukey);},420);
      return;
    }
  }
  // ② 随机事件：到了随机时刻弹一个（玩电脑/刷手机用消遣事件池，坐/睡用休憩事件池）
  if(now>=loopState.nextEvAt){
    loopState.nextEvAt=now+9000+Math.random()*12000;   // 下次随机 9~21 秒
    loopEvent(seg,f);
  }
  // ③ 没事就缓慢涨心情：每累计 6 秒 +1
  loopState.moodClock=(loopState.moodClock||0)+sec;
  if(loopState.moodClock>=6){loopState.moodClock-=6;clampStat('mood',stats.mood+1);updateStats();}
  // ④ 主收益：每 5 秒给一点（睡眠回精力等）
  loopState.gainClock=(loopState.gainClock||0)+sec;
  if(loopState.gainClock>=5){loopState.gainClock-=5;var g=CONT_GAIN[seg]||{};
    Object.keys(g).forEach(function(k){clampStat(k,stats[k]+g[k]);});updateStats();}
}
// 持续期间的随机小事件：有喜有忧，不再固定涨心情
var CONT_EV={
  sit_hum:[{ic:'🎵',t:'哼歌哼美了',d:'越哼越开心',mood:4},{ic:'😌',t:'坐着发了会呆',d:'脑子里放空',mood:2},
           {ic:'😪',t:'坐久了有点困',d:'换个姿势歇了歇',mood:-2,energy:-2},{ic:'🌤️',t:'晒到一缕阳光',d:'暖洋洋的',mood:3}],
  sleep_nap:[{ic:'😴',t:'睡得正香',d:'做了个好梦',mood:5,energy:3},{ic:'🛌',t:'翻了个身',d:'睡得很踏实',mood:2,energy:2},
             {ic:'💤',t:'被人声吵醒',d:'又迷迷糊糊睡去',mood:-3,energy:-1}],
  pc_game:[{ic:'🎮',t:'这局赢了',d:'打得漂亮',mood:7},{ic:'😤',t:'连跪好几把',d:'气得想摔手柄',mood:-6},
           {ic:'🤣',t:'队友太搞笑了',d:'笑到肚子疼',mood:8},{ic:'😮‍💨',t:'打久了眼睛累',d:'揉了揉眼',mood:-3,energy:-3},
           {ic:'🏆',t:'打出高光操作',d:'自己都惊了',mood:9},{ic:'😐',t:'匹配到无聊局',d:'没啥意思',mood:-2}],
  pc_code:[{ic:'💡',t:'Bug 终于解决了',d:'成就感满满',mood:8},{ic:'😖',t:'又冒出新 Bug',d:'debug 到头大',mood:-6,energy:-3},
           {ic:'🎉',t:'代码一次跑通',d:'难得顺利',mood:7},{ic:'🥱',t:'盯屏太久',d:'脖子有点酸',mood:-3,energy:-3}],
  phone_scroll:[{ic:'😄',t:'刷到有意思的',d:'看得很开心',mood:6},{ic:'🤣',t:'笑到停不下来',d:'一个视频看了好久',mood:8},
           {ic:'😐',t:'刷久了有点无聊',d:'没啥特别收获',mood:-3},{ic:'😮‍💨',t:'信息太多有点累',d:'放下歇了会儿',mood:-5,energy:-3}]
};
function loopEvent(seg,f){
  var pool=CONT_EV[seg]||CONT_EV.sit_hum;
  var e=pool[Math.floor(Math.random()*pool.length)];
  if(e.mood)clampStat('mood',stats.mood+e.mood);
  if(e.energy)clampStat('energy',stats.energy+e.energy);
  updateStats();
  showToast(e.ic,(ACT_CN[seg]||'消遣')+' · '+e.t,e.d+(e.mood>0?' · 心情 +'+e.mood:(e.mood<0?' · 心情 '+e.mood:'')),false);
  pushEvent((ACT_CN[seg]||'消遣')+'：'+e.t,e.d,'event');
  log(e.ic+' '+(ACT_CN[seg]||'消遣')+'：'+e.t+' · '+e.d,'event');
  maybeNoteLife('loop_'+e.t,e.t,e.d,'ai',0.3);
  autoSave();
}

// ===== 环境叙事心跳：状态告急 + 时间氛围，每秒调用，偶发才写日记 =====
var alertFired={};        // 各类状态告急本轮是否已记（避免持续低位刷屏）
var timeEvFired={};       // 时间氛围事件：每个时段每类只记一次
function ambientTick(sec){
  // ① 状态告急：首次跌破警戒线时记一条，恢复后可再次触发
  var alerts=[
    {k:'hunger',id:'hungry',th:28},{k:'thirst',id:'thirsty',th:28},
    {k:'energy',id:'sleepy',th:24},{k:'hygiene',id:'dirty',th:24},
    {k:'mood',id:'blue',th:26}
  ];
  alerts.forEach(function(a){
    if(stats[a.k]<a.th&&!alertFired[a.k]){
      alertFired[a.k]=true;
      var e=EV_BY_ID[a.id];if(e)applyEvent(e);
    }else if(stats[a.k]>a.th+18){alertFired[a.k]=false;}   // 回到安全区，允许下次再告急
  });
  // ② 时间氛围：进入新时段时，小概率触发一条对应氛围（有时段的"生活感"）
  var ph=phaseIndex();
  var map={0:'morning',2:'mealtime',4:'dusk',6:'midnight'};
  var id=map[ph];
  if(id&&!timeEvFired[ph]&&Math.random()<0.06){   // 每个时段约 6% 概率触发一次
    timeEvFired[ph]=true;
    var e2=EV_BY_ID[id];if(e2)applyEvent(e2);
  }
  if(id===undefined)timeEvFired={};   // 切到白天工作时段，清空以便下次黄昏再触发
  // ③ 情绪：一种心情稳定持续 90 秒以上，才稀疏记一条进日记（同一情绪 10 分钟内不重复）
  var MOOD_WORDS={'开心':'心里暖洋洋的，做什么都轻快。','有点低落':'闷闷的，提不太起劲。','烦躁':'心里有点烦，想安静会儿。','困倦':'眼皮有点沉，想眯一会儿。'};
  var curMood=personaMood;
  if(MOOD_WORDS[curMood]){
    if(moodDiaryTrack.mood!==curMood){moodDiaryTrack.mood=curMood;moodDiaryTrack.since=Date.now();}
    else if(Date.now()-moodDiaryTrack.since>90000){
      var mk='mood_'+curMood;
      if(moodDiaryTrack.lastKey!==mk||Date.now()-(OCCASION_COOL[mk]||0)>600000){
        moodDiaryTrack.lastKey=mk;
        noteOccasion(mk,'心情：'+curMood,MOOD_WORDS[curMood],'ai',1);
      }
    }
  }else{moodDiaryTrack.mood='';moodDiaryTrack.since=Date.now();}
}
// ===== 家具：每组可独立旋转 =====
var loader=new THREE.GLTFLoader();
var pickables=[], FURN_BY_ID={};
// 只拾取当前查看楼层的家具：隐藏楼层（如一楼视角看二楼）的家具不能被点到
function activePickFloor(){
  if(typeof building!=='undefined'&&building)return bmFloor;
  return viewFloor;
}
function pickVisible(hits){
  for(var i=0;i<hits.length;i++){
    var f=hits[i].object.userData.furn;
    if(f&&((f.floor||0)===activePickFloor()))return f;
  }
  return null;
}
function glbToArrayBuffer(dataUrl){var b=atob(dataUrl.split(',')[1]),arr=new Uint8Array(b.length);
  for(var i=0;i<b.length;i++)arr[i]=b.charCodeAt(i);return arr.buffer;}
var CEIL_Y=2.0;   // 天花板高度（墙高 2，中心 y=1）
function isCeilingLamp(f){return !!f&&/^pendantLight/.test(f.id);}   // 吊灯：挂在天花板
// 家具高度压缩：除床、沙发外，模型 y 方向统一压到 72%（宽深不变，只降高度）
var FURN_HK=0.72;
var PENDANT_HK=0.42;   // 吊灯专用垂直压缩：原杆太长垂到人物头顶，压到 42% 让灯底抬到头顶附近（宽深不变，只缩短垂下的杆）
function isTallKeep(f){var id=f&&(f.baseId||f.id);return id==='bed'||id==='sofa';}
function furnH(f){return isTallKeep(f)?f.h:f.h*FURN_HK;}
// 家具所在楼层的地面高度：floor=0 一楼 / floor=1 二楼
// 家具落脚高度：楼板顶面（二楼地板盒中心 H+0.06、高 0.12，顶面 H+0.12），避免家具陷进地板
function floorTop(f){return (((f&&f.floor)||0)*(SHELL_CFG.levelH||2.0))+(((f&&f.floor)||0)?0.12:0);}
function floorBase(f){return floorTop(f);}
function pendantBoxH(){return 1.2*PENDANT_HK;}   // 吊灯压缩后的装箱高度（约 0.66），供光源跟随
function lampY(f){var fb=floorBase(f);return (isCeilingLamp(f)?(CEIL_Y-pendantBoxH()+0.05):Math.max(0.95,furnH(f)*0.92))+fb;}   // 光源高度：吊灯灯罩内，落灯跟随压缩后的灯体；二楼家具整体抬高一层

function buildFurnNode(f){
  FURN_BY_ID[f.id]=f;if(typeof f.rot!=='number')f.rot=0;
  var g=new THREE.Group();g.position.set(f.x,floorBase(f),f.z);room.add(g);f.node=g;
  var ph=Math.max(furnH(f),0.7);
  var pb=new THREE.Mesh(new THREE.BoxGeometry(f.w*0.95,ph,f.d*0.95),new THREE.MeshBasicMaterial({visible:false}));
  // 吊灯：碰撞盒抬到天花板下方，跟随灯体
  pb.position.y=isCeilingLamp(f)?(CEIL_Y-ph/2):ph/2;pb.userData.furn=f;g.add(pb);pickables.push(pb);
  var modelKey=f.baseId||f.id;   // 同名副本（xxx#2）共用原型的 GLB
  if(f.model&&GLB_DATA[modelKey]){
    loader.parse(glbToArrayBuffer(GLB_DATA[modelKey]),'',function(gltf){
      var model=gltf.scene;model.traverse(function(o){
        if(o.isMesh){
          o.frustumCulled=false;
          if(!o.geometry.getAttribute('normal'))o.geometry.computeVertexNormals();
          if(o.material){o.material.side=THREE.DoubleSide;}
          o.castShadow=true;o.receiveShadow=true;
        }
      });
      model.updateMatrixWorld(true);
      var bb=new THREE.Box3().setFromObject(model),sz=bb.getSize(new THREE.Vector3());
      // 等比装箱后，对非床/沙发家具单独压缩 y（宽深不变，只降高度）；吊灯保持贴天花板由 ly 控制
      var s=Math.min(f.w/(sz.x||1),f.h/(sz.y||1),f.d/(sz.z||1));
      model.scale.multiplyScalar(s);
      if(!isTallKeep(f)&&!isCeilingLamp(f))model.scale.y*=FURN_HK;
      if(isCeilingLamp(f))model.scale.y*=PENDANT_HK;   // 吊灯：只缩短垂下的杆，宽深不变，灯底抬高不挡头
      model.updateMatrixWorld(true);
      var bb2=new THREE.Box3().setFromObject(model),c=bb2.getCenter(new THREE.Vector3());
      // 吊灯：默认模型底部贴地；抬高到让灯罩顶部接近天花板（灯体下缘随压缩抬高）
      var ly=isCeilingLamp(f)?(CEIL_Y-(bb2.max.y-bb2.min.y)-0.05):-bb2.min.y;
      model.position.set(-c.x,ly,-c.z);g.add(model);
    },function(err){console.warn('GLB fail',f.id,err.message);placeholderIn(g,f,0xff8a6a);});
  }else placeholderIn(g,f,f.room==='kitchen'?0x7fd1ff:f.room==='bathroom'?0x8ad0e0:f.room==='living'?0xffcf8a:f.room==='bedroom'?0xc9a3ff:0x9fe3b8);
}
FURN.forEach(buildFurnNode);
// 坐卧动作时让家具半透明：克隆材质（不动共享 GLB 材质），记原值便于还原
var sitGhostFurn=null;
function setFurnGhost(f,on){
  if(!f||!f.node)return;
  f.node.traverse(function(o){
    if(!o.isMesh||!o.material)return;
    if(on){
      if(!o.userData._ghostMat){
        o.userData._ghostMat=o.material;
        o.userData._ghostOp=o.material.opacity;
        o.userData._ghostTr=o.material.transparent;
        o.userData._ghostDW=o.material.depthWrite;
        o.material=o.material.clone();
      }
      o.material.transparent=true;o.material.opacity=Math.min(o.userData._ghostOp,0.26);
      o.material.depthWrite=false;o.material.needsUpdate=true;
    }else if(o.userData._ghostMat){
      o.material.dispose();o.material=o.userData._ghostMat;
      o.material.opacity=o.userData._ghostOp;o.material.transparent=o.userData._ghostTr;
      o.material.depthWrite=o.userData._ghostDW;o.material.needsUpdate=true;
      delete o.userData._ghostMat;
    }
  });
}

// ===== 装修可选库：家具总览 = 新增家具 + 全部原有家具，点选即生成实例（可无限添加）=====
var LIB_BY_ID={};
LIB_FURN.forEach(function(d){LIB_BY_ID[d.id]=d;});
// 原有家具并入总览：几何/图标取自身，动作取 ACT_POOL，持续/效果按原语义推断
BASE_LIB.forEach(function(b){
  if(LIB_BY_ID[b.id])return;
  var acts=(ACT_POOL[b.id]||['idle_breath']).slice();
  var cont=acts.some(function(s){return CONT_SEGS[s];});
  LIB_BY_ID[b.id]={id:b.id,name:b.name,room:b.room,w:b.w,d:b.d,h:b.h,
    acts:acts,cont:cont,rest:{},flag:b.flag||'',model:true,base:true};
});
function isLibFurn(f){return !!(f&&f.lib);}
var ROOM_CELLS={kitchen:[[0,3],[0,2]],bathroom:[[0,3],[3,5]],living:[[4,7],[0,5]],
                bedroom:[[8,11],[0,2]],balcony:[[8,11],[3,5]]};
function findFreeCell(room,floor){
  floor=(typeof floor==='number')?floor:curFloor;
  var rg=ROOM_CELLS[room]||ROOM_CELLS.living,b=buildBlocked(floor);
  var gx0=rg[0][0],gx1=rg[0][1],gz0=rg[1][0],gz1=rg[1][1];
  var cands=[];
  for(var x=gx0;x<=gx1;x++)for(var z=gz0;z<=gz1;z++){
    if(b[x][z])continue;
    if(floor===1&&!upperCellPresent(x,z))continue;   // 二楼只放在有楼板、没拆掉的格上
    cands.push([x,z]);
  }
  if(!cands.length)return null;
  // 优先靠墙、远离角色当前格（减少堵路）
  var cgx=Math.round(spr.position.x+5.5),cgz=Math.round(spr.position.z+2.5);
  cands.sort(function(a,c){
    var sa=Math.abs(a[0]-cgx)+Math.abs(a[1]-cgz),sc=Math.abs(c[0]-cgx)+Math.abs(c[1]-cgz);
    return sc-sa;
  });
  return cands[0]?{gx:cands[0][0],gz:cands[0][1]}:null;   // 统一返回 {gx,gz}，与 pos 分支一致
}
function spawnLibFurn(id,pos,silent,floor){
  var d=LIB_BY_ID[id];if(!d)return null;
  // 允许同种家具反复添加：生成唯一实例 id（roundTable / roundTable#2 / #3 …）
  var uid=id,n=2;while(FURN_BY_ID[uid])uid=id+'#'+(n++);
  var fl=(typeof floor==='number')?floor:viewFloor;   // 新家具放到当前查看的楼层
  var cell=pos?{gx:pos[0],gz:pos[1]}:findFreeCell(d.room,fl);
  if(!cell){if(!silent)log('这层放不下「'+d.name+'」了，先挪开些家具','sys');return null;}
  var f={id:uid,baseId:d.id,name:d.name,room:d.room,x:cell.gx-5.5,z:cell.gz-2.5,w:d.w,d:d.d,h:d.h,
         floor:fl,model:true,rot:0,lib:true,acts:d.acts.slice(),cont:d.cont,rest:d.rest,flag:d.flag};
  FURN.push(f);buildFurnNode(f);
  if(typeof markShadowDirty==='function')markShadowDirty();
  if(d.flag==='lamp')addFurnLamp(f);
  if(!silent){log('已从家具库添加「'+d.name+'」，点它可拖动/旋转','human');
    setAct('已添加 <span class="on">'+d.name+'</span> · 拖到合适位置，或点「移除」','sys');}
  return f;
}
function removeLibFurn(f,silent){
  if(!f)return;
  var i=FURN.indexOf(f);if(i>=0)FURN.splice(i,1);
  delete FURN_BY_ID[f.id];
  if(f.lamp&&f.lamp.light)scene.remove(f.lamp.light);
  if(f.lamp&&f.lamp.bulb)room.remove(f.lamp.bulb);
  pickables=pickables.filter(function(p){return p.userData.furn!==f;});
  if(f.node)room.remove(f.node);
  if(typeof markShadowDirty==='function')markShadowDirty();
  if(editing===f){editing=null;showEditCells(null);}
  if(!silent){renderLibPanel();log('已移除「'+f.name+'」','sys');}
  // 编辑态删除先不写存档，等「保存」再写，保证「取消」能还原；读档清理(silent)也不写
  if(!editing&&!silent)autoSave();
}
function addFurnLamp(f){
  var pl=new THREE.PointLight(0xffc46b,0,8,2);pl.position.set(f.x,lampY(f),f.z);scene.add(pl);
  var bulb=new THREE.Mesh(new THREE.SphereGeometry(0.09,12,10),new THREE.MeshBasicMaterial({color:0x33291a}));
  bulb.material.userData.noTint=true;bulb.position.set(f.x,lampY(f),f.z);room.add(bulb);
  // manual: null=跟随昼夜自动 / true|false=手动临时覆盖（切时段自动清除）
  f.lamp={light:pl,bulb:bulb,on:false,manual:null};
}
// 天黑判定：夜(5)/深夜(6) 自动亮，清晨~黄昏自动灭
function lampAutoOn(){return phaseIndex()>=5;}
// 实际亮灭：手动覆盖优先，否则跟随昼夜
function lampEffective(f){
  var m=f.lamp.manual;
  return (m===true||m===false)?m:lampAutoOn();
}
function toggleFurnLamp(f){
  if(!f.lamp)addFurnLamp(f);
  var on=!lampEffective(f);
  f.lamp.on=on;
  f.lamp.manual=on;   // 手动点一下→临时覆盖到下次天色变化
  // 立即生效，不等下一帧 tickDaylight
  f.lamp.light.intensity=(on&&!blackout)?3.4:0;
  var _lg=on?1:0.2;f.lamp.bulb.material.color.setRGB(_lg,_lg*0.82,_lg*0.55);
  log((on?'点亮':'熄灭')+'了'+f.name+'（手动，切时段后恢复自动）','human');
  pushEvent(f.name+(on?'：灯亮了':'：灯灭了'),on?'暖光亮起':'灯光熄灭','human');
  setAct((on?'💡 '+f.name+'亮了':'🌑 '+f.name+'灭了')+' · 角色在 <span class="on">待机</span> …');
}
function placeholderIn(g,f,color){
  var fh=furnH(f);
  var bb=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(f.w*0.9,fh,f.d*0.9)),
    new THREE.LineDashedMaterial({color:color,dashSize:0.12,gapSize:0.08,transparent:true,opacity:0.85}));
  bb.computeLineDistances();bb.position.y=fh/2;g.add(bb);
  var solid=new THREE.Mesh(new THREE.BoxGeometry(f.w*0.9,fh,f.d*0.9),flatMat(color,{transparent:true,opacity:0.16}));
  solid.position.y=fh/2;g.add(solid);
}
function rotateFurn(f,deg){
  if(!f||!f.node)return;
  f.rot=(f.rot+deg+360)%360;f.node.rotation.y=f.rot*Math.PI/180;
  var movedOut=false;
  // 旋转后若角色正卡在该家具的新占格里，就近挪到相邻空格
  if(!target){
    var cgx=Math.round(spr.position.x+5.5),cgz=Math.round(spr.position.z+2.5);
    if(furnCells(f).some(function(c){return c[0]===cgx&&c[1]===cgz;})){
      var b=buildBlocked();
      for(var dx=-2;dx<=2&&!movedOut;dx++)for(var dz=-2;dz<=2&&!movedOut;dz++){
        var nx=cgx+dx,nz=cgz+dz;
        if((!dx&&!dz)||nx<0||nx>=12||nz<0||nz>=6||b[nx][nz])continue;
        spr.position.set(nx-5.5,0.95,nz-2.5);sh.position.set(nx-5.5,0.03,nz-2.5);movedOut=true;
      }
    }
  }
  if(editing===f){showEditCells(f);updateHud();}
  log('旋转 '+f.name+' → '+f.rot+'°'+(movedOut?'（角色已让开）':''));
}
// 家具占格（考虑旋转后的 AABB）
function furnCells(f){
  var a=f.rot*Math.PI/180,c=Math.abs(Math.cos(a)),s=Math.abs(Math.sin(a));
  var hw=c*f.w/2+s*f.d/2, hd=s*f.w/2+c*f.d/2, cells=[];
  for(var x=0;x<12;x++)for(var z=0;z<6;z++){
    var wx=x-5.5,wz=z-2.5;
    if(Math.abs(wx-f.x)<=hw+0.02&&Math.abs(wz-f.z)<=hd+0.02)cells.push([x,z]);
  }
  return cells;
}

// ===== 网格寻路：家具占格 + 隔断墙（只走门洞）=====
// floor 省略时按人物当前楼层；寻路只看同层家具，避免一楼家具挡住二楼的人
function buildBlocked(floor){
  if(typeof floor!=='number')floor=curFloor;
  var b=[];for(var x=0;x<12;x++){b[x]=[];for(var z=0;z<6;z++)b[x][z]=false;}
  FURN.forEach(function(f){if(((f.floor||0))!==floor)return;furnCells(f).forEach(function(c){b[c[0]][c[1]]=true;});});
  // 二楼没楼板的格不可站立（挑空 / 被拆掉），但楼梯口是上下楼落脚点、保持可站立
  if(floor===1){
    for(var gx=0;gx<12;gx++)for(var gz=0;gz<6;gz++)
      if(!upperCellPresent(gx,gz)&&!stairHoleCell(gx,gz))b[gx][gz]=true;
  }
  return b;
}
function edgeOK(x,z,nx,nz,floor){
  // 门洞可通行、窗洞不可通行：墙段之间的空隙未必都是门，必须排除标记为窗(win:true)的开口。
  // 相邻格边界上若有墙段覆盖则不可通行（外墙由网格边界自然拦截）。
  // 二楼用 upperWalls / upperOpenings（建造模式在 2F 画的墙），一楼用默认墙段。
  var walls=(floor===1?(SHELL_CFG.upperWalls||[]):(SHELL_CFG.walls||[])),mz=z-2.5,mx=x-5.5;
  var ops=(SHELL_CFG.openings||[]);   // 一楼/二楼开口都存这里，用 op.floor 区分；窗洞下面按 win 标记拦截
  if(nx!==x){
    var bx=Math.min(x,nx)-5.0;   // 两格之间的 x 边界
    for(var i=0;i<walls.length;i++){var w=walls[i];
      if(w.w>=w.d)continue;       // 只看沿 z 的竖直墙
      if(Math.abs(w.x-bx)<0.26&&mz>w.z-w.d/2-0.06&&mz<w.z+w.d/2+0.06)return false;}
    // 窗洞：沿 z 的竖窗(w 为厚度、d 为跨度)盖住该边界 → 挡住通行
    for(var oi=0;oi<ops.length;oi++){var wop=ops[oi];
      if(!wop.win||((wop.floor||0)!==floor)||wop.w>=wop.d)continue;
      if(Math.abs(wop.x-bx)<0.30&&mz>wop.z-wop.d/2-0.06&&mz<wop.z+wop.d/2+0.06)return false;}
  }
  if(nz!==z){
    var bz=Math.min(z,nz)-2.0;   // 两格之间的 z 边界
    for(var k=0;k<walls.length;k++){var q=walls[k];
      if(q.d>=q.w)continue;       // 只看沿 x 的水平墙
      if(Math.abs(q.z-bz)<0.26&&mx>q.x-q.w/2-0.06&&mx<q.x+q.w/2+0.06)return false;}
    // 窗洞：沿 x 的横窗(d 为厚度、w 为跨度)盖住该边界 → 挡住通行
    for(var ok=0;ok<ops.length;ok++){var hop=ops[ok];
      if(!hop.win||((hop.floor||0)!==floor)||hop.d>=hop.w)continue;
      if(Math.abs(hop.z-bz)<0.30&&mx>hop.x-hop.w/2-0.06&&mx<hop.x+hop.w/2+0.06)return false;}
  }
  return true;
}
function findPath(sx,sz,tx,tz,blocked,floor){
  if(typeof floor!=='number')floor=curFloor;
  var q=[[sx,sz]],prev={},key=function(x,z){return x+','+z;};
  prev[key(sx,sz)]=null;
  while(q.length){
    var cur=q.shift(),cx=cur[0],cz=cur[1];
    if(cx===tx&&cz===tz){
      var path=[],k=key(cx,cz);
      while(k){var p=k.split(',').map(Number);path.unshift({x:p[0]-5.5,z:p[1]-2.5,gx:p[0],gz:p[1]});k=prev[k];}
      return path;
    }
    [[1,0],[-1,0],[0,1],[0,-1]].forEach(function(d){
      var nx=cx+d[0],nz=cz+d[1];
      if(nx<0||nx>=12||nz<0||nz>=6)return;
      if(blocked[nx][nz]||!edgeOK(cx,cz,nx,nz,floor))return;
      var nk=key(nx,nz);
      if(prev[nk]!==undefined)return;
      prev[nk]=key(cx,cz);q.push([nx,nz]);
    });
  }
  return null;
}
// 贴墙惩罚：隔断墙 x=±2（格中心 x=-1.5/1.5 距墙0.5）、z=0（格中心 z=-0.5/0.5 距墙0.5）
// 外墙 x=±6、z=-3 同理。角色半宽0.95，这些格会插进墙里，尽量不选。
function wallPenalty(gx,gz){
  var wx=gx-5.5,wz=gz-2.5,pen=0,walls=SHELL_CFG.walls||[];
  for(var i=0;i<walls.length;i++){var w=walls[i];
    var dx=Math.max(Math.abs(wx-w.x)-w.w/2,0),dz=Math.max(Math.abs(wz-w.z)-w.d/2,0);
    if(Math.sqrt(dx*dx+dz*dz)<0.95)pen+=60;}
  return pen;
}
// 坐/躺类家具：动作发生在家具格上（沙发/床/各类椅子/马桶）；其余站家具旁
var ON_FURN={chairL:1,chairR:1,pcChair:1,sofa:1,armchair:1,bed:1,toilet:1};
function isOnFurn(f){return !!(f&&(ON_FURN[f.id]||(f.lib&&f.flag==='on')));}
function cloneBlocked(src){
  var b=[];for(var x=0;x<12;x++){b[x]=[];for(var z=0;z<6;z++)b[x][z]=src[x][z];}return b;
}
// 三级降级寻路：家具乱摆堵门时仍能到达目标，不再卡在门外
//  L0 正常（家具阻挡）→ L1 忽略挡路家具 → L2 忽略全部家具（只守墙门洞）
function pathWithFallback(sx,sz,tx,tz,blocked,freeCells,floor){
  var p=findPath(sx,sz,tx,tz,blocked,floor);
  if(p)return {path:p,soft:0};
  // L1：在起点到终点的直线上，尝试放行沿途挡路家具格后重试
  var b1=cloneBlocked(blocked);
  if(freeCells)freeCells.forEach(function(c){b1[c[0]][c[1]]=false;});
  p=findPath(sx,sz,tx,tz,b1,floor);
  if(p)return {path:p,soft:1};
  // L2：忽略所有家具碰撞，仅保留隔断墙/外墙门洞约束 edgeOK
  var b2=[];for(var x=0;x<12;x++){b2[x]=[];for(var z=0;z<6;z++)b2[x][z]=false;}
  if(floor===1)for(var gx=0;gx<12;gx++)for(var gz=0;gz<6;gz++)if(!upperCellPresent(gx,gz)&&!stairHoleCell(gx,gz))b2[gx][gz]=true;
  p=findPath(sx,sz,tx,tz,b2,floor);
  return p?{path:p,soft:2}:null;
}
function chooseStand(f,blocked,floor,from){
  floor=(typeof floor==='number')?floor:(f.floor||0);
  var fx=Math.round(f.x+5.5),fz=Math.round(f.z+2.5);
  var sx=from?from[0]:Math.round(spr.position.x+5.5),sz=from?from[1]:Math.round(spr.position.z+2.5);
  if(isOnFurn(f)){
    // 放行该家具自身占格，让角色能走到家具格上做动作；其他家具/墙仍阻挡
    var b2=cloneBlocked(blocked),cells=furnCells(f);
    cells.forEach(function(c){b2[c[0]][c[1]]=false;});
    cells.sort(function(a,b){return (Math.abs(a[0]-fx)+Math.abs(a[1]-fz))-(Math.abs(b[0]-fx)+Math.abs(b[1]-fz));});
    var onBest=null;
    cells.forEach(function(c){
      var r=pathWithFallback(sx,sz,c[0],c[1],b2,cells,floor);
      if(r&&(!onBest||r.path.length<onBest.path.length))onBest={cell:[c[0],c[1]],path:r.path,score:r.path.length,on:true,soft:r.soft};
    });
    if(onBest)return onBest;
    // 家具格都不可达则退回旁边站位
  }
  var best=null;
  for(var dx=-2;dx<=2;dx++)for(var dz=-2;dz<=2;dz++){
    if(!dx&&!dz)continue;
    var gx=fx+dx,gz=fz+dz;
    if(gx<0||gx>=12||gz<0||gz>=6)continue;
    if(blocked[gx][gz]&&!isOnFurn(f))continue; // L0 站点被占则跳过，交给降级
    var r=pathWithFallback(sx,sz,gx,gz,blocked,null,floor);
    if(!r)continue;
    var p=r.path;
    // 优先紧贴家具（曼哈顿距离小），但重罚贴墙格（角色精灵半宽0.95，贴墙会穿模）
    var score=(Math.abs(gx-fx)+Math.abs(gz-fz))*100+p.length+wallPenalty(gx,gz)+r.soft*1000;
    if(!best||score<best.score)best={cell:[gx,gz],path:p,score:score,on:false,soft:r.soft};
  }
  return best;
}

// ===== 相机 =====
var camera=new THREE.OrthographicCamera(-1,1,1,-1,0.1,200);
var HALF=5.2,el=58,az=18,zoom=1;
var camTarget=new THREE.Vector3(0,0.4,0);   // 看向的点（预设机位可平移）
var camAim=null;   // 缓动目标：{el,az,zoom,tx,ty,tz}
// 预设机位：全屋 + 四区；不同朝向给出最适合观察的角度
var VIEWS={
  all:    {name:'全屋',  el:58,az:18, zoom:1,   tx:0,   ty:0.4,tz:0},
  kitchen:{name:'厨房',  el:52,az:8,  zoom:1.85,tx:-4.2,ty:0.4,tz:-1.4},
  living: {name:'客厅',  el:55,az:22, zoom:1.7, tx:0,   ty:0.4,tz:0.2},
  bedroom:{name:'卧室',  el:54,az:28, zoom:1.9, tx:4.2, ty:0.4,tz:-1.6}
};
function goView(key){
  if(camLocked())return;
  var v=VIEWS[key];if(!v)return;
  camAim={el:v.el,az:v.az,zoom:v.zoom,tx:v.tx,ty:v.ty,tz:v.tz,t0:performance.now()};
  log('机位 → '+v.name,'sys');
}
function tickCamAim(){
  if(!camAim)return;
  var k=0.14,done=true;
  el+=(camAim.el-el)*k;az+=(camAim.az-az)*k;zoom+=(camAim.zoom-zoom)*k;
  camTarget.x+=(camAim.tx-camTarget.x)*k;camTarget.y+=(camAim.ty-camTarget.y)*k;camTarget.z+=(camAim.tz-camTarget.z)*k;
  if(performance.now()-camAim.t0>1200)done=true;   // 兜底：低帧率下也能到位
  if(done){el=camAim.el;az=camAim.az;zoom=camAim.zoom;camTarget.set(camAim.tx,camAim.ty,camAim.tz);camAim=null;}
  updateCam();
}
function updateCam(){
  var e=el*Math.PI/180,a=az*Math.PI/180,d=40;
  camera.position.set(camTarget.x+Math.sin(a)*Math.cos(e)*d,camTarget.y+Math.sin(e)*d,camTarget.z+Math.cos(a)*Math.cos(e)*d);
  camera.lookAt(camTarget);
  var asp=W/H,h=HALF/zoom;camera.left=-h*asp;camera.right=h*asp;camera.top=h;camera.bottom=-h;camera.updateProjectionMatrix();
  updateHud();
}
// 跟随人物：点角色本身切换锁定；缩得很小时指挥做事自动跟随
var followChar=false;
function setFollow(on){
  followChar=!!on;
  var b=document.getElementById('btnFollow');if(b)b.classList.toggle('on',followChar);
  // 锁定跟随时，视角楼层对齐人物所在楼层（一楼视角看二楼人物要先切到二楼再跟随）
  if(followChar&&typeof curFloor!=='undefined'&&typeof viewFloor!=='undefined'&&viewFloor!==curFloor){
    viewFloor=curFloor;
    if(typeof floorYAnim!=='undefined')floorYAnim={to:viewHeight(),t0:performance.now()};
    if(typeof updateFloorBtn==='function')updateFloorBtn();
    if(typeof tickUpperFade==='function')tickUpperFade();
  }
  updateHud();log(followChar?'已锁定跟随人物':'已解除跟随','sys');
}
function toggleDeco(){
  // P1：装修/建造同属一个编辑态，点同一个按钮进出；进入软装不再强制先选家具
  if(editSuiteActive()){exitEditSuite();return;}
  switchEditTab('soft');
}
function hitChar(cx,cy){
  if(editing||!spr.visible)return false;
  var v=spr.position.clone();v.y+=CHAR_H/2;v.project(camera);
  var sx=(v.x+1)/2*W,sy=(-v.y+1)/2*H;
  return Math.hypot(cx-sx,cy-sy)<Math.max(40,38*zoom);
}
// WASD / 方向键平移镜头：沿屏幕方向移动，缩放时速度自适应，房间边界内生效
function tickWASD(){
  if(camAim)return false;   // 角色动作中只锁旋转，平移/缩放照常
  var sx=(keys.d||keys.arrowright?1:0)-(keys.a||keys.arrowleft?1:0);
  var sy=(keys.w||keys.arrowup?1:0)-(keys.s||keys.arrowdown?1:0);
  if(!sx&&!sy)return false;
  if(followChar)setFollow(false);   // 手动平移 = 退出跟随，避免两个逻辑打架
  var a=az*Math.PI/180, step=0.14/Math.max(0.6,zoom);
  camTarget.x=Math.max(-7,Math.min(7,camTarget.x+(sx*Math.cos(a)-sy*Math.sin(a))*step));
  camTarget.z=Math.max(-4.5,Math.min(4.5,camTarget.z+(-sx*Math.sin(a)-sy*Math.cos(a))*step));
  updateCam();return true;
}
function updateHud(){
  var h=document.getElementById('hud');
  // 跟随状态只用左侧「◎ 跟随」胶囊的开启态表达，不再显示任何文字提示
  h.style.display='none';h.innerHTML='';
}
// ===== UI3：抽屉/弹窗开关 + 编辑面板操作 =====
var panelEl=document.getElementById('panel'), settingsEl=document.getElementById('settings');
function togglePanel(force){
  var on=(typeof force==='boolean')?force:!panelEl.classList.contains('on');
  panelEl.classList.toggle('on',on);
  document.getElementById('btnChar').classList.toggle('on',on);
}
function toggleSettings(force){
  var on=(typeof force==='boolean')?force:!settingsEl.classList.contains('on');
  settingsEl.classList.toggle('on',on);
  var _bs=document.getElementById('btnSettings');if(_bs)_bs.classList.toggle('on',on);
  if(on){
    var t=localStorage.getItem(SAVE_KEY),mir=null;
    try{mir=(window.aiBridge&&window.aiBridge.readSaveMirror)?window.aiBridge.readSaveMirror(1):null;}catch(e){}
    document.getElementById('setTime').textContent=(t?'已有存档 · '+stamp()+' 前更新':(mir?'仅有磁盘镜像 · 点「读取存档」恢复':'暂无存档'))+(mir?' · 镜像✓':'');
    var bs=document.getElementById('bridgeStatus');
    if(bs){bs.textContent='桥接状态：'+(bridgeReady()?'✅ 已连接 AI 文件桥接':'○ 本地模式（浏览器/未启用 AI 桥接）');}
  }
}
// 编辑面板：切换家具 / 移动 / 旋转（带明显反馈）
function editPick(id){var f=FURN_BY_ID[id];if(f&&f!==editing){editing=f;showEditCells(f);fxAtFurn(f);setAct('✎ 软装编辑 · <span class="on">'+f.name+'</span> · 拖动换位 / Q E 转向 / Ctrl+Z 撤销');}}
function editMove(dx,dz){if(!editing)return;unifiedSnapshot();moveFurnTo(editing,Math.round(editing.x+5.5)+dx,Math.round(editing.z+2.5)+dz);fxAtFurn(editing);}
function editRotate(deg){if(!editing)return;unifiedSnapshot();rotateFurn(editing,deg);fxAtFurn(editing);}
// 编辑态选中：贴在家具脚下的 3D 地板光圈（真实世界坐标，家具怎么挪都跟随，透视自然）
var selFloor=new THREE.Group();selFloor.visible=false;selFloor.position.y=0.045;
var selRingTex=(function(){
  var c=document.createElement('canvas');c.width=c.height=256;var g=c.getContext('2d'),cx=128,cy=128;
  var glow=g.createRadialGradient(cx,cy,8,cx,cy,122);
  glow.addColorStop(0,'rgba(96,238,255,0.22)');glow.addColorStop(.6,'rgba(56,206,238,0.11)');glow.addColorStop(1,'rgba(56,206,238,0)');
  g.fillStyle=glow;g.fillRect(0,0,256,256);
  g.strokeStyle='rgba(150,246,255,0.5)';g.lineWidth=2;g.beginPath();g.arc(cx,cy,110,0,Math.PI*2);g.stroke();
  g.strokeStyle='rgba(122,241,255,0.95)';g.lineWidth=8;g.lineCap='round';
  for(var i=0;i<4;i++){g.beginPath();g.arc(cx,cy,89,i*Math.PI/2+0.2,(i+1)*Math.PI/2-0.2);g.stroke();}
  g.strokeStyle='rgba(190,252,255,0.55)';g.lineWidth=2;g.setLineDash([6,11]);g.beginPath();g.arc(cx,cy,64,0,Math.PI*2);g.stroke();g.setLineDash([]);
  g.fillStyle='rgba(214,253,255,0.98)';
  for(var k=0;k<4;k++){var a=k*Math.PI/2,tx=cx+Math.cos(a)*89,ty=cy+Math.sin(a)*89;g.save();g.translate(tx,ty);g.rotate(a);g.beginPath();g.moveTo(0,-7);g.lineTo(4.5,0);g.lineTo(0,7);g.lineTo(-4.5,0);g.closePath();g.fill();g.restore();}
  return new THREE.CanvasTexture(c);
})();
(function(){
  var plane=new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.MeshBasicMaterial({map:selRingTex,transparent:true,opacity:0.95,side:THREE.DoubleSide,depthWrite:false}));
  plane.rotation.x=-Math.PI/2;selFloor.add(plane);
  selFloor.userData={plane:plane,flash:0};room.add(selFloor);
})();
// 编辑态选中标记：地板光圈 + 名字标签（标签投影到家具上方）
function updateSelMark(){
  var tag=document.getElementById('editTag'),ft=document.getElementById('floatingTools');
  if(!tag)return;
  if(!editing){
    tag.classList.remove('on');if(selFloor)selFloor.visible=false;
    if(ft)ft.classList.remove('on');return;
  }
  tag.classList.add('on');
  if(selFloor){
    selFloor.visible=true;selFloor.position.set(editing.x,floorBase(editing)+0.045,editing.z);
    var base=Math.max(1.05,Math.max(editing.w||1,editing.d||1)*0.66);
    var fa=Math.max(0,1-(performance.now()-(selFloor.userData.flash||0))/480);
    var t=performance.now();
    var pulse=base*(1+0.05*Math.sin(t/560)+0.18*fa);
    selFloor.scale.set(pulse,1,pulse);
    selFloor.rotation.y+=0.0035;   // 缓慢旋转，让刻度/弧线动起来
    selFloor.userData.plane.material.opacity=0.86+0.12*Math.sin(t/560);
  }
  var v=new THREE.Vector3(editing.x,floorBase(editing)+0.5,editing.z);v.project(camera);
  var sx=(v.x+1)/2*W,sy=(-v.y+1)/2*H;
  tag.style.left=sx+'px';tag.style.top=(sy-56)+'px';
  if(tag.textContent!=='✎ '+editing.name)tag.textContent='✎ '+editing.name;
  if(ft){
    ft.classList.toggle('on',!!softEdit);
    if(softEdit){
      ft.style.left=Math.max(14,Math.min(W-180,sx-4))+'px';
      ft.style.top=Math.max(12,sy-30)+'px';
    }
  }
}
function fxAtFurn(f){
  if(!f)return;
  if(selFloor)selFloor.userData.flash=performance.now();   // 地板光圈闪一下确认操作
  updateSelMark();
}
// 编辑态右下角待机角色：把角色画布镜像画到小窗
var buddyCv=document.getElementById('buddyCv'),buddyCtx=buddyCv.getContext('2d');
function drawBuddy(){buddyCtx.clearRect(0,0,FW,FH);buddyCtx.drawImage(petCv,0,0);}

var dom=renderer.domElement,drag=false,lx=0,ly=0,moved=false,lastLockDown=0;
function camLocked(){return !!target;}
dom.addEventListener('mousedown',function(e){
  if(e.button!==0)return;
  e.preventDefault();
  closeRadial();
  if(e.target.closest&&e.target.closest('#clock,#scenePicker')){/* keep */}else closeScenePicker();
  moved=false;lx=e.clientX;ly=e.clientY;downX=e.clientX;downY=e.clientY;pressing=true;
  closeActMenu();
  // 统一编辑态：软装优先处理放置 / 滴管复制 / 选中拖动，空白处仍可转视角
  if(softEdit){
    if(pendingPlaceId){commitPlace(e.clientX,e.clientY);return;}
    if(furnPickerMode){
      var r0=dom.getBoundingClientRect();
      mouse.x=((e.clientX-r0.left)/r0.width)*2-1;mouse.y=-((e.clientY-r0.top)/r0.height)*2+1;
      ray.setFromCamera(mouse,camera);
      var ph=pickVisible(ray.intersectObjects(pickables,false));
      if(ph){copyFurniture(ph);toggleFurnPicker(false);}else showToast('◈','没吸到家具','点屋里已有的家具试试',false);
      return;
    }
    if(hover){
      if(editing!==hover){unifiedSnapshot();enterEdit(hover);}
      beginFurnDrag(hover,e.clientX,e.clientY);return;
    }
    // 点空白 = 取消当前家具选中（仍留在软装编辑态），然后照常转视角
    if(editing){editing=null;showEditCells(null);dockEditUI(true);updateHud();updateEditSuiteUI();}
    drag=true;dom.classList.add('drag');return;
  }
  drag=true;dom.classList.add('drag');
});
window.addEventListener('mouseup',function(){
  var wasDraggingFurn=draggingFurn&&!!editing;
  pressing=false;draggingFurn=false;
  drag=false;dom.classList.remove('drag');
  if(wasDraggingFurn)fxAtFurn(editing);   // 拖动落位：脉冲反馈，确认新位置
  if(wasDraggingFurn&&typeof markShadowDirty==='function')markShadowDirty();
});
window.addEventListener('mousemove',function(e){
  if(!pressing)return;
  if(draggingFurn&&editing){
    var r=dom.getBoundingClientRect();
    mouse.x=((e.clientX-r.left)/r.width)*2-1;mouse.y=-((e.clientY-r.top)/r.height)*2+1;
    ray.setFromCamera(mouse,camera);
    if(ray.ray.intersectPlane(groundPlane,hitPt)){
      var step=gridStep();
      var wx=Math.round((hitPt.x+dragOffX*step)/step)*step;
      var wz=Math.round((hitPt.z+dragOffZ*step)/step)*step;
      moveFurnToWorld(editing,wx,wz);
    }
    return;
  }
  if(!drag)return;
  var dx=e.clientX-lx,dy=e.clientY-ly;lx=e.clientX;ly=e.clientY;
  if(Math.abs(dx)+Math.abs(dy)>2)moved=true;
  camAim=null;   // 手动接管，打断预设缓动
  az-=dx*0.32;el+=dy*0.28;el=Math.max(18,Math.min(89,el));updateCam();
});
dom.addEventListener('wheel',function(e){e.preventDefault();camAim=null;zoom*=(e.deltaY>0?0.92:1.08);zoom=Math.max(0.4,Math.min(3.2,zoom));updateCam();},{passive:false});
// P1：家具库拖拽放置——拖过场景时实时绿/红预览，松手落位
dom.addEventListener('dragover',function(e){
  if(!pendingPlaceId)return;
  e.preventDefault();
  if(e.dataTransfer)e.dataTransfer.dropEffect='copy';
  updatePlaceGhost(e.clientX,e.clientY);
});
dom.addEventListener('dragleave',function(){clearPlaceGhost();});
dom.addEventListener('drop',function(e){
  if(!pendingPlaceId)return;
  e.preventDefault();commitPlace(e.clientX,e.clientY);
});
window.addEventListener('dragover',function(e){if(pendingPlaceId)e.preventDefault();});
window.addEventListener('drop',function(e){if(pendingPlaceId&&e.target!==dom){e.preventDefault();commitPlace(e.clientX,e.clientY);}});
dom.addEventListener('dblclick',function(){
  if(WALL_MODE==='wallpaper'){exitWallpaper();return;}   // 壁纸态：双击退出（不误触复位视角）
  if(typeof building!=='undefined'&&building)return;goView('all');
});
window.addEventListener('resize',function(){W=stage.clientWidth;H=stage.clientHeight;renderer.setSize(W,H);updateCam();if(typeof wxResize==='function')wxResize();});
updateCam();

// ===== hover / 点击 / 旋转键 =====
var ray=new THREE.Raycaster(),mouse=new THREE.Vector2(),hover=null;
var editing=null,pressing=false,downX=0,downY=0,
    draggingFurn=false,suppressClick=false,dragOffX=0,dragOffZ=0;
var groundPlane=new THREE.Plane(new THREE.Vector3(0,1,0),0),hitPt=new THREE.Vector3();
var editGrid=new THREE.Group();room.add(editGrid);   // 编辑态占格高亮
// UI7：全屋网格（编辑时显示，1 格 = 1 世界单位，与吸附对齐）
// 一楼、二楼各一个独立网格，两层同时显示；不再随视角楼层升降而只显示一层。
var roomGrid=new THREE.GridHelper(12,12,0x6fd6da,0x9fdfe0);
roomGrid.position.set(0,0.035,0);roomGrid.material.transparent=true;roomGrid.material.opacity=0.42;
roomGrid.visible=false;room.add(roomGrid);
var roomGrid2=new THREE.GridHelper(12,12,0x6fd6da,0x9fdfe0);
roomGrid2.position.set(0,(SHELL_CFG.levelH||2.0)+0.12+0.035,0);
roomGrid2.material.transparent=true;roomGrid2.material.opacity=0.42;
roomGrid2.visible=false;room.add(roomGrid2);
// 层高变化（读档/建造改层高）时同步二楼网格高度，并按当前楼层重算显隐。
function syncRoomGrid(){
  if(typeof roomGrid2==='undefined'||!roomGrid2)return;
  roomGrid2.position.y=(SHELL_CFG.levelH||2.0)+0.12+0.035;
  setRoomGridVisible(!!gridShown&&(!!building||!!softEdit));
}
// 网格显隐统一入口：只显示"当前编辑/查看楼层"对应的那一个网格。
// 一楼时绝不显示二楼网格（二楼的一切都不该透出来），切到二楼才显示二楼网格。
function setRoomGridVisible(on){
  on=!!on;
  var ef=(typeof building!=='undefined'&&building)?bmFloor:viewFloor;
  if(typeof roomGrid!=='undefined'&&roomGrid)roomGrid.visible=on&&!ef;
  if(typeof roomGrid2!=='undefined'&&roomGrid2)roomGrid2.visible=on&&!!ef;
}
function showEditCells(f){
  while(editGrid.children.length){var c=editGrid.children.pop();c.geometry.dispose();c.material.dispose();}
  // 网格显隐只看开关与编辑态，两层同时；不再依赖是否选中某件家具
  setRoomGridVisible(!!gridShown&&(!!building||!!softEdit));
  if(!f)return;
  furnCells(f).forEach(function(c){
    var m=new THREE.Mesh(new THREE.PlaneGeometry(0.94,0.94),
      new THREE.MeshBasicMaterial({color:0x4fd8e8,transparent:true,opacity:0.32,side:THREE.DoubleSide,depthWrite:false}));
    m.rotation.x=-Math.PI/2;m.position.set(c[0]-5.5,floorBase(f)+0.05,c[1]-2.5);editGrid.add(m);
  });
}
var editReturnPos=null;   // 进入编辑前角色的位置，退出时归位
var stageEl=document.getElementById('stage');
var editOpsEl=document.getElementById('editOps'),editCornerEl=document.getElementById('editCorner');
var softEdit=false;          // 软装编辑态；building 仍表示硬装，两者共享一个编辑态外壳
var editFurnSnap=null;       // 兼容旧调用；新语义由 unifiedHist 承担
// ---- P0：吸附偏好（网格 1格/半格/自由，角度 90/45/15/自由）----
var EDIT_PREFS_KEY='oneRoom3D_editPrefs';
var editPrefs={grid:'1',angle:45};
try{
  var _ep=JSON.parse(localStorage.getItem(EDIT_PREFS_KEY)||'{}');
  if(_ep&&typeof _ep==='object'){
    if(_ep.grid==='1'||_ep.grid==='0.5'||_ep.grid==='off')editPrefs.grid=_ep.grid;
    if([0,15,45,90].indexOf(Number(_ep.angle))>=0)editPrefs.angle=Number(_ep.angle);
  }
}catch(e){}
function saveEditPrefs(){try{localStorage.setItem(EDIT_PREFS_KEY,JSON.stringify(editPrefs));}catch(e){}}
function gridStep(){return editPrefs.grid==='0.5'?0.5:(editPrefs.grid==='off'?0.05:1);}
var gridShown=true;              // 地板网格显隐开关（与吸附档位相互独立）
function angleStep(){return Number(editPrefs.angle)||45;}
function editStepAngle(){return angleStep();}
function updateSnapUI(){
  var g=document.getElementById('gridSnapBtn'),a=document.getElementById('angleSnapBtn'),v=document.getElementById('gridVisBtn');
  if(g){g.textContent='▦ '+({ '1':'1格','0.5':'半格','off':'自由' }[editPrefs.grid]||'1格');}
  if(a)a.textContent='⟳ '+(editPrefs.angle?editPrefs.angle+'°':'自由');
  if(v){v.textContent='▦ 网格'+(gridShown?'':'隐');v.classList.toggle('on',!!gridShown);}
}
function cycleGridSnap(){
  var seq=['1','0.5','off'],i=seq.indexOf(editPrefs.grid);
  editPrefs.grid=seq[(i+1)%seq.length];saveEditPrefs();updateSnapUI();
  showToast('▦','网格吸附：'+({ '1':'1格','0.5':'半格','off':'自由' }[editPrefs.grid]),'快捷键 G',false);
}
function toggleRoomGrid(){
  gridShown=!gridShown;
  setRoomGridVisible(!!gridShown&&(!!building||!!softEdit));
  updateSnapUI();
  showToast('▦',gridShown?'网格已显示':'网格已隐藏','地板虚线，快捷键 H',false);
}
function cycleAngleSnap(){
  var seq=[90,45,15,0],i=seq.indexOf(editPrefs.angle);
  editPrefs.angle=seq[(i+1)%seq.length];saveEditPrefs();updateSnapUI();
  showToast('⟳','角度吸附：'+(editPrefs.angle?editPrefs.angle+'°':'自由'),'R 按此档位旋转',false);
}
// ---- P1：硬装 / 软装共享的撤销栈（40 步）----
var editHist=[],editFuture=[],EDIT_HIST_LIMIT=40;
function captureState(){
  return {
    shell:bmClone(SHELL_CFG),
    list:FURN.slice(),
    pos:FURN.map(function(f){return [f,f.x,f.z,f.rot,f.floor||0,f.w,f.d,f.h];}),
    lamps:FURN.map(function(f){return f.lamp?[f,!!f.lamp.on,f.lamp.manual]:null;}),
    warehouse:(typeof LIFE!=='undefined'&&LIFE.warehouse)?LIFE.warehouse.map(function(w){return Object.assign({},w);}):null,
    viewFloor:viewFloor,bmFloor:bmFloor,curFloor:curFloor
  };
}
function restoreState(st){
  if(!st)return;
  FURN.slice().forEach(function(f){if(st.list.indexOf(f)<0)removeLibFurn(f,true);});
  st.list.forEach(function(f){
    if(FURN.indexOf(f)>=0)return;
    FURN.push(f);
    if(f.node&&!f.node.parent)room.add(f.node);
    if(f.lamp){
      if(f.lamp.light&&!f.lamp.light.parent)scene.add(f.lamp.light);
      if(f.lamp.bulb&&!f.lamp.bulb.parent)room.add(f.lamp.bulb);
    }
    if(f.node)f.node.traverse(function(o){if(o.isMesh&&o.userData.furn===f&&pickables.indexOf(o)<0)pickables.push(o);});
  });
  FURN_BY_ID={};FURN.forEach(function(f){FURN_BY_ID[f.id]=f;});
  st.pos.forEach(function(a){
    var f=a[0];f.x=a[1];f.z=a[2];f.rot=a[3];f.floor=a[4];f.w=a[5];f.d=a[6];f.h=a[7];
    if(f.node){f.node.position.set(f.x,floorBase(f),f.z);f.node.rotation.y=f.rot*Math.PI/180;}
  });
  st.lamps.forEach(function(a){
    if(!a)return;
    var f=a[0];
    if(!f.lamp&&f.flag==='lamp')addFurnLamp(f);
    if(!f.lamp)return;
    f.lamp.on=!!a[1];f.lamp.manual=(a[2]===true||a[2]===false)?a[2]:null;
    f.lamp.light.position.set(f.x,lampY(f),f.z);f.lamp.bulb.position.set(f.x,lampY(f),f.z);
    f.lamp.light.intensity=(f.lamp.on&&!blackout)?3.4:0;
    var _c=f.lamp.on?1:0.2;f.lamp.bulb.material.color.setRGB(_c,_c*0.82,_c*0.55);
  });
  SHELL_CFG=bmClone(st.shell);buildShell();
  if(st.warehouse&&typeof LIFE!=='undefined')LIFE.warehouse=st.warehouse.map(function(w){return Object.assign({},w);});
  viewFloor=st.viewFloor;bmFloor=st.bmFloor;curFloor=st.curFloor;
  if(typeof updateFloorBtn==='function')updateFloorBtn();
  if(typeof tickFurnFloorVisible==='function')tickFurnFloorVisible();
  if(typeof syncRoomGrid==='function')syncRoomGrid();
  if(typeof renderLibPanel==='function')renderLibPanel();
  if(typeof renderLibWarehouse==='function')renderLibWarehouse();
  if(typeof renderLife==='function')renderLife();
  if(editing&&FURN.indexOf(editing)<0)editing=null;
  showEditCells(editing);highlight(hover);updateHud();
}
function unifiedSnapshot(){
  editHist.push(captureState());if(editHist.length>EDIT_HIST_LIMIT)editHist.shift();
  editFuture.length=0;
}
function unifiedUndo(quiet){
  if(!editHist.length){if(!quiet)showToast('↶','没有可撤销的操作','',false);return false;}
  editFuture.push(captureState());restoreState(editHist.pop());autoSave();
  if(!quiet)showToast('↶','已撤销','Ctrl+Y 可重做',false);
  return true;
}
function unifiedRedo(quiet){
  if(!editFuture.length){if(!quiet)showToast('↷','没有可重做的操作','',false);return false;}
  editHist.push(captureState());restoreState(editFuture.pop());autoSave();
  if(!quiet)showToast('↷','已重做','',false);
  return true;
}
// ---- P1：编辑态外壳（硬装/软装页签、楼层、吸附、完成）----
function editSuiteActive(){return !!(building||softEdit);}
function setEditFloor(f){
  f=f?1:0;
  if(building&&typeof bmSetFloor==='function')bmSetFloor(f);
  else{
    viewFloor=f;if(typeof updateFloorBtn==='function')updateFloorBtn();
    if(typeof floorYAnim!=='undefined')floorYAnim={to:f*(SHELL_CFG.levelH||2.0),t0:performance.now()};
    if(typeof bmHintEl!=='undefined'&&bmHintEl)bmHint((f?'2F 二楼':'1F 一楼')+' · 新家具会放到这一层');
  }
  if(document.getElementById('bmF0'))document.getElementById('bmF0').classList.toggle('on',f===0);
  if(document.getElementById('bmF1'))document.getElementById('bmF1').classList.toggle('on',f===1);
  if(typeof syncRoomGrid==='function')syncRoomGrid();   // 网格跟随当前楼层，一楼不显示二楼网格
}
function updateEditSuiteUI(){
  var on=editSuiteActive();
  if(stageEl){stageEl.classList.toggle('buildmode',!!building);stageEl.classList.toggle('softmode',!!softEdit);}
  if(bmTopEl)bmTopEl.classList.toggle('on',on);
  var th=document.getElementById('tabHard'),ts=document.getElementById('tabSoft');
  if(th)th.classList.toggle('on',!!building);
  if(ts)ts.classList.toggle('on',!!softEdit);
  var bd=document.getElementById('btnDeco'),bs=document.getElementById('btnShell');
  if(bd)bd.classList.toggle('on',!!softEdit);
  if(bs)bs.classList.toggle('on',!!building);
  updateSnapUI();
  if(on&&bmHintEl){
    if(building)bmHint(bmToolHint(bmTool)+'  【硬装 · '+(bmFloor?'2F':'1F')+'】');
    else if(!editing)bmHint('软装编辑 · 点家具选中，或从底部商城买新的 · Ctrl+Z 可撤销');
    else bmHint('软装编辑 · 拖动家具换位 / Q E 转向 / 方向键微调 / Ctrl+D 复制 / Del 删除');
  }
}
function switchEditTab(tab){
  if(tab==='hard'){
    if(softEdit)exitEdit(true);
    if(!building)enterBuildCore();
  }else{
    // 硬装二楼 → 软装时保持二楼视角：停硬装前把编辑楼层 bmFloor 同步到视角楼层 viewFloor，
    // 否则 stopBuildCore() 按残留的 viewFloor=0 把镜头降回一楼。
    if(building&&typeof bmFloor!=='undefined'){
      viewFloor=bmFloor?1:0;
      if(typeof updateFloorBtn==='function')updateFloorBtn();
    }
    if(building)stopBuildCore();
    if(!softEdit)enterEdit(null);
  }
}
function exitEditSuite(){
  if(pendingPlaceId)cancelPlace();
  if(building)stopBuildCore();
  if(softEdit)exitEdit(true);
  if(bmTopEl)bmTopEl.classList.remove('on');
}
function dockEditUI(on){
  if(editOpsEl)editOpsEl.classList.toggle('on',!!on);
  if(editCornerEl)editCornerEl.classList.remove('on');   // 统一撤销语义：不再显示「保存/取消」
  if(stageEl)stageEl.classList.toggle('editmode',!!(on&&softEdit));
  updateEditSuiteUI();
}
function enterEdit(f){
  if(camLocked()&&f){log('小人移动中，稍等一下再编辑','sys');return false;}
  if(loopState)cancelLoop(true);
  softEdit=true;editing=f||null;
  showEditCells(editing);hlRing.visible=false;updateHud();
  panelEl.classList.remove('on');document.getElementById('btnChar').classList.remove('on');
  dockEditUI(true);
  if(!editReturnPos)editReturnPos={x:spr.position.x,z:spr.position.z};
  document.getElementById('prog').style.display='none';
  if(typeof toggleLibPanel==='function')toggleLibPanel(true);   // 软装态：底部商城/仓库面板常驻展开
  if(editing){
    setAct('✎ 软装编辑 · <span class="on">'+editing.name+'</span> · 拖动换位 / Q E 转向 · Ctrl+Z 撤销');
    log('编辑 '+editing.name+'：拖动换位 · R 旋转 · I 滴管复制 · Esc 完成');
    fxAtFurn(editing);
  }else{
    setAct('✎ 软装编辑 · 选一件家具，或从底部商城买一件 · Esc 完成');
    log('进入软装编辑：点家具选中，或从底部商城买新的（确认后扣钱，Ctrl+Z 撤销）','sys');
  }
  return true;
}
function exitEdit(doSave){
  if(!softEdit&&!editing&&!editReturnPos)return;
  if(typeof toggleLibPanel==='function')toggleLibPanel(false);   // 退出软装：右缘家具库侧栏收起
  if(doSave===false)unifiedUndo(true);   // 兼容旧「取消」：撤销最近一步，不整屋回滚
  softEdit=false;editing=null;draggingFurn=false;
  showEditCells(null);highlight(hover);updateHud();
  dockEditUI(false);
  if(editReturnPos){spr.position.set(editReturnPos.x,CHAR_H/2,editReturnPos.z);sh.position.set(editReturnPos.x,0.03,editReturnPos.z);editReturnPos=null;}
  if(doSave===false){
    setAct('已撤销最近一步 · 角色正在 <span class="on">待机</span> …');
    log('已撤销最近一步编辑','sys');
  }else{
    setAct('编辑已完成并保存 · 角色正在 <span class="on">待机</span> …');
    log('编辑已保存');
  }
  autoSave();
}
// ===== 装修可选库面板 =====
var libPanelEl=document.getElementById('libPanel'),libCollapsed=false;
function toggleLibCollapse(){
  if(!libPanelEl)return;
  libCollapsed=!libCollapsed;
  libPanelEl.classList.toggle('collapsed',libCollapsed);
  if(!libCollapsed)renderLibPanel();
}
// 底部常驻面板：进入软装态展开，退出收起（折叠状态单独记忆，不影响展开）
function toggleLibPanel(on){
  if(!libPanelEl)return;
  if(typeof on!=='boolean')on=!libPanelEl.classList.contains('on');
  if(on){
    if(libCollapsed){libCollapsed=false;libPanelEl.classList.remove('collapsed');}  // 展开时解除折叠，别让商城变成一条窄缝
    renderLibPanel();
  }   // 不自动聚焦搜索框：否则用 WASD 移动时字母会打进搜索框
  libPanelEl.classList.toggle('on',on);
}
// 商城 / 仓库 双 tab（软装态底部面板）
var libTab='shop',libCat='all';
function setLibCat(c){libCat=c;renderLibPanel();}
function switchLibTab(t){
  libTab=(t==='store')?'store':'shop';
  document.querySelectorAll('#libPanel .lib-tab').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-lt')===libTab);});
  var title=document.getElementById('libTitle');
  var grid=document.getElementById('libGrid'),cats=document.getElementById('libCats'),wh=document.getElementById('libWarehouse');
  if(grid)grid.style.display=libTab==='shop'?'':'none';
  if(cats)cats.style.display=libTab==='shop'?'':'none';
  if(wh)wh.style.display=libTab==='store'?'':'none';
  if(title)title.textContent=libTab==='shop'?'🛍 商城':'📦 仓库';
  var si=document.getElementById('libSearch');if(si)si.style.display=libTab==='shop'?'':'none';
  var cnt=document.getElementById('libCount');
  if(cnt&&libTab==='store')cnt.textContent=(LIFE&&LIFE.warehouse?LIFE.warehouse.length:0)+' 件';
  renderLibPanel();
}
// 仓库列表（复用生活系统 LIFE.warehouse）
function renderLibWarehouse(){
  var wh=document.getElementById('libWarehouse');if(!wh)return;
  if(typeof LIFE==='undefined'||!LIFE.warehouse||!LIFE.warehouse.length){
    wh.innerHTML='<div class="lf-empty" style="grid-column:1/-1;padding:18px;color:#a08460;font-size:12px">仓库是空的 · 去商城买几件家具吧</div>';return;
  }
  var h='';
  LIFE.warehouse.forEach(function(f,i){
    h+='<div class="wh-item"><span class="whi">'+(f.ic||'🪑')+'</span><div class="whm"><div class="whn">'+f.n+'</div><div class="whp">买价 ¥'+f.price+'</div></div>'+
       '<div class="wh-btns"><button onclick="placeFromWarehouse('+i+')">取出摆放</button><button class="sell" onclick="sellWarehouse('+i+')">卖 +¥'+Math.floor(f.price*2/3)+'</button></div></div>';
  });
  wh.innerHTML=h;
}
var LIB_ICON={barstool:'🪑',diningChair:'🪑',storageBench:'🛋️',roundTable:'🍲',sideTable:'🍵',
  showerSet:'🚿',floorLamp:'💡',pendantLight:'💡',washingMachine:'🧺',coatRack:'🧥'};
var LIB_DESC={barstool:'坐下哼歌 · 持续回精力',diningChair:'坐下歇 · 持续回精力',storageBench:'躺坐休息 · 持续',
  roundTable:'聚餐火锅 · 饱食+心情',sideTable:'喝茶 · 回口渴',showerSet:'冲澡(打码) · 大幅回卫生',
  floorLamp:'点击开关灯',pendantLight:'点击开关灯',washingMachine:'摆件 · 暂无动作',coatRack:'摆件 · 暂无动作'};
// 屋内原有家具的图标 / 说明（用于家具库「屋内已有」分组，点选=定位过去）
var BASE_ICON={fridge:'🧊',sink:'🚰',stove:'🍳',chairL:'🪑',dining:'🍽️',chairR:'🪑',toilet:'🚽',
  washbasin:'🧼',mirror:'🔍',computer:'💻',shelf:'📚',pcChair:'🪑',sofa:'🛋️',table:'☕',tv:'📺',
  cabinet:'🗄️',plant:'🌿',drawer:'🗃️',bed:'🛏️',nightstand:'🛏️',plant2:'🌿',armchair:'🛋️',table2:'☕'};
var ROOM_CN={kitchen:'厨房',bathroom:'卫生间',living:'客厅',bedroom:'卧室',balcony:'户外',lamp:'灯具'};
// 家具库按房间分组：客厅 / 厨房 / 卧室 / 卫生间 / 户外（顺序即展示顺序）
var ROOM_ORDER=['living','kitchen','bedroom','bathroom','balcony','lamp'];
var ROOM_ICON={living:'🛋️',kitchen:'🍳',bedroom:'🛏️',bathroom:'🚿',balcony:'🌿',lamp:'💡'};
// ---- P1：家具库搜索 / 最近 / 收藏 / 拖拽放置 + 绿红预览 ----
var LIB_PREF_KEY='oneRoom3D_editLibPrefs';
var libPrefs={recent:[],fav:[]};
var libFold={};   // 家具库分类折叠状态
function toggleLibFold(key){libFold[key]=!libFold[key];if(typeof renderLibPanel==='function')renderLibPanel();}
try{var _lp=JSON.parse(localStorage.getItem(LIB_PREF_KEY)||'{}');
  if(_lp&&typeof _lp==='object'){if(Array.isArray(_lp.recent))libPrefs.recent=_lp.recent.slice(0,8);if(Array.isArray(_lp.fav))libPrefs.fav=_lp.fav.slice();}}catch(e){}
function saveLibPrefs(){try{localStorage.setItem(LIB_PREF_KEY,JSON.stringify(libPrefs));}catch(e){}}
function recordRecent(id){
  libPrefs.recent=[id].concat(libPrefs.recent.filter(function(x){return x!==id;})).slice(0,8);
  saveLibPrefs();
}
function toggleFav(id){
  var i=libPrefs.fav.indexOf(id);
  if(i>=0)libPrefs.fav.splice(i,1);else libPrefs.fav.push(id);
  saveLibPrefs();renderLibPanel();
}
function libDragStart(e,id){
  pendingPlaceId=id;pendingPaid=false;   // 拖拽落地时才确认扣钱
  if(e&&e.dataTransfer){e.dataTransfer.setData('text/plain',id);e.dataTransfer.effectAllowed='copy';}
  if(!softEdit)enterEdit(null);
}
var pendingPlaceId=null,pendingPaid=false,pendingWarehouseIdx=-1,placeGhost=null,furnPickerMode=false;
var placePlane=new THREE.Plane(new THREE.Vector3(0,1,0),0),placePt=new THREE.Vector3();
// 放置预览复用单个网格：只改颜色/尺寸/位置，避免每次 mousemove 重建几何体与材质
var _placeGeo=new THREE.PlaneGeometry(1,1),_placeMatOk=new THREE.MeshBasicMaterial({color:0x5fe08a,transparent:true,opacity:0.44,side:THREE.DoubleSide,depthWrite:false}),_placeMatNo=new THREE.MeshBasicMaterial({color:0xff6b5a,transparent:true,opacity:0.44,side:THREE.DoubleSide,depthWrite:false});
function clearPlaceGhost(){if(placeGhost)placeGhost.visible=false;}
function placeCellFromScreen(cx,cy){
  var r=dom.getBoundingClientRect();
  mouse.x=((cx-r.left)/r.width)*2-1;mouse.y=-((cy-r.top)/r.height)*2+1;
  ray.setFromCamera(mouse,camera);
  placePlane.constant=-((viewFloor?(SHELL_CFG.levelH||2.0):0)+(viewFloor?0.12:0));
  if(!ray.ray.intersectPlane(placePlane,placePt))return null;
  var gx=Math.round(placePt.x+5.5),gz=Math.round(placePt.z+2.5);
  if(gx<0||gx>11||gz<0||gz>5)return null;
  return {gx:gx,gz:gz};
}
function canPlaceAt(id,gx,gz,floor){
  var d=LIB_BY_ID[id];if(!d||gx<0||gx>11||gz<0||gz>5)return false;
  if(floor===1&&!upperCellPresent(gx,gz))return false;
  var probe={x:gx-5.5,z:gz-2.5,w:d.w,d:d.d,rot:0,floor:floor},cells=furnCells(probe),b=buildBlocked(floor);
  for(var i=0;i<cells.length;i++)if(b[cells[i][0]][cells[i][1]])return false;
  return true;
}
function updatePlaceGhost(cx,cy){
  if(!pendingPlaceId)return;
  var cell=placeCellFromScreen(cx,cy);if(!cell){clearPlaceGhost();return;}
  var d=LIB_BY_ID[pendingPlaceId],ok=canPlaceAt(pendingPlaceId,cell.gx,cell.gz,viewFloor);
  var y=(viewFloor?(SHELL_CFG.levelH||2.0):0)+(viewFloor?0.12:0);
  if(!placeGhost){placeGhost=new THREE.Mesh(_placeGeo,_placeMatOk);placeGhost.rotation.x=-Math.PI/2;room.add(placeGhost);}
  placeGhost.visible=true;placeGhost.material=ok?_placeMatOk:_placeMatNo;
  placeGhost.scale.set(Math.max(0.6,d.w),Math.max(0.6,d.d),1);
  placeGhost.position.set(cell.gx-5.5,y+0.06,cell.gz-2.5);
}
function beginPlace(id){
  if(!LIB_BY_ID[id])return;
  if(!softEdit)enterEdit(null);
  pendingPlaceId=id;pendingPaid=true;   // 单击路径已在 shopBeginPlace 里付过钱
  showToast('📍','放置「'+LIB_BY_ID[id].name+'」','移到屋里点一下：绿=可放，红=被占；Esc 取消',false);
}
function cancelPlace(){pendingPlaceId=null;pendingPaid=false;pendingWarehouseIdx=-1;clearPlaceGhost();showToast('✕','已取消放置','家具仍在仓库',false);}
// ---- 购买确认：任何从商城拿家具的动作都要先确认扣钱，防误触乱花钱 ----
var buyConfirmId=null,buyConfirmNext=null;
function askBuyFurn(id,next){
  var d=LIB_BY_ID[id];if(!d)return;
  var pr=furnPrice(id),bal=(typeof LIFE!=='undefined'&&LIFE.wallet)?Math.floor(LIFE.wallet.coins):0;
  buyConfirmId=id;buyConfirmNext=next||null;
  var box=document.getElementById('buyConfirm');if(!box)return;
  var ic=document.getElementById('bcIc'),nm=document.getElementById('bcName'),prEl=document.getElementById('bcPrice'),balEl=document.getElementById('bcBal'),ok=document.getElementById('bcOk');
  if(ic)ic.textContent=LIB_ICON[id]||BASE_ICON[id]||'🪑';
  if(nm)nm.textContent=d.name;
  if(prEl)prEl.textContent='¥'+pr;
  if(balEl)balEl.textContent='家钱包余额 ¥'+bal+(bal<pr?' · 不足':'');
  if(ok){ok.disabled=bal<pr;ok.textContent=bal<pr?'余额不足':'确认购买';}
  box.classList.add('on');
}
function closeBuyConfirm(){
  var box=document.getElementById('buyConfirm');if(box)box.classList.remove('on');
  buyConfirmId=null;buyConfirmNext=null;
}
function confirmBuyOk(){
  var id=buyConfirmId,next=buyConfirmNext;if(!id)return;
  var pr=furnPrice(id);
  if(!(typeof spendSmart==='function'&&spendSmart(pr,'买家具·'+(LIB_BY_ID[id]?LIB_BY_ID[id].name:id)))){
    showToast('💰','钱不够','先去打工或领零花钱',false);closeBuyConfirm();return;
  }
  closeBuyConfirm();
  if(typeof next==='function'){next();return;}   // 回调自行负责入库/放置提示，避免双 toast
  showToast('🛍','购买成功','−'+pr+' 元',false);
}
// 购买成功后统一入仓库（confirmBuyOk 已扣过钱，这里只入库，绝不重复扣款）
function addBoughtToWarehouse(id){
  var d=LIB_BY_ID[id];if(!d)return;
  var pr=furnPrice(id);
  if(typeof LIFE==='undefined'||!LIFE.warehouse)return;
  LIFE.warehouse.push({id:id,n:d.name,ic:(LIB_ICON[id]||BASE_ICON[id]||'🪑'),price:pr});
  recordRecent(id);
  showToast('📦','已买下，放进仓库',d.name+' · −'+pr+' 元 · 到仓库点「取出摆放」',false);
  lifeSave();
  if(typeof renderLibWarehouse==='function')renderLibWarehouse();
  if(typeof renderLife==='function')renderLife();
}
// 商城卡片点击：确认购买后直接进仓库（不再进入选位放置）
function shopBeginPlace(id){askBuyFurn(id,function(){addBoughtToWarehouse(id);});}
// 双击兼容：同样进仓库
function shopQuickAdd(id){askBuyFurn(id,function(){addBoughtToWarehouse(id);});}
function commitPlace(cx,cy){
  if(!pendingPlaceId)return;
  var cell=placeCellFromScreen(cx,cy);
  if(!cell||!canPlaceAt(pendingPlaceId,cell.gx,cell.gz,viewFloor)){
    showToast('⛔','这里放不下','换个绿色格子，或 Esc 取消',false);return;
  }
  var id=pendingPlaceId;
  // 拖拽路径尚未付款：确认后同样进仓库（confirmBuyOk 已扣钱，不再重复扣）
  if(!pendingPaid){
    askBuyFurn(id,function(){
      pendingPlaceId=null;pendingPaid=false;clearPlaceGhost();
      addBoughtToWarehouse(id);
    });
    return;
  }
  doCommitPlace(id,cell);
}
function doCommitPlace(id,cell){
  unifiedSnapshot();
  var f=spawnLibFurn(id,[cell.gx,cell.gz],true,viewFloor);
  var fromWh=pendingWarehouseIdx;
  pendingPlaceId=null;pendingPaid=false;pendingWarehouseIdx=-1;clearPlaceGhost();
  if(f){
    if(fromWh>=0&&typeof LIFE!=='undefined'&&LIFE.warehouse&&LIFE.warehouse[fromWh]){
      LIFE.warehouse.splice(fromWh,1);lifeSave();
      if(typeof renderLibWarehouse==='function')renderLibWarehouse();
      if(typeof renderLife==='function')renderLife();
    }
    recordRecent(id);enterEdit(f);
    if(typeof camAim!=='undefined')camAim={el:58,az:18,zoom:1.15,tx:f.x,ty:0.4,tz:f.z};
    fxAtFurn(f);showToast('🪑','已放置「'+f.name+'」','可拖动 / 旋转 / Ctrl+D 复制',false);
  }else if(fromWh>=0){
    showToast('📦','这里放不下','家具仍在仓库，换个位置',false);
  }
}
function _libCard(id,name,icon,desc,tag,cls){
  var fav=libPrefs.fav.indexOf(id)>=0,pr=furnPrice(id);
  return '<div class="lib-card '+cls+'" draggable="true" data-id="'+id+'"'+
    ' ondragstart="libDragStart(event,\''+id+'\')"'+
    ' onclick="shopBeginPlace(\''+id+'\')">'+
    '<span class="lib-star" title="收藏 / 取消收藏" onclick="event.stopPropagation();toggleFav(\''+id+'\')">'+(fav?'★':'☆')+'</span>'+
    '<span class="lc-tag">'+tag+'</span><span class="lc-price">¥'+pr+'</span><div class="lc-ic">'+(icon||'◆')+'</div>'+
    '<div class="lc-nm">'+name+'</div><div class="lc-ds">'+(desc||'')+'</div></div>';
}
// 总览里不列这些重复项：茶几2=茶几、绿植2=绿植（同一款家具，想多摆直接重复加原型即可）
var LIB_HIDE={table2:1,plant2:1};
function renderLibPanel(){
  var grid=document.getElementById('libGrid');if(!grid)return;
  if(typeof libTab!=='undefined'&&libTab==='store'){if(typeof renderLibWarehouse==='function')renderLibWarehouse();return;}
  var si=document.getElementById('libSearch'),q=si?si.value.trim().toLowerCase():'';
  // 分类 chips：全部 / ★收藏 / ↺最近 / 各房间；一次点选即筛选，平铺不折叠
  var CATS=[['all','全部 ▦'],['fav','★ 收藏'],['recent','↺ 最近']];
  ROOM_ORDER.forEach(function(rk){CATS.push([rk,(ROOM_ICON[rk]||'◆')+' '+(ROOM_CN[rk]||rk)]);});
  var cats=document.getElementById('libCats');
  if(cats){
    var ch='';
    CATS.forEach(function(c){ch+='<button class="lib-cat'+(libCat===c[0]?' on':'')+'" onclick="setLibCat(\''+c[0]+'\')">'+c[1]+'</button>';});
    cats.innerHTML=ch;
  }
  // 先按分类取候选，再叠加搜索过滤；全部时按房间顺序，收藏/最近按各自顺序
  var ids=[];
  if(libCat==='fav'||libCat==='recent'){
    ids=(libCat==='fav'?libPrefs.fav:libPrefs.recent).filter(function(id){return LIB_BY_ID[id]&&!LIB_HIDE[id];});
  }else if(libCat==='all'){
    ROOM_ORDER.forEach(function(rk){Object.keys(LIB_BY_ID).forEach(function(id){var d=LIB_BY_ID[id];if(!LIB_HIDE[id]&&d.room===rk)ids.push(id);});});
  }else{
    Object.keys(LIB_BY_ID).forEach(function(id){var d=LIB_BY_ID[id];if(!LIB_HIDE[id]&&d.room===libCat)ids.push(id);});
  }
  if(q)ids=ids.filter(function(id){var d=LIB_BY_ID[id];return (d.name+' '+id+' '+(ROOM_CN[d.room]||d.room)+' '+(LIB_DESC[id]||'')).toLowerCase().indexOf(q)>=0;});
  var html='';
  ids.forEach(function(id){var d=LIB_BY_ID[id],ic=LIB_ICON[id]||BASE_ICON[id]||'◆';html+=_libCard(id,d.name,ic,'','','');});
  if(!ids.length)html='<div style="grid-column:1/-1;padding:24px;text-align:center;color:#a08460;font-size:12px">没有匹配的家具，换个分类或关键词试试</div>';
  grid.innerHTML=html;
  var cnt=document.getElementById('libCount');if(cnt)cnt.textContent=(q?'匹配 '+ids.length:'共 '+ids.length+' 款')+' · 点一下购买';
}
// 快速自动摆一件（保留旧双击习惯）
function libQuickAdd(id){
  if(!LIB_BY_ID[id])return;
  if(!softEdit)enterEdit(null);
  unifiedSnapshot();
  var f=spawnLibFurn(id,null,true,viewFloor);
  pendingPlaceId=null;clearPlaceGhost();
  if(f){recordRecent(id);renderLibPanel();enterEdit(f);
    if(typeof camAim!=='undefined')camAim={el:58,az:18,zoom:1.15,tx:f.x,ty:0.4,tz:f.z};
    fxAtFurn(f);showToast('🪑','已添加「'+f.name+'」','镜头已移到它这里，可拖动/旋转',false);}
}
function libAdd(id){libQuickAdd(id);}
// 点卡片定位到已有家具
function locateFurn(id){
  var f=FURN_BY_ID[id];if(!f)return;
  if(!softEdit)enterEdit(f);
  else{editing=f;showEditCells(f);dockEditUI(true);fxAtFurn(f);}
  if(typeof camAim!=='undefined')camAim={el:58,az:18,zoom:1.2,tx:f.x,ty:0.4,tz:f.z};
  showToast('📍','已定位到「'+f.name+'」','可拖动 / 旋转它',false);
}

// ============ 硬装设计面板 ============
var shellPanelEl=document.getElementById('shellPanel');
var shDraft=null;          // 编辑草稿：改动先作用这里，实时预览；应用/还原决定去留
var shTabCur='floor';
var shSelRoom='living';    // 地板编辑当前选中的房间
var SH_ROOM_NAME={kitchen:'厨房',bathroom:'卫生间',living:'客厅',bedroom:'卧室',balcony:'户外'};
function shClone(o){return JSON.parse(JSON.stringify(o));}
var shBaseShell=null,shApplied=false;
function toggleShellPanel(){
  if(!shellPanelEl)return;
  var on=!shellPanelEl.classList.contains('on');
  if(on){
    shDraft=shClone(SHELL_CFG);shBaseShell=shClone(SHELL_CFG);shApplied=false;
    unifiedSnapshot();shTab('floor');
  }else if(shDraft&&!shApplied&&JSON.stringify(shDraft)!==JSON.stringify(shBaseShell)){
    unifiedUndo(true);   // 未应用的高级参数预览：撤销回打开面板前的硬装
  }
  shellPanelEl.classList.toggle('on',on);
  if(!on){shDraft=null;shBaseShell=null;}
  updateEditSuiteUI();
}
function shLive(){ // 把草稿应用为实时预览
  SHELL_CFG=shClone(shDraft);buildShell();
}
function shTab(tab){
  shTabCur=tab;
  document.querySelectorAll('#shellPanel .sh-tab').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-tab')===tab);});
  renderShBody();
}
function _chip(label,onclick,on,danger,primary){
  return '<button class="sh-chip'+(on?' on':'')+(danger?' danger':'')+(primary?' primary':'')+'" onclick="'+onclick+'">'+label+'</button>';
}
function renderShBody(){
  var body=document.getElementById('shBody');if(!body||!shDraft)return;
  var h='';
  if(shTabCur==='floor'){
    h+='<div class="sh-row"><span class="sh-label">选择房间</span><div class="sh-chips">';
    SH_ROOM_ORDER.forEach(function(rk){
      h+=_chip(SH_ROOM_NAME[rk],"shSelRoom='"+rk+"';renderShBody()",shSelRoom===rk);
    });
    h+='</div></div>';
    var cur=shDraft.floors[shSelRoom]||{kind:'wood',color:0xcccccc,img:null};
    h+='<div class="sh-sec">🧱 '+SH_ROOM_NAME[shSelRoom]+' · 地板材质</div>';
    h+='<div class="sh-row"><div class="sh-chips">';
    Object.keys(MAT_KINDS).forEach(function(k){
      h+=_chip(MAT_KINDS[k],"shSetFloor('kind','"+k+"')",cur.kind===k);
    });
    h+='</div></div>';
    h+='<div class="sh-row"><span class="sh-label">颜色</span><input class="sh-color" type="color" value="'+shHex(cur.color)+'" oninput="shSetFloor(\'color\',this.value)">';
    h+=_chip('自定义图片…',"document.getElementById('shFloorImg').click()",false);
    h+='<input class="sh-file" type="file" id="shFloorImg" accept="image/*" onchange="shImportFloor(this)">';
    if(cur.img)h+=_chip('清除图片',"shSetFloor('img',null)",false,true);
    h+='</div>';
    h+='<div class="sh-note">选「自定义图片」导入瓷砖 / 木地板实拍图，会平铺到该房间地面。图片随存档保存在本机。</div>';
  }
  else if(shTabCur==='wall'){
    var w=shDraft.wall||{kind:'plain',color:0xfbf8f2,img:null};
    h+='<div class="sh-sec">🧱 墙面材质（全屋墙共用）</div>';
    h+='<div class="sh-row"><div class="sh-chips">';
    Object.keys(MAT_KINDS).forEach(function(k){
      h+=_chip(MAT_KINDS[k],"shSetWall('kind','"+k+"')",w.kind===k);
    });
    h+='</div></div>';
    h+='<div class="sh-row"><span class="sh-label">墙色</span><input class="sh-color" type="color" value="'+shHex(w.color)+'" oninput="shSetWall(\'color\',this.value)">';
    h+=_chip('自定义图片…',"document.getElementById('shWallImg').click()",false);
    h+='<input class="sh-file" type="file" id="shWallImg" accept="image/*" onchange="shImportWall(this)">';
    if(w.img)h+=_chip('清除图片',"shSetWall('img',null)",false,true);
    h+='</div>';
    h+='<div class="sh-row"><span class="sh-label">墙裙色</span><input class="sh-color" type="color" value="'+shHex(shDraft.wainscot)+'" oninput="shSetWall(\'wainscot\',this.value)">';
    h+='<span class="sh-label" style="margin-left:14px">踢脚色</span><input class="sh-color" type="color" value="'+shHex(shDraft.trim)+'" oninput="shSetWall(\'trim\',this.value)"></div>';
  }
  else if(shTabCur==='layout'){
    h+='<div class="sh-sec">🚪 墙体布局（点击墙段删除 / 添加新墙）</div>';
    h+='<div class="sh-row"><div class="sh-chips">';
    (shDraft.walls||[]).forEach(function(w,i){
      var kind=w.k==='outer'?'外墙':'隔断';
      var where=w.w>=w.d?('横 '+w.w.toFixed(1)):('竖 '+w.d.toFixed(1));
      h+='<div class="sh-wallitem">#'+(i+1)+' '+kind+' · '+where+' @('+w.x.toFixed(1)+','+w.z.toFixed(1)+')'+
         '<span class="wtype">'+_chip('删除',"shDelWall("+i+")",false,true)+'</span></div>';
    });
    h+='</div></div>';
    h+='<div class="sh-sec">添加新墙</div>';
    h+='<div class="sh-row"><span class="sh-label">方向</span><div class="sh-chips">';
    h+=_chip('横向（沿 X）',"shNewWallAxis='h';renderShBody()",shNewWallAxis==='h');
    h+=_chip('纵向（沿 Z）',"shNewWallAxis='v';renderShBody()",shNewWallAxis==='v');
    h+='</div></div>';
    h+='<div class="sh-row"><span class="sh-label">位置</span>X <input id="shWX" type="number" step="0.5" value="0" style="width:58px;font-size:11px"> · '+
       'Z <input id="shWZ" type="number" step="0.5" value="0" style="width:58px;font-size:11px"> · '+
       '长 <input id="shWL" type="number" step="0.5" value="2" min="0.5" style="width:52px;font-size:11px">';
    h+=_chip('＋ 添加墙',"shAddWall()",false,false,true);
    h+='</div>';
    h+='<div class="sh-note">横向墙占格会挡住角色通行；纵向墙可用「长」拆成多段留出门洞。位置单位=格，屋子范围 X −6~6、Z −3~3。删除外墙后记得留边，否则角色可能走到屋子外面。</div>';
  }
  else if(shTabCur==='upper'){
    var on=!!shDraft.upperOn;
    h+='<div class="sh-sec">⬆️ 楼梯与二楼</div>';
    h+='<div class="sh-row"><span class="sh-label">二楼</span>'+
       _chip(on?'已开启 · 点击关闭':'未开启 · 点击开启',"shDraft.upperOn=!shDraft.upperOn;shLive();renderShBody()",on,!on,on)+'</div>';
    h+='<div class="sh-row"><span class="sh-label">层高</span>'+
       '<input id="shLevelH" type="number" step="0.1" min="2" max="4" value="'+(shDraft.levelH||2.0)+'" style="width:64px;font-size:11px" onchange="shDraft.levelH=parseFloat(this.value)||2.0;shLive()"></div>';
    h+='<div class="sh-sec">楼梯（点添加可放多段）</div>';
    (shDraft.stairs||[]).forEach(function(st,i){
      h+='<div class="sh-wallitem">楼梯#'+(i+1)+' @格('+st.gx+','+st.gz+') 朝'+({x:'X',z:'Z'}[st.dir]||'X')+
         '<span class="wtype">'+_chip('删除',"shDelStair("+i+")",false,true)+'</span></div>';
    });
    h+='<div class="sh-row"><span class="sh-label">位置</span>格X <input id="shSX" type="number" value="6" style="width:52px;font-size:11px"> · '+
       '格Z <input id="shSZ" type="number" value="1" style="width:52px;font-size:11px"> · '+
       _chip('＋ 添加楼梯',"shAddStair()",false,false,true)+'</div>';
    h+='<div class="sh-note">楼梯要连到二楼，先开启二楼再放楼梯。角色走到楼梯格会自动上楼 / 下楼，视角跟随高度。</div>';
  }
  body.innerHTML=h;
}
var SH_ROOM_ORDER=['living','kitchen','bedroom','bathroom','balcony'];
var shNewWallAxis='h';
function shHex(c){if(typeof c==='string')return c;return '#'+('000000'+(c>>>0).toString(16)).slice(-6);}
function shParseColor(v){return parseInt(String(v).replace('#',''),16);}
function shSetFloor(k,v){shDraft.floors[shSelRoom][k]=(k==='img')?v:(k==='color'?shParseColor(v):v);shLive();}
function shSetWall(k,v){
  if(k==='wainscot'||k==='trim')shDraft[k]=shParseColor(v);
  else shDraft.wall[k]=(k==='img')?v:(k==='color'?shParseColor(v):v);
  shLive();
}
function shImportFloor(input){
  var file=input.files&&input.files[0];if(!file)return;
  shReadImage(file,function(url){shDraft.floors[shSelRoom].img=url;shDraft.floors[shSelRoom].kind='image';shLive();renderShBody();});
}
function shImportWall(input){
  var file=input.files&&input.files[0];if(!file)return;
  shReadImage(file,function(url){shDraft.wall.img=url;shDraft.wall.kind='image';shLive();renderShBody();});
}
function shReadImage(file,cb){
  // 压缩到 512 边长再存，避免 localStorage 超大
  var rd=new FileReader();
  rd.onload=function(e){
    var img=new Image();
    img.onload=function(){
      var cv=document.createElement('canvas'),sc=Math.min(1,512/Math.max(img.width,img.height));
      cv.width=Math.max(1,Math.round(img.width*sc));cv.height=Math.max(1,Math.round(img.height*sc));
      cv.getContext('2d').drawImage(img,0,0,cv.width,cv.height);
      cb(cv.toDataURL('image/jpeg',0.82));
    };
    img.src=e.target.result;
  };
  rd.readAsDataURL(file);
}
function shDelWall(i){shDraft.walls.splice(i,1);shLive();renderShBody();}
function shAddWall(){
  var x=parseFloat(document.getElementById('shWX').value)||0;
  var z=parseFloat(document.getElementById('shWZ').value)||0;
  var len=parseFloat(document.getElementById('shWL').value)||2;
  var horiz=shNewWallAxis==='h';
  var LH=shDraft.levelH||2.0;
  shDraft.walls.push(horiz?{x:x,z:z,w:len,d:0.12,h:LH,k:'inner'}:{x:x,z:z,w:0.12,d:len,h:LH,k:'inner'});
  shLive();renderShBody();
  showToast('🚪','已添加墙','可点「还原本次」撤销',false);
}
function shAddStair(){
  var gx=parseInt(document.getElementById('shSX').value)||6;
  var gz=parseInt(document.getElementById('shSZ').value)||1;
  shDraft.stairs=shDraft.stairs||[];
  shDraft.stairs.push({gx:gx,gz:gz,dir:'x'});
  if(!shDraft.upperOn)shDraft.upperOn=true;
  shLive();renderShBody();
  showToast('⬆️','已添加楼梯','二楼已自动开启',false);
}
function shDelStair(i){shDraft.stairs.splice(i,1);shLive();renderShBody();}
function shRevert(){if(!shDraft)return;shDraft=shClone(SHELL_CFG);shLive();renderShBody();showToast('↶','已还原','本次未应用的改动已撤销',false);}
function shApply(){
  if(!shDraft)return;
  shApplied=true;
  SHELL_CFG=shClone(shDraft);buildShell();autoSave();
  renderShBody();showToast('✓','硬装已应用','已保存到本机',false);
  log('硬装方案已应用并保存','sys');
}


// ============ 建造模式：图形化编辑（模拟人生式）============
var building=false, bmTool='select', bmFloor=0;
var bmKind='wood', bmColor=0xc99a61, bmColorDraft=0xc99a61;
function applyBmColor(){bmColor=bmColorDraft;saveEditPrefs2();showToast('◉','颜色已应用','#'+bmColor.toString(16),false);}
function cancelBmColor(){bmColorDraft=bmColor;var cv=document.getElementById('bmColor');if(cv)cv.value=shHex(bmColor);showToast('◉','已取消','保留原颜色',false);}
function saveEditPrefs2(){try{localStorage.setItem(EDIT_PREFS_KEY,JSON.stringify({grid:editPrefs.grid,angle:editPrefs.angle,color:bmColor,kind:bmKind}));}catch(e){}}
var bmHist=[], bmFuture=[];                 // 撤销/重做：SHELL_CFG 快照栈
var bmDrag=null;                            // {gx0,gz0,ex0,ez0,gx1,gz1,ex1,ez1}
var bmHoverCell=null;
var bmHintEl=document.getElementById('buildHint');
var bmBoxEl=document.getElementById('buildBox');
var bmTopEl=document.getElementById('buildTop');
function bmClone(o){return JSON.parse(JSON.stringify(o));}
function bmSnapshot(){unifiedSnapshot();}   // 硬装改动进入统一撤销栈
var bmHintTimer=null;
function bmHint(txt){
  if(!bmHintEl)return;
  bmHintEl.textContent=txt;
  bmHintEl.classList.remove('dim');
  if(bmHintTimer)clearTimeout(bmHintTimer);
  bmHintTimer=setTimeout(function(){if(bmHintEl)bmHintEl.classList.add('dim');},3600);
}
function bmToolName(t){return {select:'选择',wall:'建造墙壁',floor:'建造地板',wallErase:'拆墙',floorErase:'拆地板',door:'门',window:'窗',stair:'楼梯',picker:'滴管',fixtureErase:'拆除硬装'}[t]||t;}
function bmToolHint(t){
  return ({
    select:'选择：默认工具，不改动房子。点空白处拖动可转视角，滚轮缩放。',
    wall:'建造墙壁：先选墙型（全墙/半墙/栅栏），墙沿网格边线走，按住拖出长度松手成型；横拖横墙、竖拖竖墙、单击一格。',
    floor:'建造地板：点一下铺一格，按住拖出矩形一次铺满一片；Shift + 点把相邻同材质区域刷满。',
    wallErase:'拆墙：只拆墙和门窗，绝不碰地板。点一下只拆命中那一格，长墙切成两段；按住拖可连续拆多格墙。',
    floorErase:'拆地板：只拆地板涂色、二楼预设地板和楼梯，绝不碰墙。点一下拆一格，按住拖出矩形批量拆。',
    door:'门：点一段墙 → 开成门洞（角色可通过）；再点门洞 → 装回墙。',
    window:'窗：点一段墙 → 换成窗（装饰，不可通行）；再点窗 → 装回墙。',
    stair:'楼梯：点一格放一段楼梯（连到二楼，二楼自动开启）。点已有楼梯格可移除。',
    fixtureErase:'拆除硬装：点门 / 窗 / 楼梯即可移除，绝不拆墙壁和地板。按住拖可批量删门窗与楼梯。',
    picker:'滴管：点地板或墙，吸取它的材质和颜色作为当前画笔。'
  })[t]||'';
}
var bmWallType='full';   // 建造墙壁的墙型：full 全墙 / half 半墙 / fence 栅栏
function wallTypeH(wt){return wt==='half'?0.95:(wt==='fence'?0.85:(SHELL_CFG.levelH||2.0));}
function bmWallType_(wt){
  bmWallType=wt;
  document.querySelectorAll('#wallTypeRow .wt').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-wt')===wt);});
  bmHint(bmToolHint('wall')+'  【'+({full:'全墙',half:'半墙',fence:'栅栏'}[wt])+'】');
}
function bmTool_(t){
  bmTool=t;
  if(typeof bmResetPreview==='function')bmResetPreview();
  document.querySelectorAll('#buildBox .btool').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-tool')===t);});
  // 墙壁类型只在「建造墙壁」工具下显示
  var wtg=document.getElementById('wallTypeGroup'),wtr=document.getElementById('wallTypeRow');
  var showWT=(t==='wall');
  if(wtg)wtg.style.display=showWT?'':'none';
  if(wtr)wtr.style.display=showWT?'flex':'none';
  bmHint(bmToolHint(t));
}
function bmRenderMats(){
  var wrap=document.getElementById('bmMats');if(!wrap)return;
  var h='';Object.keys(MAT_KINDS).forEach(function(k){
    h+='<span class="bc'+(k===bmKind?' on':'')+'" onclick="bmKind=\''+k+'\';bmRenderMats()">'+MAT_KINDS[k]+'</span>';
  });wrap.innerHTML=h;
}
function bmSetFloor(f){
  bmFloor=f;
  document.getElementById('bmF0').classList.toggle('on',f===0);
  document.getElementById('bmF1').classList.toggle('on',f===1);
  if(f===1&&!SHELL_CFG.upperOn){bmSnapshot();SHELL_CFG.upperOn=true;buildShell();autoSave();}
  // 视角平滑升到对应编辑楼层
  if(typeof setFloorY==='function'&&typeof floorYAnim!=='undefined'){
    var want=f*(SHELL_CFG.levelH||2.0)+(f?0.12:0);
    floorYAnim={to:want,t0:performance.now()};
  }
  // 网格只显示当前编辑楼层：一楼不显示二楼网格
  if(typeof syncRoomGrid==='function')syncRoomGrid();
  bmHint(bmToolHint(bmTool)+'  【当前 '+(f?'2F 二楼':'1F 一楼')+'】');
}
function toggleBuild(){if(building)exitEditSuite();else switchEditTab('hard');}
function enterBuild(){if(!building)switchEditTab('hard');}
function exitBuild(){if(building)stopBuildCore();}
function enterBuildCore(){
  if(building)return;
  building=true;
  var st=document.getElementById('stage');if(st)st.classList.add('buildmode');
  if(bmBoxEl)bmBoxEl.classList.add('on');
  setRoomGridVisible(!!gridShown);
  updateSnapUI();
  bmRenderMats();
  var cv=document.getElementById('bmColor');if(cv)cv.value=shHex(bmColor);bmColorDraft=bmColor;
  if(bmHintEl)bmHintEl.classList.add('on');
  bmTool_('select');
  updateEditSuiteUI();
  log('进入硬装编辑 · 与软装共用撤销栈，时间照常走','sys');
}
function stopBuildCore(){
  if(!building)return;
  building=false;bmDrag=null;
  var st=document.getElementById('stage');if(st)st.classList.remove('buildmode');
  if(bmBoxEl)bmBoxEl.classList.remove('on');
  setRoomGridVisible(false);
  clearBmPreview();bmLastPrevKey='';
  if(typeof floorYAnim!=='undefined')floorYAnim={to:viewHeight(),t0:performance.now()};
  updateEditSuiteUI();autoSave();
  log('硬装编辑已保存','sys');
}
function bmUndo(){unifiedUndo();}
function bmRedo(){unifiedRedo();}
function bmLevelH(){return SHELL_CFG.levelH||2.0;}
function bmUnhideUpperCell(gx,gz){
  if(bmFloor!==1)return;
  var off=SHELL_CFG.upperCellsOff=SHELL_CFG.upperCellsOff||{};
  delete off[bmKey(gx,gz)];
}
function bmClearUpper(){
  if(!confirm('确定清空二楼？楼板、墙壁、门窗、楼梯都会被删除；可用 ↶ 撤销。'))return;
  bmSnapshot();
  SHELL_CFG.upperOn=false;
  SHELL_CFG.upperWalls=[];
  SHELL_CFG.upperFloorCells={};
  SHELL_CFG.upperCellsOff={};
  SHELL_CFG.stairs=[];
  SHELL_CFG.openings=(SHELL_CFG.openings||[]).filter(function(op){return (op.floor||0)!==1;});
  if(typeof curFloor!=='undefined'&&curFloor){curFloor=0;if(typeof setFloorY==='function')setFloorY(0);}
  if(typeof viewFloor!=='undefined'){viewFloor=0;if(typeof updateFloorBtn==='function')updateFloorBtn();}
  buildShell();autoSave();
  if(bmFloor===1)bmSetFloor(0);else bmHint(bmToolHint(bmTool)+'  【二楼已清空】');
  showToast('⌫','二楼已清空','可点 ↶ 撤销',false);
}
// ---- 地面格子 / 网格边线换算（射线打当前楼层平面）----
var bmPlane=new THREE.Plane(new THREE.Vector3(0,1,0),0),bmPt=new THREE.Vector3();
function bmCell(cx,cy){
  var r=dom.getBoundingClientRect();
  mouse.x=((cx-r.left)/r.width)*2-1;mouse.y=-((cy-r.top)/r.height)*2+1;
  ray.setFromCamera(mouse,camera);
  var out=null;
  // 点墙工具：先做射线对墙段三维盒的命中（斜视角点墙可见面更准，且不受地面落点越界影响）
  var wallHit=null,fixHit=null;
  if(bmTool==='wallErase'||bmTool==='door'||bmTool==='window')wallHit=bmHitWallRay(cx,cy);
  if(bmTool==='fixtureErase')fixHit=bmHitFixtureRay(cx,cy);
  bmPlane.constant=-(bmFloor?(SHELL_CFG.levelH||2.0):0);
  if(ray.ray.intersectPlane(bmPlane,bmPt)){
    var wx=bmPt.x,wz=bmPt.z;
    var gx=Math.round(wx+5.5),gz=Math.round(wz+2.5);
    var inside=gx>=0&&gx<=11&&gz>=0&&gz<=5;
    // 命中墙但地面落点越界（点外墙边缘）：把格坐标夹回范围，仍返回可拆的 cell
    if(inside||wallHit){
      out={gx:Math.max(0,Math.min(11,gx)),gz:Math.max(0,Math.min(5,gz)),wx:wx,wz:wz,
           ex:Math.max(0,Math.min(12,Math.round(wx+6))),
           ez:Math.max(0,Math.min(6,Math.round(wz+3)))};
      if(wallHit)out.wallHit=wallHit;
      if(fixHit)out.fixHit=fixHit;
    }
  }else if(wallHit||fixHit){
    // 射线与地面平行或落在背面，但确实命中墙：给一个夹取的 cell
    out={gx:wallHit.seg.x+5.5|0,gz:wallHit.seg.z+2.5|0,
         wx:wallHit.seg.x,wz:wallHit.seg.z,
         ex:Math.max(0,Math.min(12,Math.round(wallHit.seg.x+6))),
         ez:Math.max(0,Math.min(6,Math.round(wallHit.seg.z+3))),wallHit:wallHit,fixHit:fixHit};
  }
  return out;
}
// 点到墙段/门窗的矩形距离，用来命中沿边线画的墙
function bmWallDist(w,wx,wz){
  var dx=Math.max(Math.abs(wx-w.x)-(w.w||0.14)/2,0);
  var dz=Math.max(Math.abs(wz-w.z)-(w.d||0.14)/2,0);
  return Math.sqrt(dx*dx+dz*dz);
}
function bmWallNear(w,wx,wz,tol){return bmWallDist(w,wx,wz)<= (tol||0.5);}
// 命中鼠标点附近最近的墙段（沿边线画的墙）：阈值略大于半格，点在格子靠墙一侧也能抓到；重叠时优先内墙
function bmHitWall(wx,wz,tol){
  var arr=bmWalls(),best=-1,bd=1e9;tol=tol||0.62;
  for(var i=0;i<arr.length;i++){
    var dd=bmWallDist(arr[i],wx,wz);
    if(dd<=tol&&(dd<bd-0.01||(Math.abs(dd-bd)<=0.01&&arr[i].k!=='outer'&&best>=0&&arr[best].k==='outer'))){bd=dd;best=i;}
  }
  return best<0?null:{seg:arr[best],index:best,dist:bd};
}
// 射线直接命中墙段三维盒：斜视角下点墙的可见面，射线打地面会偏一两格，必须直接对墙体做拾取
function bmHitWallRay(cx,cy){
  var r=dom.getBoundingClientRect();
  mouse.x=((cx-r.left)/r.width)*2-1;mouse.y=-((cy-r.top)/r.height)*2+1;
  ray.setFromCamera(mouse,camera);
  var arr=bmWalls(),yf=bmFloor?(SHELL_CFG.levelH||2.0):0,hgt=bmLevelH(),best=null,bd=1e9,_v=new THREE.Vector3();
  for(var i=0;i<arr.length;i++){
    var w=arr[i],hw=(w.w||0.14)/2,hd=(w.d||0.14)/2;
    var box=new THREE.Box3(new THREE.Vector3(w.x-hw,yf,w.z-hd),
                           new THREE.Vector3(w.x+hw,yf+hgt,w.z+hd));
    if(ray.ray.intersectBox(box,_v)){
      var d=ray.ray.origin.distanceTo(_v);
      if(d<bd){bd=d;best={seg:w,index:i,dist:d,p:{x:_v.x,z:_v.z}};}
    }
  }
  return best;
}
// 射线直接命中门窗洞 / 楼梯：门窗处墙已被挖空，不能靠墙段或地面落点定位（斜视角会偏一格）
function bmHitFixtureRay(cx,cy){
  var r=dom.getBoundingClientRect();
  mouse.x=((cx-r.left)/r.width)*2-1;mouse.y=-((cy-r.top)/r.height)*2+1;
  ray.setFromCamera(mouse,camera);
  var yf=bmFloor?(SHELL_CFG.levelH||2.0):0,hgt=bmLevelH(),best=null,bd=1e9,_v=new THREE.Vector3();
  var ops=SHELL_CFG.openings||[],i,op,ow,od,oh,box,d;
  for(i=0;i<ops.length;i++){
    op=ops[i];if((op.floor||0)!==bmFloor)continue;
    ow=(op.w>=op.d)?Math.max(0.9,op.w||0):0.16;
    od=(op.w>=op.d)?0.16:Math.max(0.9,op.d||0);
    oh=op.h||1.6;
    box=new THREE.Box3(new THREE.Vector3(op.x-ow/2,yf,op.z-od/2),
                       new THREE.Vector3(op.x+ow/2,yf+oh,op.z+od/2));
    if(ray.ray.intersectBox(box,_v)){
      d=ray.ray.origin.distanceTo(_v);
      if(d<bd){bd=d;best={kind:'op',op:op,index:i};}
    }
  }
  var st=SHELL_CFG.stairs||[];
  for(i=0;i<st.length;i++){
    var s=st[i],sx=s.gx-5.5,sz=s.gz-2.5;
    box=new THREE.Box3(new THREE.Vector3(sx-0.47,yf,sz-0.47),
                       new THREE.Vector3(sx+0.47,yf+hgt,sz+0.47));
    if(ray.ray.intersectBox(box,_v)){
      d=ray.ray.origin.distanceTo(_v);
      if(d<bd){bd=d;best={kind:'stair',st:s,index:i};}
    }
  }
  return best;
}
// 高亮门窗 / 楼梯本体（不是脚下的地板格）
function bmPrevFixture(cell){
  var yf=bmFloor?(SHELL_CFG.levelH||2.0):0,cc=0xc79cff,got=0;
  function hl(x,y,z,w,h,d){
    var m=bmTakeMesh('box');m.material=bmPoolMat(cc,0.42,false);
    m.scale.set(w,h,d);m.position.set(x,y,z);
    var e=bmTakeEdge();e.material=bmPoolMat(cc,0.95,true);e.rotation.x=0;
    e.scale.set(w,h,d);e.position.copy(m.position);
  }
  var hit=cell.fixHit;
  if(hit){
    if(hit.kind==='op'){
      var op=hit.op,ow=(op.w>=op.d)?Math.max(0.9,op.w||0):0.16,
          od=(op.w>=op.d)?0.16:Math.max(0.9,op.d||0),oh=op.h||1.6;
      hl(op.x,yf+oh/2,op.z,ow+0.06,oh,od+0.06);return 1;
    }
    var s=hit.st;
    hl(s.gx-5.5,yf+bmLevelH()/2,s.gz-2.5,0.94,bmLevelH(),0.94);return 1;
  }
  // 拖拽批量时 cell 不带射线命中：按格中心近似匹配
  var wx=cell.wx,wz=cell.wz;
  if(typeof wx!=='number'){wx=cell.gx-5.5;wz=cell.gz-2.5;}
  var ops=SHELL_CFG.openings||[];
  for(var k=0;k<ops.length;k++){
    var o=ops[k];if((o.floor||0)!==bmFloor||!bmWallNear(o,wx,wz,0.68))continue;
    var w2=(o.w>=o.d)?Math.max(0.9,o.w||0):0.16,d2=(o.w>=o.d)?0.16:Math.max(0.9,o.d||0),h2=o.h||1.6;
    hl(o.x,yf+h2/2,o.z,w2+0.06,h2,d2+0.06);got++;
  }
  var list=SHELL_CFG.stairs||[];
  for(var j=0;j<list.length;j++)if(list[j].gx===cell.gx&&list[j].gz===cell.gz){
    hl(cell.gx-5.5,yf+bmLevelH()/2,cell.gz-2.5,0.94,bmLevelH(),0.94);got++;
  }
  return got;
}
// ---- 预览（半透明高亮格 / 墙）----
// 性能：对象池复用网格，鼠标移动只改颜色/位置/缩放，绝不逐帧 dispose+new 几何体与材质
var bmPreview=new THREE.Group();room.add(bmPreview);
var _bmPool={plane:[],box:[],edge:[]},_bmPoolUsed={plane:0,box:0,edge:0};
var _bmPlaneGeo=new THREE.PlaneGeometry(0.94,0.94),_bmBoxGeo=new THREE.BoxGeometry(1,1,1);
function bmPoolMat(cc,op,line){
  var key=cc+'_'+op+'_'+(line?'L':'M');
  if(!bmPoolMat._c)bmPoolMat._c={};
  if(!bmPoolMat._c[key])bmPoolMat._c[key]=line
    ?new THREE.LineBasicMaterial({color:cc,transparent:true,opacity:op,depthTest:false})
    :new THREE.MeshBasicMaterial({color:cc,transparent:true,opacity:op,side:THREE.DoubleSide,depthWrite:false,depthTest:false});
  return bmPoolMat._c[key];
}
function bmTakeMesh(kind){
  var arr=_bmPool[kind],i=_bmPoolUsed[kind]++;
  var m=arr[i];
  if(!m){
    m=new THREE.Mesh(kind==='plane'?_bmPlaneGeo:_bmBoxGeo,bmPoolMat(0x4fd8e8,0.4,false));
    if(kind==='plane'){m.rotation.x=-Math.PI/2;}
    m.renderOrder=997;arr[i]=m;bmPreview.add(m);
  }
  m.visible=true;return m;
}
function bmTakeEdge(){
  var arr=_bmPool.edge,i=_bmPoolUsed.edge++;
  var e=arr[i];
  if(!e){
    e=new THREE.LineSegments(new THREE.EdgesGeometry(_bmBoxGeo),bmPoolMat(0x4fd8e8,0.95,true));
    e.renderOrder=999;arr[i]=e;bmPreview.add(e);
  }
  e.visible=true;return e;
}
function clearBmPreview(){
  for(var k in _bmPool){var arr=_bmPool[k];for(var i=0;i<_bmPoolUsed[k];i++)if(arr[i])arr[i].visible=false;_bmPoolUsed[k]=0;}
}
function bmPrevCell(gx,gz,color){
  var yf=bmFloor?(SHELL_CFG.levelH||2.0):0;
  var cc=color||0x4fd8e8;
  // 预览面必须高于地板顶面(约 yf+0.12)，否则被地板遮住看不到高光
  var m=bmTakeMesh('box');
  m.material=bmPoolMat(cc,0.4,false);m.scale.set(0.94,0.02,0.94);m.position.set(gx-5.5,yf+0.15,gz-2.5);
  var e=bmTakeEdge();
  e.material=bmPoolMat(cc,0.95,true);e.rotation.x=0;e.scale.set(0.94,0.02,0.94);e.position.copy(m.position);
}
function bmPrevWall(x,z,w,d){
  var yf=bmFloor?(SHELL_CFG.levelH||2.0):0;
  var m=bmTakeMesh('box');
  m.material=bmPoolMat(0x5fb6c6,0.42,false);
  m.scale.set(w,bmLevelH(),d);m.position.set(x,yf+bmLevelH()/2,z);
}
// 命中墙段时的发光边沿反馈：半透明体 + 高亮描边，让"抓到了哪段墙"一眼可见
// 只高亮命中处一格墙段（而非整面墙）：让预览和删除范围一致
function bmPrevWallCell(seg,color,p){
  var yf=bmFloor?(SHELL_CFG.levelH||2.0):0,hgt=bmLevelH();
  var cc=color||0xff8a6a;
  var horiz=(seg.w||0.14)>=(seg.d||0.14);
  var cx,cz,w,d;
  if(horiz){
    var cut=(p&&typeof p.x==='number')?p.x:seg.x;
    cx=Math.round(cut+5.5)-5.5;cz=seg.z;w=1;d=(seg.d||0.14)+0.04;
  }else{
    var cut2=(p&&typeof p.z==='number')?p.z:seg.z;
    cx=seg.x;cz=Math.round(cut2+2.5)-2.5;w=(seg.w||0.14)+0.04;d=1;
  }
  var m=bmTakeMesh('box');
  m.material=bmPoolMat(cc,0.42,false);m.scale.set(w,hgt,d);m.position.set(cx,yf+hgt/2,cz);
  var e=bmTakeEdge();
  e.material=bmPoolMat(cc,0.95,true);e.rotation.x=0;e.scale.set(w,hgt,d);e.position.copy(m.position);
}
function bmPrevWallGlow(seg,color){
  var yf=bmFloor?(SHELL_CFG.levelH||2.0):0,hgt=bmLevelH();
  var w=(seg.w||0.14)+0.05,d=(seg.d||0.14)+0.05;
  var m=bmTakeMesh('box');
  m.material=bmPoolMat(color,0.3,false);m.scale.set(w,hgt,d);m.position.set(seg.x,yf+hgt/2,seg.z);
  var e=bmTakeEdge();
  e.material=bmPoolMat(color,0.95,true);e.rotation.x=0;e.scale.set(w,hgt,d);e.position.copy(m.position);
}
function bmPreviewDrag(cell){
  if(bmTool==='select'){clearBmPreview();return;}
  clearBmPreview();
  if(!cell)return;
  if(!bmDrag){
    // 拆硬装：射线命中的门窗/楼梯本体高亮，绝不画地板格
    if(bmTool==='fixtureErase'){bmPrevFixture(cell);return;}
    // 拆墙 / 门窗：命中墙时只高亮命中那一格；拆地板高亮格
    if(bmTool==='wallErase'||bmTool==='door'||bmTool==='window'){
      var wx=cell.wx,wz=cell.wz;
      if(typeof wx!=='number'){wx=cell.gx-5.5;wz=cell.gz-2.5;}
      var hit=cell.wallHit&&cell.wallHit.seg?cell.wallHit:bmHitWall(wx,wz,0.62);
      if(hit){
        if(bmTool==='wallErase')bmPrevWallCell(hit.seg,0xff8a6a,hit.p||{x:wx,z:wz});
        else bmPrevWallCell(hit.seg,bmTool==='door'?0x7ee0a6:0x6ad0ff,hit.p||{x:wx,z:wz});  // 门绿/窗蓝，只亮命中一格
        return;
      }
      // 拆墙/门/窗没抓到墙就完全不预览，绝不在地板上画高亮格
      if(bmTool==='door'||bmTool==='window'||bmTool==='wallErase')return;
    }
    bmPrevCell(cell.gx,cell.gz,(bmTool==='floorErase')?0xff9a86:undefined);return;
  }
  var a=bmDrag,b=cell;
  if(bmTool==='wall'){
    var seg=bmWallOfDrag({gx:a.gx0,gz:a.gz0,ex:a.ex0,ez:a.ez0},b);
    bmPrevWall(seg.x,seg.z,seg.w,seg.d);
  }else if(bmTool==='wallErase'){
    // 拆墙拖拽：逐格只做墙命中高亮，绝不画地板格（避免高亮跑到地板上）
    var sx=Math.min(a.gx0,b.gx),ex2=Math.max(a.gx0,b.gx),sz=Math.min(a.gz0,b.gz),ez2=Math.max(a.gz0,b.gz);
    for(var xx=sx;xx<=ex2;xx++)for(var zz=sz;zz<=ez2;zz++){
      var wh=bmHitWall(xx-5.5,zz-2.5,0.34);
      if(wh)bmPrevWallCell(wh.seg,0xff8a6a,{x:xx-5.5,z:zz-2.5});
    }
  }else if(bmTool==='window'){
    // 窗拖拽：高亮到连续墙的末端（遇门洞/缺口停住）
    var hit=a.wallHit0&&a.wallHit0.seg?a.wallHit0:bmHitWall(a.wx0!==undefined?a.wx0:a.gx0-5.5,a.wz0!==undefined?a.wz0:a.gz0-2.5,0.62);
    if(hit){
      var sp=bmWinSpan({wallHit:a.wallHit0,wx:a.wx0,wz:a.wz0},b,hit.seg);
      for(var g=sp.loG;g<=sp.hiG;g++)bmPrevWallCell(hit.seg,0x6ad0ff,sp.horiz?{x:g-5.5,z:sp.line}:{x:sp.line,z:g-2.5});
    }
  }else if(bmTool==='fixtureErase'){
    // 拆硬装拖拽：逐格按中心近似匹配门窗/楼梯高亮，不画地板
    var sx=Math.min(a.gx0,b.gx),ex2=Math.max(a.gx0,b.gx),sz=Math.min(a.gz0,b.gz),ez2=Math.max(a.gz0,b.gz);
    for(var xx=sx;xx<=ex2;xx++)for(var zz=sz;zz<=ez2;zz++)
      bmPrevFixture({gx:xx,gz:zz,wx:xx-5.5,wz:zz-2.5});
  }else if(bmTool==='floor'||bmTool==='floorErase'){
    var col=(bmTool==='floorErase')?0xff9a86:0x8fd8a0;
    for(var x=Math.min(a.gx0,b.gx);x<=Math.max(a.gx0,b.gx);x++)
      for(var z=Math.min(a.gz0,b.gz);z<=Math.max(a.gz0,b.gz);z++)bmPrevCell(x,z,col);
  }else bmPrevCell(cell.gx,cell.gz);
}
// 由网格边线推导墙段：横墙贴 z 边线，竖墙贴 x 边线；不再穿过格子中心
function bmWallOfDrag(a,b){
  var ex0=a.ex,ez0=a.ez,ex1=b.ex,ez1=b.ez;
  if(typeof ex0!=='number'){ex0=a.gx;ez0=a.gz;ex1=b.gx;ez1=b.gz;}
  var dx=Math.abs(ex1-ex0),dz=Math.abs(ez1-ez0);
  if(dx>=dz){
    var lo=Math.min(ex0,ex1),hi=Math.max(ex0,ex1),len=Math.max(1,hi-lo);
    return {x:(hi>lo)?((lo+hi)/2-6):(ex0-5.5),z:ez0-3,w:len,d:0.14};
  }
  var zlo=Math.min(ez0,ez1),zhi=Math.max(ez0,ez1),dlen=Math.max(1,zhi-zlo);
  return {x:ex0-6,z:(zhi>zlo)?((zlo+zhi)/2-3):(ez0-2.5),w:0.14,d:dlen};
}
function bmWalls(){return bmFloor?(SHELL_CFG.upperWalls=SHELL_CFG.upperWalls||[]):(SHELL_CFG.walls=SHELL_CFG.walls||[]);}
function bmCells(){return bmFloor?(SHELL_CFG.upperFloorCells=SHELL_CFG.upperFloorCells||{}):(SHELL_CFG.floorCells=SHELL_CFG.floorCells||{});}
function bmKey(gx,gz){return gx+','+gz;}
function bmCommit(){buildShell();autoSave();}
// ---- 各工具：按下 / 拖拽 / 抬起 ----
function bmDown(e){
  if(bmTool==='select')return;
  if(typeof bmResetPreview==='function')bmResetPreview();
  var cell=bmCell(e.clientX,e.clientY);
  if(!cell)return;
  bmDrag={gx0:cell.gx,gz0:cell.gz,ex0:cell.ex,ez0:cell.ez,wx0:cell.wx,wz0:cell.wz,wallHit0:cell.wallHit,fixHit0:cell.fixHit,
          gx1:cell.gx,gz1:cell.gz,ex1:cell.ex,ez1:cell.ez,wx1:cell.wx,wz1:cell.wz};
  // 即时型工具：楼梯 / 滴管 / 门 / 窗 在按下时执行；拆除支持拖拽批量
  if(bmTool==='stair'){bmDoStair(cell);bmDrag=null;}
  else if(bmTool==='picker'){bmDoPicker(cell);bmDrag=null;}
  else if(bmTool==='door'){bmDoDoor(cell,'door');bmDrag=null;}
  else if(bmTool==='window'){/* 窗拖拽成型，bmUp 落位；单击仍走 bmDoDoor */}
  bmPreviewDrag(cell);
}
var bmLastPrevKey='';                       // 预览去抖：同一格不重复重建
function bmResetPreview(){bmLastPrevKey='';clearBmPreview();}
function bmMove(e){
  if(bmTool==='select')return;
  if(e&&e.buttons&&(e.buttons&6))return;    // 右键/中键按下=转视角/平移，绝不触发建造（误触主因之一）
  var cell=bmCell(e.clientX,e.clientY);
  if(!cell)return;
  bmHoverCell=cell;
  if(bmDrag&&(bmTool==='wall'||bmTool==='floor'||bmTool==='floorErase'||bmTool==='wallErase'||bmTool==='window')){
    bmDrag.gx1=cell.gx;bmDrag.gz1=cell.gz;bmDrag.ex1=cell.ex;bmDrag.ez1=cell.ez;bmDrag.wx1=cell.wx;bmDrag.wz1=cell.wz;bmDrag.wallHit1=cell.wallHit;   // 窗拖拽终点跟随鼠标
  }
  // 预览去抖：格子/拖拽起点/工具三者都没变就跳过，避免每像素都重建高亮
  var d=bmDrag;
  var key=bmTool+'|'+cell.gx+','+cell.gz+','+cell.ex+','+cell.ez+
          '|'+(d?d.gx0+','+d.gz0+','+d.gx1+','+d.gz1:'h')+
          '|'+(cell.wallHit&&cell.wallHit.seg?cell.wallHit.seg.x+','+cell.wallHit.seg.z:'');
  if(key===bmLastPrevKey)return;
  bmLastPrevKey=key;
  bmPreviewDrag(cell);
}
function bmUp(e){
  if(!bmDrag)return;
  var d=bmDrag;bmDrag=null;clearBmPreview();
  var a={gx:d.gx0,gz:d.gz0,ex:d.ex0,ez:d.ez0,wx:d.wx0,wz:d.wz0,wallHit:d.wallHit0,fixHit:d.fixHit0},
      b={gx:d.gx1,gz:d.gz1,ex:d.ex1,ez:d.ez1,wx:d.wx1,wz:d.wz1,wallHit:d.wallHit1};
  if(bmTool==='wall')bmDoWall(a,b);
  else if(bmTool==='floor')bmDoPaint(a,b,!!(e&&e.shiftKey));
  else if(bmTool==='wallErase'||bmTool==='floorErase'||bmTool==='fixtureErase')bmDoEraseArea(a,b);
  else if(bmTool==='window')bmDoWindowDrag(a,b);
}
// 同一边线是否已有墙段（重叠即视为同一面墙，避免叠加出现双层）
function bmWallOverlapExists(seg){
  var arr=bmWalls(),horiz=seg.w>=seg.d;
  for(var i=0;i<arr.length;i++){
    var w=arr[i];if((w.w>=w.d)!==horiz)continue;
    if(horiz){
      if(Math.abs(w.z-seg.z)>0.25)continue;
      var l1=w.x-w.w/2,r1=w.x+w.w/2,l2=seg.x-seg.w/2,r2=seg.x+seg.w/2;
      if(Math.min(r1,r2)-Math.max(l1,l2)>0.12)return true;
    }else{
      if(Math.abs(w.x-seg.x)>0.25)continue;
      var t1=w.z-w.d/2,b1=w.z+w.d/2,t2=seg.z-seg.d/2,b2=seg.z+seg.d/2;
      if(Math.min(b1,b2)-Math.max(t1,t2)>0.12)return true;
    }
  }
  return false;
}
// 门窗洞口所在位置不许新建任何墙（含栅栏），避免栏杆穿门穿窗
function bmOpeningOverlapExists(seg){
  var horiz=seg.w>=seg.d,line=horiz?seg.z:seg.x,p0=horiz?(seg.x-seg.w/2):(seg.z-seg.d/2),p1=horiz?(seg.x+seg.w/2):(seg.z+seg.d/2);
  var ops=SHELL_CFG.openings||[];
  for(var i=0;i<ops.length;i++){
    var op=ops[i];if((op.floor||0)!==bmFloor)continue;
    if((op.w>=op.d)!==horiz)continue;
    if(Math.abs((horiz?op.z:op.x)-line)>0.25)continue;
    var o0=horiz?(op.x-op.w/2):(op.z-op.d/2),o1=horiz?(op.x+op.w/2):(op.z+op.d/2);
    if(Math.min(p1,o1)-Math.max(p0,o0)>0.05)return true;
  }
  return false;
}
function bmDoWall(a,b){
  var seg=bmWallOfDrag(a,b);
  var wt=bmWallType, wh=wallTypeH(wt);
  if(bmOpeningOverlapExists(seg)){
    showToast('▭','这里是门/窗','先拆掉门窗再在这建墙',false);
    bmHint('门窗洞口不能建墙（栅栏也不行） · 换个位置');
    return;
  }
  if(bmWallOverlapExists(seg)){
    showToast('▭','这里已经有墙了','一个位置只保留一面墙',false);
    bmHint('这面墙已存在，未重复建造 · 可换条边线或先拆墙');
    return;
  }
  bmSnapshot();
  bmWalls().push({x:seg.x,z:seg.z,w:seg.w,d:seg.d,h:wh,k:'inner',wt:wt});
  bmCommit();
  showToast('▭','已建'+({full:'全墙',half:'半墙',fence:'栅栏'}[wt]),'继续拖可接着建',false);
}
function bmDoPaint(a,b,shift){
  var cells=bmCells(),cfg={kind:bmKind,color:bmColor,img:null};
  bmSnapshot();
  if(shift){
    // 先取起点格"当前材质"作为目标色，BFS 找所有同材质连通格统一刷成新画笔
    function matAt(gx,gz){
      var k=gx+','+gz,c=cells[k];if(c)return (c.kind||'')+':'+(c.color||'');
      if(bmFloor===1){
        if((SHELL_CFG.upperCellsOff||{})[k])return '';
        var u=upperDefaultCfg(gx,gz);return u?((u.kind||'')+':'+(u.color||'')):'';
      }
      var z=bmZoneOf(gx,gz);return z?((z.kind||'')+':'+(z.color||'')):'';
    }
    var target=matAt(a.gx,a.gz),seen={},q=[[a.gx,a.gz]],cnt=0;
    while(q.length){
      var p=q.shift(),k=p[0]+','+p[1];if(seen[k])continue;seen[k]=1;
      if(p[0]<0||p[0]>11||p[1]<0||p[1]>5)continue;
      if(matAt(p[0],p[1])!==target)continue;
      bmUnhideUpperCell(p[0],p[1]);
      cells[k]={kind:cfg.kind,color:cfg.color,img:null};cnt++;
      q.push([p[0]+1,p[1]]);q.push([p[0]-1,p[1]]);q.push([p[0],p[1]+1]);q.push([p[0],p[1]-1]);
    }
    showToast('▨','刷满 '+cnt+' 格','',false);
  }else{
    var x0=Math.min(a.gx,b.gx),x1=Math.max(a.gx,b.gx),z0=Math.min(a.gz,b.gz),z1=Math.max(a.gz,b.gz);
    for(var gx=x0;gx<=x1;gx++)for(var gz=z0;gz<=z1;gz++){
      bmUnhideUpperCell(gx,gz);
      cells[bmKey(gx,gz)]={kind:cfg.kind,color:cfg.color,img:null};
    }
  }
  bmCommit();
}
// 找某格当前所属的基础分区（用于 flood fill 判断同色）
function bmZoneOf(gx,gz){
  var f=SHELL_CFG.floors||{};
  if(gx>=0&&gx<=3&&gz>=0&&gz<=2)return f.kitchen;
  if(gx>=0&&gx<=3&&gz>=3&&gz<=5)return f.bathroom;
  if(gx>=4&&gx<=7)return f.living;
  if(gx>=8&&gx<=11&&gz>=0&&gz<=2)return f.bedroom;
  return f.balcony;
}
function bmDoStair(cell){
  var list=SHELL_CFG.stairs=SHELL_CFG.stairs||[];
  for(var i=0;i<list.length;i++)if(list[i].gx===cell.gx&&list[i].gz===cell.gz){
    bmSnapshot();list.splice(i,1);bmCommit();showToast('☰','已移除楼梯','',false);return;
  }
  bmSnapshot();list.push({gx:cell.gx,gz:cell.gz,dir:'x'});
  if(!SHELL_CFG.upperOn)SHELL_CFG.upperOn=true;
  bmCommit();showToast('☰','已放楼梯','走到楼梯格自动上下楼',false);
}
// 拆墙：只处理墙段 + 门窗，绝不碰地板；命中处切一格，长墙切成两段
function bmEraseWallOne(cell,batch){
  var wx=cell.wx,wz=cell.wz;
  if(typeof wx!=='number'||typeof wz!=='number'){wx=cell.gx-5.5;wz=cell.gz-2.5;}
  var arr=bmWalls(),hit=null;
  if(cell.wallHit&&cell.wallHit.seg){var wi=arr.indexOf(cell.wallHit.seg);if(wi>=0)hit={seg:cell.wallHit.seg,index:wi};}
  if(!hit)hit=bmHitWall(wx,wz,0.62);
  if(hit){
    // 单击/拖拽都只删命中点附近一格；长墙切成两段保留其余，不再一点删整面
    var w=hit.seg,horiz=(w.w||0.14)>=(w.d||0.14);
    var span=horiz?(w.w||0.14):(w.d||0.14);
    var cut=horiz?((hit.p&&typeof hit.p.x==='number')?hit.p.x:wx)
                :((hit.p&&typeof hit.p.z==='number')?hit.p.z:wz);
    var lo,hi,cc;
    if(horiz){
      lo=w.x-(w.w||0.14)/2;hi=w.x+(w.w||0.14)/2;
      cc=Math.round(cut+5.5)-5.5;
      var a=Math.max(lo,cc-0.5),b=Math.min(hi,cc+0.5);
      if(span>1.05&&b-a>0.05){
        arr.splice(hit.index,1);
        if(a-lo>0.05)arr.push(Object.assign({},w,{x:(lo+a)/2,w:a-lo}));
        if(hi-b>0.05)arr.push(Object.assign({},w,{x:(b+hi)/2,w:hi-b}));
        return 1;
      }
    }else{
      lo=w.z-(w.d||0.14)/2;hi=w.z+(w.d||0.14)/2;
      cc=Math.round(cut+2.5)-2.5;
      var a2=Math.max(lo,cc-0.5),b2=Math.min(hi,cc+0.5);
      if(span>1.05&&b2-a2>0.05){
        arr.splice(hit.index,1);
        if(a2-lo>0.05)arr.push(Object.assign({},w,{z:(lo+a2)/2,d:a2-lo}));
        if(hi-b2>0.05)arr.push(Object.assign({},w,{z:(b2+hi)/2,d:hi-b2}));
        return 1;
      }
    }
    arr.splice(hit.index,1);   // 一格短墙整段删
  }
  // 门窗：命中墙段或点框都可删（归拆墙，与地板无关）
  var ops=SHELL_CFG.openings||[],oh=0;
  for(var m=ops.length-1;m>=0;m--)if((ops[m].floor||0)===bmFloor&&bmWallNear(ops[m],wx,wz,0.55)){ops.splice(m,1);oh++;}
  return (hit?1:0)+oh;
}
// 拆地板：只处理地板涂色 / 二楼预设地板 / 楼梯，绝不碰墙
function bmEraseFloorOne(cell){
  var hits=0,cells=bmCells(),k=bmKey(cell.gx,cell.gz);
  if(cells[k]){delete cells[k];hits++;}
  if(bmFloor===1&&upperDefaultCfg(cell.gx,cell.gz)){
    var off=SHELL_CFG.upperCellsOff=SHELL_CFG.upperCellsOff||{};
    if(!off[k]){off[k]=true;hits++;}
  }
  var list=SHELL_CFG.stairs||[];
  for(var j=list.length-1;j>=0;j--)if(list[j].gx===cell.gx&&list[j].gz===cell.gz){list.splice(j,1);hits++;}
  return hits;
}
// 拆除硬装：只删门 / 窗 / 楼梯，绝不拆墙壁和地板
function bmEraseFixtureOne(cell){
  var hits=0,ops=SHELL_CFG.openings||[],list=SHELL_CFG.stairs||[];
  // 优先用射线命中的门窗/楼梯本体（斜视角下地面落点会偏一格）
  if(cell.fixHit){
    var f=cell.fixHit;
    if(f.kind==='op'){
      var oi=ops.indexOf(f.op);if(oi>=0){ops.splice(oi,1);return 1;}
    }else{
      var si=list.indexOf(f.st);if(si>=0){list.splice(si,1);return 1;}
    }
  }
  var wx=cell.wx,wz=cell.wz;
  if(typeof wx!=='number'){wx=cell.gx-5.5;wz=cell.gz-2.5;}
  for(var m=ops.length-1;m>=0;m--){
    if(((ops[m].floor||0)!==bmFloor))continue;
    if(bmWallNear(ops[m],wx,wz,0.62)){ops.splice(m,1);hits++;}
  }
  for(var j=list.length-1;j>=0;j--)
    if(list[j].gx===cell.gx&&list[j].gz===cell.gz){list.splice(j,1);hits++;}
  return hits;
}
function bmEraseOne(cell,batch){
  if(bmTool==='fixtureErase')return bmEraseFixtureOne(cell);
  return (bmTool==='wallErase')?bmEraseWallOne(cell,batch):bmEraseFloorOne(cell);
}
function bmDoErase(cell){bmDoEraseArea(cell,cell);}
function bmDoEraseArea(a,b){
  bmSnapshot();
  var hits=0;
  var single=(a.gx===b.gx&&a.gz===b.gz);   // 按坐标判单击，不能用 a===b（bmUp 每次 new 对象）
  if(single){
    hits=bmEraseOne(a,false);              // 带射线命中信息：命中墙只删墙
  }else{
    var x0=Math.min(a.gx,b.gx),x1=Math.max(a.gx,b.gx),z0=Math.min(a.gz,b.gz),z1=Math.max(a.gz,b.gz);
    for(var gx=x0;gx<=x1;gx++)for(var gz=z0;gz<=z1;gz++)hits+=bmEraseOne({gx:gx,gz:gz},true);
  }
  if(hits)bmCommit();else bmHist.pop();
  showToast('⌫',hits?('已拆除 '+hits+' 处'):'这里没有可拆的东西','',false);
}
function bmDoPicker(cell){
  var cells=bmCells(),cfg=cells[bmKey(cell.gx,cell.gz)];
  if(!cfg&&bmFloor===1)cfg=upperDefaultCfg(cell.gx,cell.gz);
  if(!cfg)cfg=bmZoneOf(cell.gx,cell.gz);
  if(cfg&&cfg.kind){bmKind=cfg.kind;if(typeof cfg.color==='number')bmColor=cfg.color;bmRenderMats();
    var cv=document.getElementById('bmColor');if(cv)cv.value=shHex(bmColor);bmColorDraft=bmColor;
    showToast('◈','已吸取材质',MAT_KINDS[bmKind]||bmKind,false);}
}
// 点在空处时，按最近的网格边线补一段一格墙
function bmLineWallAt(cell){
  var ex=(typeof cell.ex==='number')?cell.ex:(cell.gx+1);
  var ez=(typeof cell.ez==='number')?cell.ez:(cell.gz+1);
  var wx=(typeof cell.wx==='number')?cell.wx:(cell.gx-5.5);
  var wz=(typeof cell.wz==='number')?cell.wz:(cell.gz-2.5);
  if(Math.abs(wz-(ez-3))<=Math.abs(wx-(ex-6)))return {x:cell.gx-5.5,z:ez-3,w:1,d:0.14};
  return {x:ex-6,z:cell.gz-2.5,w:0.14,d:1};
}
// 门窗开合工具：门=固定一格并吸附到网格；窗=可拖多格。都必须点在已有墙上。
// 关键修复：命中墙段后不再整段删掉，而是【命中处那一格】挖掉，墙的左右两段都保留。
function bmDoorWindowSpan(cellA,cellB,isWin){
  var wx=cellA.wx,wz=cellA.wz;
  if(typeof wx!=='number'){wx=(typeof cellA.gx==='number'?cellA.gx-5.5:NaN);}
  if(typeof wz!=='number'){wz=(typeof cellA.gz==='number'?cellA.gz-2.5:NaN);}
  // 命中墙段：优先射线精确命中，退回地面附近吸附
  var seg=null,idx=-1;
  if(cellA.wallHit&&cellA.wallHit.seg){seg=cellA.wallHit.seg;idx=bmWalls().indexOf(seg);}
  if(idx<0){var wh=bmHitWall(wx,wz,0.62);if(wh){seg=wh.seg;idx=wh.index;}}
  return {seg:seg,idx:idx,wx:wx,wz:wz};
}
// 在一条墙段上按主轴坐标区间 [lo,hi] 挖洞：返回保留下来的墙段数组 + 洞对象
// horiz 墙沿 x 方向（z 固定、厚 d）；竖墙沿 z 方向（x 固定、厚 w）
function bmWallMinusHole(w,lo,hi,isWin,H){
  var horiz=w.w>=w.d, th=horiz?(w.d||0.14):(w.w||0.14);
  var a0=horiz?(w.x-w.w/2):(w.z-w.d/2);   // 墙沿主轴起点
  var a1=horiz?(w.x+w.w/2):(w.z+w.d/2);   // 墙沿主轴终点
  lo=Math.max(a0,Math.min(a1,lo));hi=Math.max(a0,Math.min(a1,hi));
  // 门窗洞主轴至少 0.9 格：墙段太短时以中点为心扩到 0.9；仍不够就用整段，绝不生成 0 宽洞（门扇会变负、只剩框）
  var MINOP=0.9;
  if(hi-lo<MINOP){
    var mid=(lo+hi)/2;lo=Math.max(a0,mid-MINOP/2);hi=Math.min(a1,mid+MINOP/2);
    if(hi-lo<MINOP){lo=a0;hi=a1;}
  }
  var keeps=[];
  if(lo-a0>0.09)keeps.push(horiz?{x:(a0+lo)/2,z:w.z,w:lo-a0,d:th}:{x:w.x,z:(a0+lo)/2,w:th,d:lo-a0});
  if(a1-hi>0.09)keeps.push(horiz?{x:(hi+a1)/2,z:w.z,w:a1-hi,d:th}:{x:w.x,z:(hi+a1)/2,w:th,d:a1-hi});
  keeps.forEach(function(k){k.h=w.h||H;k.k=w.k||'inner';if(w.wt)k.wt=w.wt;});
  var op=horiz?{x:(lo+hi)/2,z:w.z,w:hi-lo,d:th}:{x:w.x,z:(lo+hi)/2,w:th,d:hi-lo};
  op.h=H;op.floor=bmFloor;op.win=!!isWin;
  return {keeps:keeps,op:op,horiz:horiz};
}
function bmDoDoor(cell,mode){
  var isWin=(mode==='window');
  var hit=bmDoorWindowSpan(cell,cell,isWin),arr=bmWalls(),H=bmLevelH();
  bmSnapshot();
  if(hit.idx>=0&&hit.seg){
    var w=hit.seg;
    // 门固定一格：吸附到命中点所在格中心；窗默认也一格（拖拽可扩，见 bmUp）
    var gx=Math.round(hit.wx+5.5),gz=Math.round(hit.wz+2.5);   // 用命中点（已含 gx/gz 回退），别直接取 cell.wx
    var horiz=w.w>=w.d;
    var c=horiz?(gx-5.5):(gz-2.5);           // 主轴格中心
    var half=0.5;                             // 固定一格
    var r=bmWallMinusHole(w,c-half,c+half,isWin,H);
    arr.splice(hit.idx,1);
    r.keeps.forEach(function(k){arr.push(k);});
    SHELL_CFG.openings=SHELL_CFG.openings||[];
    SHELL_CFG.openings.push(r.op);
    bmCommit();
    showToast('▣',isWin?'已开窗':'已开门','墙已保留其余部分 · 点工具可继续',false);
    if(typeof bmTool_==='function')bmTool_('select');   // 放一次即回选择，避免误点
    return;
  }
  // 点到已有的门窗：装回墙（仍是"必须点在已有结构上"）
  var wx=hit.wx,wz=hit.wz,ops=SHELL_CFG.openings||[],oh=-1,od=1e9;
  for(var k=0;k<ops.length;k++){
    if((ops[k].floor||0)!==bmFloor)continue;
    var kd=bmWallDist(ops[k],wx,wz);if(kd<=0.62&&kd<od){od=kd;oh=k;}
  }
  if(oh>=0){
    var op=ops[oh];ops.splice(oh,1);
    var ohz=op.w>=op.d;
    arr.push({x:op.x,z:op.z,w:ohz?(op.w||1):0.14,d:ohz?0.14:(op.d||1),h:H,k:'inner'});
    bmCommit();showToast('▣','已装回墙','',false);
    if(typeof bmTool_==='function')bmTool_('select');
    return;
  }
  bmHistPop();   // 空地：撤销刚才的快照，不生成任何东西
  showToast('▣','这里没有墙','门/窗只能建在已有墙壁上',false);
}
// 窗拖拽：优先取墙面射线命中点，避免斜视角下地面落点偏格
function bmWinPt(hit,wx,wz){return (hit&&hit.p)?hit.p:{x:wx,z:wz};}
// 起点到终点之间只取连续有墙的一段；返回格边界，N 格就是 N 格宽
function bmWinSpan(a,b,w){
  var horiz=w.w>=w.d,line=horiz?w.z:w.x;
  var pa=bmWinPt(a.wallHit,a.wx,a.wz),pb=bmWinPt(b.wallHit,b.wx,b.wz);
  var g0=horiz?Math.round(pa.x+5.5):Math.round(pa.z+2.5);
  var g1=horiz?Math.round(pb.x+5.5):Math.round(pb.z+2.5);
  if(!isFinite(g0)||!isFinite(g1))g1=g0;
  var step=g1>=g0?1:-1,gl=g0;
  function wallAt(g){
    var p=horiz?{x:g-5.5,z:line}:{x:line,z:g-2.5},wh=bmHitWall(p.x,p.z,0.3);
    return (wh&&Math.abs((horiz?wh.seg.z:wh.seg.x)-line)<=0.25)?wh:null;
  }
  for(var g=g0+step;g!==g1+step;g+=step){if(!wallAt(g))break;gl=g;}
  var loG=Math.min(g0,gl),hiG=Math.max(g0,gl);
  return {loG:loG,hiG:hiG,horiz:horiz,line:line,
          c0:horiz?(loG-6):(loG-3),c1:horiz?(hiG+0.5-5.5):(hiG+0.5-2.5)};
}
// 大窗可以跨多条墙段：同一条墙线上所有相交墙段一起挖掉，只生成一个整窗
function bmDoWindowDrag(a,b){
  var hit=bmDoorWindowSpan(a,a,true),arr=bmWalls(),H=bmLevelH();
  // 起点落在门洞上：直接把门改成窗，避免出现“空框”（有门扇/无玻璃）
  var ops=SHELL_CFG.openings||[],oi=-1,od=1e9;
  for(var k=0;k<ops.length;k++){
    if((ops[k].floor||0)!==bmFloor)continue;
    var kd=bmWallDist(ops[k],hit.wx,hit.wz);if(kd<=0.62&&kd<od){od=kd;oi=k;}
  }
  if(oi>=0&&!ops[oi].win){
    bmSnapshot();ops[oi].win=true;ops[oi].h=H;bmCommit();
    showToast('⊞','门已改成窗','玻璃已补上',false);
    if(typeof bmTool_==='function')bmTool_('select');return;
  }
  if(hit.idx<0||!hit.seg){bmDoDoor(a,'window');return;}
  var w=hit.seg,sp=bmWinSpan(a,b,w),c0=sp.c0,c1=sp.c1,line=sp.line,horiz=sp.horiz;
  bmSnapshot();
  var targets=[];
  for(var i=0;i<arr.length;i++){
    var s=arr[i];if((s.w>=s.d)!==horiz)continue;
    if(Math.abs((horiz?s.z:s.x)-line)>0.25)continue;
    var a0=horiz?(s.x-s.w/2):(s.z-s.d/2),a1=horiz?(s.x+s.w/2):(s.z+s.d/2);
    if(Math.min(a1,c1)-Math.max(a0,c0)>0.05)targets.push({seg:s,idx:i});
  }
  if(!targets.length){bmHistPop();showToast('▣','这里没有墙','门/窗只能建在已有墙壁上',false);return;}
  var op=null;
  for(var t=targets.length-1;t>=0;t--){
    var r=bmWallMinusHole(targets[t].seg,c0,c1,true,H);
    arr.splice(targets[t].idx,1);r.keeps.forEach(function(k){arr.push(k);});
    if(!op)op=r.op;
  }
  if(op){SHELL_CFG.openings=SHELL_CFG.openings||[];SHELL_CFG.openings.push(op);}
  bmCommit();showToast('⊞','已开'+(sp.hiG-sp.loG+1)+'格窗','连续墙面 · 拖拽成型',false);
  if(typeof bmTool_==='function')bmTool_('select');
}
// 撤销最近一次 unifiedSnapshot（空地误点用）
function bmHistPop(){
  if(typeof unifiedUndo==='function'&&typeof editHist!=='undefined'&&editHist.length)unifiedUndo(true);
}
// ---- 事件挂接：建造态下接管左键，视角仍可用右键拖 / 滚轮缩放 ----
dom.addEventListener('mousedown',function(e){
  if(!building||e.button!==0)return;
  if(bmTool==='select')return;   // 选择模式=常态鼠标：左键拖转视角、滚轮缩放，完全不接管
  e.preventDefault();e.stopPropagation();
  bmDown(e);
},true);
// 建造态鼠标：只在画布上响应，鼠标划到工具箱/家具库/顶部条时不建造不误触
window.addEventListener('mousemove',function(e){
  if(!building)return;
  if(e.target!==dom)return;              // 指针在 UI 元素上：交给 UI，不触发建造
  bmMove(e);
},true);
window.addEventListener('mouseup',function(e){if(building&&bmDrag)bmUp(e);},true);
// 建造态：右键拖动仍转视角（沿用已有视角逻辑，这里不拦截 contextmenu，只避免误触动作菜单）

// 删除家具 = 收进仓库（不再永久消失），可从仓库再次取出摆放或卖掉
function returnFurnToWarehouse(f){
  if(!f||typeof LIFE==='undefined'||!LIFE.warehouse)return false;
  var baseId=f.baseId||f.id;
  if(!LIB_BY_ID[baseId])baseId=f.id;
  if(!LIB_BY_ID[baseId])return false;
  LIFE.warehouse.push({id:baseId,n:f.name,ic:(LIB_ICON[baseId]||BASE_ICON[baseId]||'🪑'),price:furnPrice(baseId)});
  return true;
}
function delCurrentFurn(){
  if(!editing)return;
  unifiedSnapshot();
  var f=editing,nm=f.name;
  var ok=returnFurnToWarehouse(f);
  removeLibFurn(f);
  if(ok){
    lifeSave();
    if(typeof renderLibWarehouse==='function')renderLibWarehouse();
    if(typeof renderLife==='function')renderLife();
  }
  setAct('已把 <span class="on">'+nm+'</span> 收进仓库 · Ctrl+Z 可撤销');
  showToast('📦',ok?'已收进仓库':'已移除',nm+(ok?' · 到仓库可再次取出摆放':''),false);
}
function saveEdit(){exitEdit(true);}
function cancelEdit(){exitEdit(false);}
function moveFurnToWorld(f,wx,wz){
  wx=Math.max(-5.5,Math.min(5.5,wx));wz=Math.max(-2.5,Math.min(2.5,wz));
  if(Math.abs(wx-f.x)<0.001&&Math.abs(wz-f.z)<0.001)return;
  f.x=wx;f.z=wz;
  if(f.node)f.node.position.set(f.x,floorBase(f),f.z);
  if(f.lamp){f.lamp.light.position.set(f.x,lampY(f),f.z);f.lamp.bulb.position.set(f.x,lampY(f),f.z);}
  showEditCells(f);updateHud();
  if(!target){
    var cgx=Math.round(spr.position.x+5.5),cgz=Math.round(spr.position.z+2.5);
    if(furnCells(f).some(function(c){return c[0]===cgx&&c[1]===cgz;}))unstick();
  }
}
function moveFurnTo(f,gx,gz){
  gx=Math.max(0,Math.min(11,gx));gz=Math.max(0,Math.min(5,gz));
  if(gx===Math.round(f.x+5.5)&&gz===Math.round(f.z+2.5))return;
  moveFurnToWorld(f,gx-5.5,gz-2.5);
}
function editNudge(dx,dz){
  if(!editing)return;
  var step=gridStep();unifiedSnapshot();
  moveFurnToWorld(editing,editing.x+dx*step,editing.z+dz*step);fxAtFurn(editing);
}
function beginFurnDrag(f,cx,cy){
  var r=dom.getBoundingClientRect();
  mouse.x=((cx-r.left)/r.width)*2-1;mouse.y=-((cy-r.top)/r.height)*2+1;
  ray.setFromCamera(mouse,camera);
  var step=gridStep(),hgx=Math.round((f.x+5.5)/step),hgz=Math.round((f.z+2.5)/step);
  if(ray.ray.intersectPlane(groundPlane,hitPt)){hgx=Math.round((hitPt.x+5.5)/step);hgz=Math.round((hitPt.z+2.5)/step);}
  dragOffX=Math.round((f.x+5.5)/step)-hgx;dragOffZ=Math.round((f.z+2.5)/step)-hgz;
  draggingFurn=true;dom.classList.add('drag');
}
// ---- P0：家具滴管复制 / Ctrl+D 复制 ----
function findNearbyFreeCell(src){
  var floor=src.floor||0,b=buildBlocked(floor),fx=Math.round(src.x+5.5),fz=Math.round(src.z+2.5),best=null,bs=1e9;
  for(var r=1;r<=4;r++)for(var dx=-r;dx<=r;dx++)for(var dz=-r;dz<=r;dz++){
    if(Math.max(Math.abs(dx),Math.abs(dz))!==r)continue;
    var gx=fx+dx,gz=fz+dz;
    if(gx<0||gx>11||gz<0||gz>5||b[gx][gz])continue;
    if(floor===1&&!upperCellPresent(gx,gz))continue;
    var s=r*100+wallPenalty(gx,gz);
    if(s<bs){bs=s;best={gx:gx,gz:gz};}
  }
  return best||findFreeCell(src.room||'living',floor);
}
function copyFurniture(src){
  if(!src)return null;
  var cell=findNearbyFreeCell(src);
  if(!cell){showToast('⧉','旁边放不下副本','先挪出一块空地再复制',false);return null;}
  unifiedSnapshot();
  var base=src.baseId||src.id,d=LIB_BY_ID[base]||{},uid=base,n=2;
  while(FURN_BY_ID[uid])uid=base+'#'+(n++);
  var c={id:uid,baseId:base,name:src.name,room:src.room||d.room||'living',
    x:cell.gx-5.5,z:cell.gz-2.5,w:src.w,d:src.d,h:src.h,floor:src.floor||0,
    model:!!(src.model||d.model),rot:src.rot,lib:true,
    acts:(src.acts||d.acts||[]).slice(),cont:!!src.cont,
    rest:JSON.parse(JSON.stringify(src.rest||d.rest||{})),flag:src.flag||d.flag||''};
  FURN.push(c);buildFurnNode(c);
  if(c.flag==='lamp')addFurnLamp(c);
  enterEdit(c);
  if(typeof camAim!=='undefined')camAim={el:58,az:18,zoom:1.15,tx:c.x,ty:0.4,tz:c.z};
  fxAtFurn(c);
  log('已滴管复制「'+src.name+'」（朝向 '+c.rot+'°）','sys');
  showToast('⧉','已复制「'+c.name+'」','朝向/尺寸已一并复制；Ctrl+Z 可撤销',false);
  return c;
}
function duplicateSelected(){
  if(!editing){showToast('⧉','先选一件家具','点一下屋里的家具再 Ctrl+D',false);return null;}
  return copyFurniture(editing);
}
function toggleFurnPicker(on){
  furnPickerMode=(typeof on==='boolean')?on:!furnPickerMode;
  var b=document.getElementById('btnFurnPicker');if(b)b.classList.toggle('on',furnPickerMode);
  showToast('◈',furnPickerMode?'滴管复制：点一件屋内家具':'已退出滴管复制',furnPickerMode?'复制朝向和样式，放到旁边空位':'',false);
}
function editToolMove(){
  showToast('✥','移动模式','直接拖家具；选中后方向键按吸附档位微调',false);
}
dom.addEventListener('mousemove',function(e){
  if(typeof building!=='undefined'&&building){if(hlRing)hlRing.visible=false;return;}  // 建造态：不高亮家具
  var r=dom.getBoundingClientRect();
  mouse.x=((e.clientX-r.left)/r.width)*2-1;mouse.y=-((e.clientY-r.top)/r.height)*2+1;
  ray.setFromCamera(mouse,camera);
  var hits=ray.intersectObjects(pickables,false);
  var f=pickVisible(hits);
  if(f!==hover){hover=f;highlight(f);}
  // 只保留家具高亮，不显示文字提示
});
dom.addEventListener('mouseleave',function(){if(!editing)highlight(null);});
/* ===== 正规游戏框架：开始菜单 / 壁纸三态 / 帮助 / 设置扩展 / 成就 / 存档导入导出 ===== */
var PREF_KEY='oneRoom3D_prefs';
var PREFS={qual:1,uiScale:100};
try{var _pj=localStorage.getItem(PREF_KEY);if(_pj){var _p=JSON.parse(_pj);Object.keys(PREFS).forEach(function(k){if(_p[k]!=null)PREFS[k]=_p[k];});}}catch(e){}
function savePrefs(){try{localStorage.setItem(PREF_KEY,JSON.stringify(PREFS));}catch(e){}}
function beep(){/* 保留空钩子，兼容历史调用；本版不做音效 */}

/* --- 画质 / 界面缩放 / 全屏 --- */
function setQuality(v){
  PREFS.qual=+v;savePrefs();
  var dpr=[1,Math.min(devicePixelRatio||1,1.5),Math.min(devicePixelRatio||1,2)][PREFS.qual];
  try{renderer.setPixelRatio(dpr);renderer.setSize(W,H);markShadowDirty();}catch(e){}
  var names=['流畅','标准','高清'],el=document.getElementById('setQualVal');if(el)el.textContent=names[PREFS.qual];
}
function setUiScale(v){
  PREFS.uiScale=+v;savePrefs();
  try{document.getElementById('app').style.zoom=(PREFS.uiScale/100);}catch(e){}
  var el=document.getElementById('setUiScaleVal');if(el)el.textContent=PREFS.uiScale+'%';
}
function toggleFullscreen(){
  try{
    if(!document.fullscreenElement){(document.documentElement.requestFullscreen||function(){})();}
    else if(document.exitFullscreen)document.exitFullscreen();
  }catch(e){showToast('⛶','全屏不可用','浏览器环境请按 F11',false);}
  var b=document.getElementById('setFullBtn');if(b)b.textContent=(document.fullscreenElement?'↙ 退出全屏':'⛶ 全屏');
}

/* --- 壁纸三态：正常 ↔ 壁纸（全屏隐藏界面）↔ 托盘（窗口缩到右下角） --- */
var WALL_MODE='normal';   // normal | wallpaper | tray
function bridgeCall(name){
  try{if(window.aiBridge&&typeof window.aiBridge[name]==='function')return window.aiBridge[name]();}catch(e){}
  return null;
}
function enterWallpaper(){
  WALL_MODE='wallpaper';
  document.body.classList.add('wallpaper');
  try{toggleSettings(false);togglePanel(false);toggleHelp(false);toggleAch(false);}catch(e){}
  bridgeCall('wallpaperOn');                 // 主进程：把窗口嵌入桌面层，成为真壁纸（失败自动降级全屏）
  showToast('🖼','桌面壁纸','已成为会动的壁纸 · Ctrl+Alt+W / 托盘 退出',false);
}
function exitWallpaper(){
  if(WALL_MODE!=='wallpaper')return;
  WALL_MODE='normal';
  document.body.classList.remove('wallpaper');
  bridgeCall('wallpaperOff');
}
function minimizeToTray(){
  WALL_MODE='tray';
  document.body.classList.remove('wallpaper');
  bridgeCall('minimizeToTray');               // 主进程：隐藏窗口，托盘驻留右下角
}
function restoreFromTray(){
  WALL_MODE='normal';
  bridgeCall('restoreFromTray');
}
function takeScreenshot(){
  try{
    var url=renderer.domElement.toDataURL('image/png');
    var d=new Date(),ts=d.getFullYear()+('0'+(d.getMonth()+1)).slice(-2)+('0'+d.getDate()).slice(-2)+'_'+('0'+d.getHours()).slice(-2)+('0'+d.getMinutes()).slice(-2)+('0'+d.getSeconds()).slice(-2);
    var name='一间屋_'+ts+'.png';
    if(window.aiBridge&&window.aiBridge.saveScreenshot){
      var ok=window.aiBridge.saveScreenshot(url,name);
      showToast('📷','截图已保存',ok?('图片/一间屋/'+name):'保存失败，请用浏览器下载',false);
    }else{
      var a=document.createElement('a');a.href=url;a.download=name;a.click();
      showToast('📷','截图已下载',name,false);
    }
  }catch(e){showToast('📷','截图失败',String(e&&e.message||e),false);}
}

/* --- 帮助/成就：统一收进设置弹窗的对应页签（旧弹窗 DOM 保留兼容） --- */
function toggleHelp(force){
  var on=(typeof force==='boolean')?force:true;
  if(on){toggleSettings(true);switchSetPage('help');switchHelpPage('guide');}
  else toggleSettings(false);
}
function switchHelpPage(p){
  document.querySelectorAll('.set-page[data-sp=help] .help-tabs button, #helpView .help-tabs button').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-hp')===p);});
  document.querySelectorAll('.set-page[data-sp=help] .help-page, #helpView .help-page').forEach(function(pg){pg.classList.toggle('on',pg.getAttribute('data-hp')===p);});
}
// 设置页签切换：左侧导航 + 标题联动
var SET_TITLES={save:'💾 存档管理',display:'🖥 画面与显示',ach:'🏅 成就与统计',help:'❓ 帮助与快捷键',sys:'🕐 时间与 AI'};
function switchSetPage(p){
  document.querySelectorAll('.set-nav-item').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-sp')===p);});
  document.querySelectorAll('.set-page').forEach(function(pg){pg.classList.toggle('on',pg.getAttribute('data-sp')===p);});
  var t=document.getElementById('setTitle');if(t)t.textContent=SET_TITLES[p]||'⚙ 设置';
  if(p==='ach')renderAchView();
}
// 壁纸模式开关：从设置里进入，退出由 Esc / Ctrl+Alt+W（桌面版）/ 托盘负责
function toggleWallpaper(){if(WALL_MODE==='wallpaper')exitWallpaper();else enterWallpaper();}

/* --- 成就与统计独立窗口 --- */
function toggleAch(force){
  var on=(typeof force==='boolean')?force:true;
  if(on){toggleSettings(true);switchSetPage('ach');}
  else toggleSettings(false);
}
function renderAchView(){
  var defs=(typeof ACH_DEFS!=='undefined')?ACH_DEFS:[];
  var got=(typeof unlocked!=='undefined')?unlocked:{};
  var h='',n=0;
  defs.forEach(function(a){
    var yes=!!got[a.id];if(yes)n++;
    h+='<div class="ach-item'+(yes?' got':'')+'" title="'+a.desc+'"><div class="ai">'+(yes?(a.icon||'🏅'):'▫')+'</div><div class="an">'+a.name+'</div></div>';
  });
  var grid=document.getElementById('achGrid');if(grid)grid.innerHTML=h;
  var cnt=document.getElementById('achCount');if(cnt)cnt.textContent=n+' / '+defs.length+' 已解锁';
  var st=(typeof COUNTERS!=='undefined')?COUNTERS:{};
  var rows=[
    ['已生活天数', st.days||0, 30],
    ['连续无告急天数', st.cleanDays||0, 30],
    ['做饭次数', st.cook||0, 20],
    ['待客次数', st.guests||0, 10],
    ['用餐次数', st.meals||0, 30],
    ['当前心情', Math.round((typeof stats!=='undefined'?stats.mood:0)), 100]
  ];
  var sh='';
  rows.forEach(function(r){
    var pct=Math.max(0,Math.min(100,Math.round(r[1]/r[2]*100)));
    sh+='<div class="ach-stat"><span>'+r[0]+'</span><b>'+r[1]+'</b><div class="ach-bar" style="flex-basis:100%"><i style="width:'+pct+'%"></i></div></div>';
  });
  var sb=document.getElementById('achStats');if(sb)sb.innerHTML=sh;
}

/* --- 存档导出 / 导入 --- */
function exportSave(){
  try{
    var raw=localStorage.getItem(SAVE_KEY),mir=null;
    try{if(window.aiBridge&&window.aiBridge.readSaveMirror)mir=window.aiBridge.readSaveMirror(1);}catch(e){}
    var data=raw||(mir?JSON.stringify(mir):null);
    if(!data){showToast('⇩','没有存档','先玩一会再导出',false);return;}
    var blob=new Blob([data],{type:'application/json'}),url=URL.createObjectURL(blob);
    var a=document.createElement('a');a.href=url;a.download='一间屋存档_'+stamp().replace(':','')+'.json';a.click();
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
    showToast('⇩','存档已导出','可复制到别的机器导入',false);
  }catch(e){showToast('⇩','导出失败',String(e&&e.message||e),false);}
}
function importSave(){
  var inp=document.createElement('input');inp.type='file';inp.accept='.json,application/json';
  inp.onchange=function(){
    var f=inp.files&&inp.files[0];if(!f)return;
    var r=new FileReader();
    r.onload=function(){
      try{var txt=r.result;JSON.parse(txt);
        localStorage.setItem(SAVE_KEY,txt);
        try{if(window.aiBridge&&window.aiBridge.writeSaveMirror)window.aiBridge.writeSaveMirror(JSON.parse(txt),1);}catch(e){}
        showToast('⇧','导入成功','点「读取存档」即可恢复',false);
      }catch(e){showToast('⇧','文件格式不对','请选择导出的存档 JSON',false);}
    };
    r.readAsText(f);
  };
  inp.click();
}

/* --- 开始菜单（仅桌面版显示，浏览器/建模台自动跳过） --- */
function startGame(mode){
  var v=document.getElementById('startScreen');
  try{
    if(mode==='new'){
      if(typeof resetDay==='function')resetDay();
      try{localStorage.removeItem(SAVE_KEY);}catch(e){}
      log('新的一天开始了','sys');
    }else{ try{loadGame(false);}catch(e){} }
  }catch(e){}
  // 兜底：进入后确保自主行为已启动（新玩家无存档 / 存档 autoOn=false 时也要开始过日子）
  try{if(typeof claimDaily==='function')claimDaily();}catch(e){}
  try{if(!autoTimer){autoTimer=setInterval(function(){aiNext(false);},1500);log('自动播放已开启 · '+AI_SCRIPT.length+' 步日程','sys');updateAutoUI();}}catch(e){}
  if(v){v.classList.add('hide');setTimeout(function(){v.style.display='none';},520);}
}
// 返回主菜单：关掉所有弹窗，重新显示开始界面（进度仍在，点「进入这间屋」接着住）
function backToMenu(){
  try{if(typeof toggleLife==='function')toggleLife(false);}catch(e){}
  try{if(typeof toggleSettings==='function')toggleSettings(false);}catch(e){}
  try{if(typeof togglePanel==='function')togglePanel(false);}catch(e){}
  try{if(typeof toggleHelp==='function')toggleHelp(false);}catch(e){}
  try{if(typeof toggleAch==='function')toggleAch(false);}catch(e){}
  try{if(typeof autoSave==='function')autoSave();}catch(e){}
  try{initStartScreen();}catch(e){}
  // initStartScreen 在无桌面桥接时会隐藏菜单；返回主菜单必须强制显示（放最后）
  var v=document.getElementById('startScreen');
  if(v){v.style.display='flex';v.classList.remove('hide');}
}
function initStartScreen(){
  var v=document.getElementById('startScreen');if(!v)return;
  if(!(window.aiBridge&&window.aiBridge.dir)){v.style.display='none';return;}
  try{
    var raw=localStorage.getItem(SAVE_KEY),mir=null;
    try{mir=window.aiBridge.readSaveMirror(1);}catch(e){}
    var info=document.getElementById('ssSaveInfo');
    if(info)info.textContent=(raw||mir)?'检测到上次的家 · 进去接着住':'第一次来 · 进去慢慢布置';
  }catch(e){}
}

var keys={};
window.addEventListener('blur',function(){keys={};});
window.addEventListener('keyup',function(e){keys[e.key.toLowerCase()]=false;});
window.addEventListener('keydown',function(e){
  // 焦点在输入框/文本域时，按键交给输入框（移动/快捷键不响应），避免在搜索框里打字触发游戏动作
  var at=e.target, tag=at&&at.tagName;
  if(tag==='INPUT'||tag==='TEXTAREA'||(at&&at.isContentEditable))return;
  var kl=e.key.toLowerCase();keys[kl]=true;
  if((e.ctrlKey||e.metaKey)&&kl==='z'){e.preventDefault();unifiedUndo();return;}
  if((e.ctrlKey||e.metaKey)&&kl==='y'){e.preventDefault();unifiedRedo();return;}
  if((e.ctrlKey||e.metaKey)&&kl==='d'){
    if(softEdit&&editing){e.preventDefault();duplicateSelected();}return;
  }
  // 壁纸模式：Esc 退出；P 截图；其余键不拦截（保持实时自主生活）
  if(WALL_MODE==='wallpaper'){
    if(e.key==='Escape'){e.preventDefault();exitWallpaper();return;}
    if(kl==='p'){e.preventDefault();takeScreenshot();return;}
    return;
  }
  if(kl==='p'){e.preventDefault();takeScreenshot();return;}
  if(e.key==='?'||(e.key==='/'&&e.shiftKey)){e.preventDefault();toggleHelp();return;}
  if(e.key==='Escape'){
    if(document.getElementById('buyConfirm')&&document.getElementById('buyConfirm').classList.contains('on')){e.preventDefault();closeBuyConfirm();return;}
    if(pendingPlaceId){e.preventDefault();cancelPlace();return;}
    if(document.getElementById('helpView').classList.contains('on')){toggleHelp(false);return;}
    if(document.getElementById('achView')&&document.getElementById('achView').classList.contains('on')){toggleAch(false);return;}
    if(document.getElementById('lifeView')&&document.getElementById('lifeView').classList.contains('on')){toggleLife(false);return;}
    if(settingsEl.classList.contains('on')){toggleSettings(false);return;}
    if(panelEl.classList.contains('on')){togglePanel(false);return;}
    closeActMenu();closeRadial();
    if(editSuiteActive()){e.preventDefault();exitEditSuite();return;}
    // Esc 无其他弹窗可关时，直接弹出设置（设置入口已从底部移除）
    if(document.getElementById('startScreen')&&!document.getElementById('startScreen').classList.contains('hide'))return;
    e.preventDefault();toggleSettings(true);
    return;
  }
  if(kl.indexOf('arrow')===0){
    e.preventDefault();
    if(softEdit&&editing){
      keys[kl]=false;
      if(kl==='arrowleft')editNudge(-1,0);
      else if(kl==='arrowright')editNudge(1,0);
      else if(kl==='arrowup')editNudge(0,-1);
      else if(kl==='arrowdown')editNudge(0,1);
      return;
    }
  }
  if(editSuiteActive()){
    if(kl==='g'){e.preventDefault();cycleGridSnap();return;}
    if(kl==='h'){e.preventDefault();toggleRoomGrid();return;}
    if(kl==='pageup'||kl==='pagedown'){e.preventDefault();setEditFloor(kl==='pageup'?1:0);return;}
    if(kl==='b'||kl==='v'){
      e.preventDefault();
      showToast(kl==='b'?'B 选择':'V 移动','直接点家具选中','选中后拖动 / 方向键微调',false);
      return;
    }
    if(kl==='r'){
      if(softEdit&&editing){e.preventDefault();editRotate(angleStep());}
      return;
    }
    if(kl==='i'){if(softEdit){e.preventDefault();toggleFurnPicker();}return;}
    if(e.key==='Delete'||e.key==='Backspace'){
      if(softEdit&&editing){e.preventDefault();delCurrentFurn();}return;
    }
  }
  if(building){
    var toolKeys={ '0':'select','1':'wall','2':'floor','3':'wallErase','4':'floorErase','5':'door','6':'window','7':'stair','8':'picker','9':'fixtureErase'};
    if(toolKeys[e.key]){bmTool_(toolKeys[e.key]);return;}
  }
  // Q / E：旋转视角（左右转镜头），不再旋转家具——家具旋转在软装编辑态用 R / 浮动工具条
  if(kl==='q'||kl==='e'){
    e.preventDefault();
    camAim=null;
    az+=(kl==='q'?-15:15);   // Q 左转、E 右转，每次 15°
    if(typeof updateCam==='function')updateCam();
    return;
  }
  var f=editing||hover;
  if(!f)return;
});
var hlRing=new THREE.Mesh(new THREE.RingGeometry(0.42,0.5,32),flatMat(0xffd479,{transparent:true,opacity:0.9,side:THREE.DoubleSide}));
hlRing.rotation.x=-Math.PI/2;hlRing.position.y=0.04;hlRing.visible=false;room.add(hlRing);
function highlight(f){if(editing){hlRing.visible=false;return;}if(f){hlRing.visible=true;hlRing.position.set(f.x,floorBase(f)+0.04,f.z);}else hlRing.visible=false;}
// UI7：右键环形动作菜单（模拟人生式）；只有一个动作时直接派发
var actMenu=document.getElementById('actmenu'), menuFurn=null;
var radialEl=document.getElementById('radial');
var ACT_ICON={take_fridge:'🥡',drink_shake:'🥤',cook_toss:'🍳',cook_noodle:'🍜',cook_pull:'🍝',cook_salt:'🧂',
  eat_white:'🍚',eat_lunch:'🍱',eat_hotpot:'🍲',eat_crab:'🦀',sleep_nap:'😴',sit_hum:'🎵',
  pc_game:'🎮',pc_code:'💻',phone_scroll:'📱',read_tidy:'📖',wash_dishes:'🧽',wash_face:'🧼',wash_brush:'🧼',
  mirror_look:'🔍',mirror_pony:'🎀',mirror_bangs:'✂️',plant_flower:'💐',plant_pick:'🌷',plant_bloom:'🌸',
  idle_breath:'💭',idle_look:'👀',idle_doze:'🌙',bathe:'🚿',lamp_toggle:'💡'};
function closeActMenu(){actMenu.style.display='none';menuFurn=null;closeRadial();}
function closeRadial(){radialEl.classList.remove('on');}
function poolOf(f){
  if(f&&f.lib)return f.acts&&f.acts.length?f.acts:['idle_breath'];   // 库家具用自身动作池；纯摆件给"发呆"
  return ACT_POOL[f.id]||['idle_breath'];
}
function openActMenu(f,cx,cy){
  // 人不在家：不弹屋内家具动作菜单，直接提示（彻底杜绝户外时的屋内操作）
  if(typeof outingAway==='function'&&outingAway()){
    showToast('🎡','已经在户外游玩了','它现在不在家，等它回来再指挥屋里的事',false);
    log('它在户外游玩，屋内家具暂时不能操作','sys');
    return;
  }
  var pool=poolOf(f);
  // 单一用途家具也照常弹圆轮（和多功能一致），不再直接执行
  menuFurn=f;
  closeRadial();
  var items=pool.map(function(s){return {seg:s,ic:ACT_ICON[s]||'▸',tx:ACT_CN[s]||s};});
  items.push({seg:null,ic:'◈',tx:'随机',auto:true});
  if(loopState)items.push({seg:-2,ic:'⏹',tx:'停止当前'});
  var hub=radialEl.querySelector('.rhub');hub.querySelector('span').textContent=f.name;
  // 清掉旧扇区（保留中心 hub）
  Array.prototype.slice.call(radialEl.querySelectorAll('.ritem')).forEach(function(n){radialEl.removeChild(n);});
  var n=items.length, R=84, cx0=110, cy0=110;
  items.forEach(function(it,i){
    var ang=(-90+i*360/n)*Math.PI/180;
    var x=cx0+Math.cos(ang)*R, y=cy0+Math.sin(ang)*R;
    var d=document.createElement('div');
    d.className='ritem'+(it.auto?' auto':'');
    d.style.left=x+'px';d.style.top=y+'px';
    d.innerHTML='<span class="ic">'+it.ic+'</span><span class="tx">'+it.tx+'</span>';
    d.title=it.tx;
    d.onclick=function(){pickAct(it.seg===-2?-2:(it.seg===null?-1:pool.indexOf(it.seg)));};
    radialEl.appendChild(d);
  });
  var r=dom.getBoundingClientRect();
  var px=Math.max(115,Math.min(r.width-115,cx-r.left));
  var py=Math.max(115,Math.min(r.height-115,cy-r.top));
  radialEl.style.left=(px-110)+'px';radialEl.style.top=(py-110)+'px';
  radialEl.classList.add('on');
}
function pickAct(i){
  if(i===-2){closeActMenu();cancelLoop();return;}   // 停止持续活动
  if(!menuFurn)return;
  var f=menuFurn,pool=poolOf(f),seg=i<0?null:pool[i];
  closeActMenu();command(f,'human',false,seg);
}
// 右键：点家具执行动作（与左键拖视角完全独立，不受 moved 影响）
var rdownX=0,rdownY=0,rmoved=false;
dom.addEventListener('mousedown',function(e){if(e.button===2){rdownX=e.clientX;rdownY=e.clientY;rmoved=false;}});
window.addEventListener('mousemove',function(e){
  if(e.buttons&2){
    if(Math.abs(e.clientX-rdownX)+Math.abs(e.clientY-rdownY)>6)rmoved=true;
    if(typeof building!=='undefined'&&building){   // 建造态：右键拖动转视角
      var dx=e.clientX-(window.__bmrx||e.clientX),dy=e.clientY-(window.__bmry||e.clientY);
      window.__bmrx=e.clientX;window.__bmry=e.clientY;
      camAim=null;az-=dx*0.32;el+=dy*0.28;el=Math.max(18,Math.min(89,el));updateCam();
    }
  }else{window.__bmrx=e.clientX;window.__bmry=e.clientY;}
});
dom.addEventListener('contextmenu',function(e){
  e.preventDefault();               // 屏蔽系统右键菜单
  // 右键单击=取消当前进行中的操作（拖动过则是转视角，rmoved=true 时不触发）
  if(!rmoved){
    // 软装：正在放置家具 → 右键取消放置
    if(typeof pendingPlaceId!=='undefined'&&pendingPlaceId){cancelPlace();return;}
    // 硬装建造态：当前工具不是"选择" → 右键退回"选择"，即取消放置/拆除
    if(typeof building!=='undefined'&&building){
      if(typeof bmTool!=='undefined'&&bmTool!=='select'){
        bmTool_('select');
        showToast('✕','已取消','回到选择工具',false);
      }
      if(typeof bmDrag!=='undefined')bmDrag=null;
      clearBmPreview();
      return;
    }
  }
  if(typeof building!=='undefined'&&building){         // 建造态右键拖动转视角：不动工具/退出/菜单
    if(typeof bmDrag!=='undefined')bmDrag=null;
    clearBmPreview();
    return;
  }
  if(suppressClick){suppressClick=false;return;}
  if(rmoved){rmoved=false;return;}   // 右键拖过则不当作点选
  rmoved=false;
  if(camLocked()&&(!target||target.src!=='ai'))return;
  if(editing){closeActMenu();return;}
  var r=dom.getBoundingClientRect();
  mouse.x=((e.clientX-r.left)/r.width)*2-1;mouse.y=-((e.clientY-r.top)/r.height)*2+1;
  ray.setFromCamera(mouse,camera);
  var hits=ray.intersectObjects(pickables,false);
  var f=pickVisible(hits);
  if(!f){closeActMenu();return;}
  // 指挥家具做事不再自动开跟随（避免二楼做动作误触），跟随只由点角色/跟随按钮控制
  openActMenu(f,e.clientX,e.clientY);
});
dom.addEventListener('click',function(e){
  if(typeof building!=='undefined'&&building)return;   // 建造态：click 交给建造工具处理
  if(suppressClick){suppressClick=false;return;}
  if(moved)return;
  var rr=dom.getBoundingClientRect();
  // 点角色本身：切换「跟随人物」（优先判定，移动中也能点；短暂节流避免指挥后误触）
  if(!editing&&Date.now()-lastLockDown>150&&hitChar(e.clientX-rr.left,e.clientY-rr.top)){setFollow(!followChar);return;}
  if(Date.now()-lastLockDown<450)return;
  if(editing){closeActMenu();if(hover&&hover!==editing)editPick(hover.id);return;}
  // 左键单击家具不再派发动作命令（执行改由右键）；给一次轻量引导，避免"点了没反应"
  closeActMenu();
  if(hover&&Date.now()-(window.__rhint||0)>9000){window.__rhint=Date.now();log('指挥它做事请<b>右键</b>点家具；装修请点底部「✎」','sys');}
});

// ===== 状态 / 指挥 / 移动 =====
// 日程循环：11 步过完一天，结算后自动进入下一天；五状态按真实时间缓慢流失，需求告急时插队自补
var START={hunger:72,thirst:66,energy:78,mood:70,hygiene:75};
// 衰减放慢到贴近真实生活：从满到告急要数小时挂机，角色自主生活来得及回补
var WARN=25, DECAY={hunger:0.00111,thirst:0.00333,energy:0.045,mood:0.030,hygiene:0.022}; // 饥饿15分钟−1、口渴5分钟−1 // 每秒流失，约为旧值 1/4
var FLOOR={hunger:8,thirst:8,energy:12,mood:10,hygiene:10}; // 下限：陪伴游戏不让状态彻底归零，避免焦虑
var PHASES=['清晨','上午','正午','午后','黄昏','夜','深夜'];
var AI_SCRIPT=['fridge','sink','dining','sofa','stove','dining','toilet','washbasin','bed','tv','bed'];
var stats=Object.assign({},START), bag=[], target=null;

// ===== 陪伴玩法：五维性格 =====
// 每个维度 0~100，影响作息偏好/动作选择/互动语气/日记口吻。
var PERSONA_KEYS=['activity','warmth','curiosity','regularity','optimism'];
var PERSONA_LABEL={activity:'活跃度',warmth:'亲和力',curiosity:'好奇心',regularity:'规律性',optimism:'乐观度'};
var PERSONA_LOHI={activity:['安静','活泼'],warmth:['高冷','黏人'],curiosity:['居家','爱探索'],regularity:['随性','规律'],optimism:['敏感','乐天']};
var PERSONA_PRESETS={
  gentle:{name:'温柔',desc:'安静黏人，喜欢待在熟悉的地方',v:{activity:35,warmth:85,curiosity:40,regularity:65,optimism:65}},
  lively:{name:'活泼',desc:'精力旺盛，四处探索，乐天派',v:{activity:88,warmth:70,curiosity:85,regularity:35,optimism:88}},
  homebody:{name:'宅家',desc:'不爱动，享受独处与规律作息',v:{activity:28,warmth:50,curiosity:25,regularity:85,optimism:60}},
  curious:{name:'好奇',desc:'什么都想试，作息随性',v:{activity:65,warmth:60,curiosity:92,regularity:30,optimism:72}},
  sunny:{name:'阳光',desc:'温暖乐天，黏人又爱动',v:{activity:72,warmth:82,curiosity:60,regularity:55,optimism:92}}
};
var persona=Object.assign({},PERSONA_PRESETS.gentle.v);
var personaName='温柔';
var personaMood='平静'; // 当前心情：由状态+性格推导，供互动与日记用
var moodEcho={mood:'',until:0};   // 情绪残留：偶发大事之后一小段时间，情绪偏向它（影响台词/气泡语气）
var moodDiaryTrack={mood:'',since:0,lastKey:''};   // 情绪日记：某情绪稳定持续一阵才稀疏记一条，不做流水
function applyPersona(key){
  var p=PERSONA_PRESETS[key];if(!p)return;
  persona=Object.assign({},p.v);personaName=p.name;
  updateAutoUI();autoSave();
  showToast('✦',personaName,p.desc,false);
  recordLife('性格设定为「'+p.name+'」',p.desc,'sys',true,true);
}
// AI 导入：接受五维数值(0-100)，或 {name,...}。缺失维度沿用当前值。
var PERSONA_ORDER=['gentle','lively','homebody','curious','sunny'];
function cyclePersona(){
  var i=PERSONA_ORDER.indexOf(personaName==='AI'?'sunny':Object.keys(PERSONA_PRESETS).filter(function(k){return PERSONA_PRESETS[k].name===personaName;})[0]);
  if(i<0)i=0;applyPersona(PERSONA_ORDER[(i+1)%PERSONA_ORDER.length]);updateCompanionUI();
}
function setPlayMode(m){playMode=m;updateAutoUI();updateCompanionUI();autoSave();
  showToast('◈',m==='free'?'自由生活':'旧日程',m==='free'?'它会按心情自己安排日子':'恢复固定 11 步日程',false);}
function accompany(){
  var lines={
    '开心':['和你待着真开心～','今天天气好，心情也好！','嘿嘿，你来看我了。'],
    '平静':['嗯，安静待着挺好。','你在就好。','慢慢过日子。'],
    '困倦':['有点困了……','打个哈欠～','想眯一会儿。'],
    '烦躁':['让我静一静…','今天有点闷。','先不理我一下下。'],
    '专注':['等我把这事做完～','稍等一下哦。','马上就好。'],
    '有点低落':['陪我坐会儿好吗…','今天有点没劲。','有你在好一点。']
  };
  var arr=lines[personaMood]||lines['平静'],txt=arr[Math.floor(Math.random()*arr.length)];
  showToast('💛',personaName,txt,false);
  recordLife('你陪了它一会',personaName+'："'+txt+'"','human',true,true);
  stats.mood=Math.min(100,stats.mood+6);updateStats();
  setAct('<span class="on">'+personaName+'：</span>'+txt);
  if(bridgeReady())bridgeWriteState();
}
function updateCompanionUI(){
  var pn=document.getElementById('personaNow'),mn=document.getElementById('moodNow'),pd=document.getElementById('personaDesc');
  if(pn)pn.textContent=personaName;
  if(mn)mn.textContent=personaMood;
  if(pd){
    var key=Object.keys(PERSONA_PRESETS).filter(function(k){return PERSONA_PRESETS[k].name===personaName;})[0];
    pd.textContent=key?PERSONA_PRESETS[key].desc:'（AI 自定义性格）';
  }
  var pt=document.getElementById('compTag');if(pt)pt.textContent=playMode==='free'?'自由生活':'旧日程';
  var mf=document.getElementById('pmFree'),ms=document.getElementById('pmSched');
  if(mf)mf.classList.toggle('on',playMode==='free');if(ms)ms.classList.toggle('on',playMode==='schedule');
  var mr=document.getElementById('memModeRow');
  if(mr)mr.textContent='日记：'+(memMode==='ai'?'同步给 AI 记忆':'存本机')+' · '+(bridgeReady()?'AI 桥接已连接':'本地模式');
}
function importPersona(vec,name){
  if(!vec)return;
  PERSONA_KEYS.forEach(function(k){
    if(typeof vec[k]==='number')persona[k]=Math.max(0,Math.min(100,vec[k]));
    else if(typeof vec[k]==='string'){
      var s=vec[k].toLowerCase();
      if(/高|活泼|外向|爱动|黏|探索|规律|乐天|阳光/.test(s))persona[k]=85;
      else if(/低|安静|内向|宅|独处|随性|敏感|高冷/.test(s))persona[k]=30;
      else if(/中|一般|适中/.test(s))persona[k]=55;
    }
  });
  if(name)personaName=name;
  updateAutoUI();autoSave();
  recordLife('AI 导入了性格'+(name?'「'+name+'」':''),'五维：'+PERSONA_KEYS.map(function(k){return PERSONA_LABEL[k]+Math.round(persona[k]);}).join(' / '),'sys',true,true);
}

// ===== 生活记忆 / 日记（实时陪伴核心）=====
// memMode: 'local'=记在游戏自己的日记里；'ai'=AI 有自己的记忆系统，事件推送给它（events.json），本地只留简明流水
var memMode='local';
var lifeEvents=[];          // 连续生活事件流，不再每天清空
var longMemory=[];          // 值得长期记住的事（用户互动、重要时刻）
function stampNow(){
  var d=new Date();
  return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)+' '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);
}
function recordLife(title,body,src,important,toAi){
  var ev={ts:stampNow(),title:title,body:body,src:src||'ai',mood:personaMood,persona:personaName};
  lifeEvents.push(ev);if(lifeEvents.length>300)lifeEvents.shift();
  if(important){longMemory.push(ev);if(longMemory.length>60)longMemory.shift();}
  // 分流：本地日记始终留一份；只有"偶发闸门"放行的(toAi)才推给 AI 的 events.json
  if(toAi===true&&typeof bridgeExportEvents==='function')bridgeExportEvents(ev);
  renderDiaryIfOpen();
  return ev;
}
// ===== 偶发日记闸门：只有真正偶发/重要的事才进 AI 的日记，日常流水一律不推 =====
var OCCASION_COOL={};
function noteOccasion(key,title,body,src,prob,important){
  var now=Date.now();
  if(OCCASION_COOL[key]&&now-OCCASION_COOL[key]<120000)return null;   // 同类偶发 2 分钟内不重复
  if(prob!=null&&Math.random()>prob)return null;
  OCCASION_COOL[key]=now;
  return recordLife(title,body,src||'ai',important!==false,true);
}
function renderDiaryIfOpen(){var d=document.getElementById('diaryView');if(d&&d.classList.contains('on')&&typeof renderDiary==='function')renderDiary();}
// 日常流水（想去哪/做了什么）只在右下角 log() 一闪而过、自动清理，不写进日记、不存档、不推 AI。
// 这个函数保留为入口兼容旧调用点，但刻意什么都不记：日记只承载偶发事件 + 情绪 + 真实互动。
function maybeNoteLife(key,title,body,src,prob){ /* 流水不进日记：右下角 log() 已展示，展示后自动清理 */ }

// ===== AI 文件桥接（桌面版由 preload 注入 window.aiBridge；浏览器版自动跳过）=====
var bridgeSeenCmd=0, bridgeLastState=0, lastCmdResult=null;
function bridgeReady(){return typeof window!=='undefined'&&!!window.aiBridge;}
function bridgeExportEvents(ev){
  if(!bridgeReady()||!window.aiBridge.appendEvent)return;
  try{window.aiBridge.appendEvent({ts:ev.ts,title:ev.title,body:ev.body,src:ev.src,mood:ev.mood,persona:ev.persona});}catch(e){}
}
function bridgeWriteState(){
  if(!bridgeReady()||!window.aiBridge.writeState)return;
  try{
    window.aiBridge.writeState({
      realtime:stampNow(),
      phase:phaseName(),
      mode:playMode,
      persona:personaName,
      personaVector:(function(){var o={};PERSONA_KEYS.forEach(function(k){o[k]=Math.round(persona[k]);});return o;})(),
      mood:personaMood,
      stats:(function(){var o={};Object.keys(stats).forEach(function(k){o[k]=Math.round(stats[k]);});return o;})(),
      bag:bag.slice(),
      activity:lastActivityId,
      busy:!!(target||anim.actSeg),
      position:{x:Math.round(spr.position.x*100)/100,z:Math.round(spr.position.z*100)/100},
      diaryCount:lifeEvents.length,
      heartbeat:Date.now(),          // 心跳：AI 侧据此判断游戏是否还活着
      online:true,                   // 退出时 main.js 会改写为 false
      lastCommandResult:lastCmdResult // 最近一条指令的回执（成功/失败/走不到）
    });
  }catch(e){}
}
// 执行 AI 通过 command.json 下达的指令（每条都回填回执到 lastCmdResult）
function bridgeExec(cmd){
  if(!cmd||!cmd.action)return;
  var a=cmd.action;
  function ack(ok,error){
    lastCmdResult={id:cmd.id||0,action:a,furn:cmd.furn||null,ok:!!ok,error:error||'',ts:stampNow()};
    if(typeof bridgeWriteState==='function')bridgeWriteState();   // 立即写回，AI 下条 get_state 就能看到
  }
  if(a==='set_persona'&&cmd.persona){
    importPersona(cmd.persona,cmd.name||'AI');
    log('AI 已更新性格：'+(cmd.name||'AI'),'event');ack(true);
  }else if(a==='go'&&cmd.furn){
    var f=commandByBase(cmd.furn,'ai',false,cmd.seg||null);
    if(f){maybeNoteLife('ai_go','你（AI）让它去'+f.name,cmd.reason||'','ai',0.3);ack(true);}
    else ack(false,'走不到家具：'+cmd.furn);
  }else if(a==='say'){
    setAct('<span class="on">'+(cmd.text||'…')+'</span>');
    showToast('💬',personaName,cmd.text||'…',false);
    recordLife(personaName+'说',cmd.text||'…','ai',true,true);ack(true);
  }else if(a==='bubble'){
    // AI 说话气泡：人物头顶冒出，说完自动淡出，并记进 AI 日记
    showBubble(cmd.text||'…');
    recordLife(personaName+'说',cmd.text||'…','ai',true,true);ack(true);
  }else if(a==='play_mode'&&cmd.mode){
    playMode=cmd.mode==='schedule'?'schedule':'free';updateAutoUI();autoSave();ack(true);
  }else if(a==='time_mode'&&cmd.mode){
    setTimeMode(cmd.mode==='manual'?'manual':'realtime');ack(true);
  }else if(a==='stay'){
    if(autoTimer)toggleAuto();
    log('AI 让它安静待一会','event');ack(true);
  }else ack(false,'未知或参数不全的指令：'+a);
}
var cmdRateWin=Date.now(), cmdRateCount=0, CMD_TTL=60000, CMD_RATE_MAX=6;
function bridgeTick(){
  if(!bridgeReady()||!window.aiBridge.readCommands)return;
  try{
    var cmds=window.aiBridge.readCommands(bridgeSeenCmd);
    var now=Date.now();
    if(now-cmdRateWin>=60000){cmdRateWin=now;cmdRateCount=0;}   // 每分钟重置限流窗口
    if(cmds&&cmds.length){cmds.forEach(function(c){
      if(c.id>bridgeSeenCmd)bridgeSeenCmd=c.id;
      // TTL：丢弃超过 60 秒的旧指令（关几小时再开不会补做"去睡觉"）
      var t=c.ts?Date.parse(c.ts):NaN;
      if(!isNaN(t)&&now-t>CMD_TTL){log('丢弃过期指令 #'+c.id,'event');return;}
      // 限流：每分钟最多执行 CMD_RATE_MAX 条，防 AI 写循环刷屏
      if(cmdRateCount>=CMD_RATE_MAX){log('指令限流：本分钟已执行 '+cmdRateCount+' 条，跳过 #'+c.id,'event');return;}
      cmdRateCount++;
      bridgeExec(c);
    });}
    if(now-bridgeLastState>1000){bridgeLastState=now;bridgeWriteState();}
  }catch(e){}
}

var autoTimer=null, autoMode='AUTONOMOUS', aiStep=0, dayDone=false, events=[], decayAcc=0, lastDecayT=0;
function phaseName(){return LIGHT_CFG[phaseIndex()].n;}
function statColor(v){return v<WARN?'#ff6b6b':v<55?'#ffb84d':'#5fe0a0';}
function updateStats(){
  ['hunger','thirst','energy','mood','hygiene'].forEach(function(k){
    var v=Math.round(stats[k]), old=parseInt(document.getElementById('s-'+k).textContent,10);
    var st=document.getElementById('st-'+k);
    document.getElementById('s-'+k).textContent=v;
    document.getElementById('s-'+k).style.color=statColor(v);
    document.getElementById('bar-'+k).style.width=v+'%';
    document.getElementById('bar-'+k).style.background=statColor(v);
    st.classList.toggle('warning',v<WARN);
    // 左下常驻状态条同步
    var qv=document.getElementById('qv-'+k);
    if(qv){qv.textContent=v;qv.style.color=statColor(v);
      var qb=document.getElementById('qbar-'+k);
      qb.style.setProperty('--qw',v+'%');qb.style.setProperty('--qc',statColor(v));
      document.getElementById('qst-'+k).classList.toggle('warn',v<WARN);}
    if(v<WARN)redHit=true;   // P2：当天出现告急，中断连续无告急天数
    if(old!==v){st.classList.add('flash');setTimeout(function(){st.classList.remove('flash');},380);}
  });
  document.getElementById('bagcount').textContent=bag.length+'/5';
  var icons={'食材':'🍖','菜':'🍲'};
  var bh='';for(var i=0;i<5;i++){var it=bag[i];bh+='<div class="bcell'+(it?' on':'')+'" title="'+(it||'空')+'">'+(it?(icons[it]||'◆'):'')+'</div>';}
  document.getElementById('bag').innerHTML=bh;
}
function setAct(txt){document.getElementById('actline').innerHTML=txt;}
var logHist=[];
function log(t,src){
  var d=new Date(),tm=('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)+':'+('0'+d.getSeconds()).slice(-2);
  var tag=src==='ai'?'<span style="color:#7fd1ff">[自主]</span> ':src==='human'?'<span style="color:#ff9d5c">[指挥]</span> ':src==='sys'?'<span style="color:#5fd89a">[系统]</span> ':src==='event'?'<span style="color:#ffd479">[事件]</span> ':src==='ach'?'<span style="color:#c9a3ff">[成就]</span> ':src==='out'?'<span style="color:#7fd1ff">[户外]</span> ':'';
  logHist.unshift({t:tm,s:tag+t});if(logHist.length>3)logHist.pop();
  var h='';for(var i=0;i<logHist.length;i++)h+='<div class="logline '+(i===0?'cur':'old')+'"><span class="tm">'+logHist[i].t+'</span>'+logHist[i].s+'</div>';
  document.getElementById('log').innerHTML=h;
}
function pushEvent(title,body,src){
  events.push({day:COUNTERS.days+1,step:aiStep,time:phaseName(),title:title,body:body,source:src||'ai'});
  if(events.length>40)events.shift();
}
function command(f,src,demand,seg){
  src=src||'human';
  // 大肥鱼在户外游玩时，屋里没人：一切屋内活动一律不能操作（右键家具/状态卡/自主日程）
  if(typeof outingAway==='function'&&outingAway()){
    if(src==='human'){
      showToast('🎡','已经在户外游玩了','它现在不在家，等它回来再操作屋里的事',false);
      log('它正在户外游玩，屋内活动暂时不能操作','sys');
    }
    return false;
  }
  closeActMenu();
  drag=false;dom.classList.remove('drag');
  // 灯开关：原地即时切换，不寻路、不进动作状态
  if(seg==='lamp_toggle'&&f.flag==='lamp'){
    toggleFurnLamp(f);updateStats();autoSave();return true;
  }
  // 人一指家具就切到指挥模式；自主脚本暂停，做完自动恢复
  if(src==='human'){
    autoMode='DIRECTED';updateAutoUI();
    maybeNoteLife('human_cmd','你让它去'+f.name,'你 pointed → '+f.name,'human',0.25);   // 偶记，不记每次指挥
  }
  // 下新指令：清掉正在播的旧动作与旧的持续循环，避免做事状态与移动打架
  if(loopState)cancelLoop(true);
  if(anim.actSeg){anim.actSeg=null;anim.actFrames=0;anim.actFurn=null;anim.actSrc='ai';document.getElementById('prog').style.display='none';}
  var tf=f.floor||0, cf=curFloor, legs=null, s=null;
  if(tf===cf){
    // 同层：正常寻路
    var blocked=buildBlocked(cf);
    s=chooseStand(f,blocked,cf);
    if(!s){unstick();blocked=buildBlocked(cf);s=chooseStand(f,blocked,cf);}
    if(s)legs=[{fl:cf,path:s.path}];
  }else{
    // 跨层：目标家具在另一层——先走到楼梯格，再从楼梯格走到家具
    var st=(SHELL_CFG.stairs||[])[0];
    if(!st||!anyStairs()){
      if(src==='human'){autoMode='AUTONOMOUS';updateAutoUI();}
      log('走不到 '+f.name+'：没有楼梯通往那一层','sys');return false;
    }
    var curGX=Math.round(spr.position.x+5.5),curGZ=Math.round(spr.position.z+2.5);
    var toStair=findPath(curGX,curGZ,st.gx,st.gz,buildBlocked(cf),cf);
    var stand=chooseStand(f,buildBlocked(tf),tf,[st.gx,st.gz]);   // 从楼梯口出发算站位
    if(toStair&&stand){
      legs=[{fl:cf,path:toStair,stair:true},{fl:tf,path:stand.path}];
      s={on:!!stand.on,soft:stand.soft||0};
    }
  }
  if(!s||!legs){
    if(src==='human'){autoMode='AUTONOMOUS';updateAutoUI();}
    log('走不到 '+f.name+'：周围被家具/墙挡住了','sys');return false;
  }
  // 把多段路径拼成一条：每段 waypoint 带 fl（该段所在楼层）；上一段终点带 toFl=下一段楼层，走到时换层
  var fullPath=[];
  legs.forEach(function(leg,li){
    leg.path.forEach(function(w,i){
      var wp={x:w.x,z:w.z,gx:w.gx,gz:w.gz,fl:leg.fl};
      if(li<legs.length-1&&i===leg.path.length-1)wp.toFl=legs[li+1].fl;  // 楼梯格：走到后切到下一层
      fullPath.push(wp);
    });
  });
  target={f:f,path:fullPath,idx:0,stuck:0,lastX:spr.position.x,lastZ:spr.position.z,on:!!s.on,soft:s.soft||0,src:src,demand:!!demand,seg:seg||null};
  updateHud();
  setAct('正走向 <span class="on">'+f.name+'</span>（'+ROOM_LABEL[f.room]+'）… 🏃'+(src==='human'?' <span style="color:#ff9d5c">[指挥]</span>':' <span style="color:#7fd1ff">[自主]</span>'));
  log((isOnFurn(f)?'上'+f.name+'做动作':'走到'+f.name+'旁')+'（'+ROOM_LABEL[f.room]+'）… 移动中锁定视角'+(s.soft?' · 家具挡路，绕行':''),src);
  return true;
}
// ===== P2：随机事件 / 成就 / 本地存档 =====
var toastTimer=null;
function showToast(icon,title,body,isAch){
  var t=document.getElementById('toast');
  document.getElementById('toasti').textContent=icon;
  document.getElementById('toastt').textContent=title;
  document.getElementById('toastb').innerHTML=body;
  t.classList.toggle('ach',!!isAch);t.classList.add('on');
  clearTimeout(toastTimer);
  toastTimer=setTimeout(function(){t.classList.remove('on');},isAch?3400:2800);
}
// AI 说话气泡：文本挂在人物头顶，几秒后淡出；连续调用排队依次播放
var bubbleTimer=null, bubbleQueue=[];
function showBubble(text){
  bubbleQueue.push(String(text||'').slice(0,120)||'…');
  if(bubbleQueue.length>8)bubbleQueue.shift();
  if(!bubbleTimer)pumpBubble();
}
function pumpBubble(){
  var b=document.getElementById('sayBubble');if(!b){bubbleTimer=null;return;}
  if(!bubbleQueue.length){b.classList.remove('on');bubbleTimer=null;return;}
  b.textContent=bubbleQueue.shift();
  b.classList.remove('on');void b.offsetWidth;b.classList.add('on');   // 重启动画
  bubbleTimer=setTimeout(pumpBubble,3600);   // 每句显示约 3.6 秒，依次播完
}
function clampStat(k,v){stats[k]=Math.max(0,Math.min(100,v));}
// 玩电脑 / 刷手机：每次做完掷随机小事件，结果有喜有忧，不再固定涨心情
var LEISURE={pc_game:1,pc_code:1,phone_scroll:1};
var LEISURE_EV=[
  {ic:'😄',t:'刷到有意思的',d:'看得很开心',mood:6,good:true},
  {ic:'🤣',t:'笑到停不下来',d:'一个视频看了好久',mood:8,good:true},
  {ic:'💡',t:'学到新东西',d:'涨了点见识',mood:5,good:true},
  {ic:'😐',t:'刷久了有点无聊',d:'没啥特别的收获',mood:-3},
  {ic:'😮‍💨',t:'信息太多有点累',d:'放下歇了会儿',mood:-5,energy:-3},
  {ic:'😤',t:'看到糟心事',d:'心情被影响了一下',mood:-6},
  {ic:'😌',t:'放松了一会儿',d:'不紧不慢地消遣',mood:2}
];
function leisureEvent(seg,f){
  var e=LEISURE_EV[Math.floor(Math.random()*LEISURE_EV.length)];
  if(e.mood)clampStat('mood',stats.mood+e.mood);
  if(e.energy)clampStat('energy',stats.energy+e.energy);
  updateStats();
  showToast(e.ic,(ACT_CN[seg]||'消遣')+' · '+e.t,e.d+(e.mood>0?' · 心情 +'+e.mood:(e.mood<0?' · 心情 '+e.mood:'')),false);
  pushEvent((ACT_CN[seg]||'消遣')+'：'+e.t,e.d,'event');
  log(e.ic+' '+(ACT_CN[seg]||'消遣')+'：'+e.t+' · '+e.d,'event');
  maybeNoteLife('leisure_'+e.t,e.t,e.d,'ai',0.3);
  autoSave();
}
var blackout=false, blackoutTimer=null;
// ===== 偶发事件池：四组 30+ 件，只有这些"小事"才值得写进 AI 日记 =====
// group: life=生活小意外 / need=状态告急 / time=时间氛围 / luck=小确幸小烦恼
// 每条 {id,icon,title,body,group,mood,energy,hunger,thirst,hygiene,run}
var EVENT_DEFS=[
 // —— 生活小意外 ——
 {id:'delivery',icon:'📦',title:'快递到了',body:'门口多了个箱子，拆开是一堆小玩意。',group:'life',mood:8,
  run:function(){if(bag.length<5)bag.push('食材');}},
 {id:'guest',icon:'🙋',title:'客人来访',body:'朋友串门聊得开心，心情大好，就是地板又脏了点。',group:'life',mood:12,hygiene:-6,
  run:function(){COUNTERS.guests++;checkAch();}},
 {id:'call',icon:'📞',title:'朋友来电话',body:'聊了好一会儿，听见熟悉的声音心情不错。',group:'life',mood:9},
 {id:'knock',icon:'🚪',title:'邻居敲门',body:'借走了点东西，顺带闲聊两句。',group:'life',mood:4},
 {id:'gift',icon:'🎁',title:'收到小礼物',body:'不知道谁塞门口的，拆开还挺惊喜。',group:'life',mood:11},
 {id:'found',icon:'🔑',title:'找到丢的东西',body:'翻抽屉时冒出来，找了它好久。',group:'life',mood:6},
 {id:'phonedead',icon:'📱',title:'手机没电了',body:'正看到兴头上，屏幕一黑。',group:'life',mood:-3,energy:-1},
 {id:'firework',icon:'🎆',title:'窗外放烟花',body:'趴在窗边看了一会儿，挺好看。',group:'life',mood:8},
 // —— 状态告急（阈值触发不随机抽）——
 {id:'hungry',icon:'🍚',title:'饿得咕咕叫',body:'肚子实在有点撑不住了，得找点吃的。',group:'need',mood:-4},
 {id:'thirsty',icon:'🥤',title:'渴得嗓子发干',body:'想喝口水，越想越渴。',group:'need',mood:-3},
 {id:'sleepy',icon:'😴',title:'困得睁不开眼',body:'眼皮直打架，站着都能打盹。',group:'need',mood:-3,energy:-2},
 {id:'dirty',icon:'🛁',title:'身上黏糊糊',body:'该冲个澡了，浑身不自在。',group:'need',mood:-4},
 {id:'blue',icon:'🌧️',title:'心里闷闷的',body:'说不上为什么，就是有点提不起劲。',group:'need',mood:-5},
 // —— 时间氛围（按时段触发不随机抽）——
 {id:'morning',icon:'🌅',title:'清晨的光',body:'拉开窗帘，第一缕阳光洒了进来。',group:'time',mood:6},
 {id:'mealtime',icon:'🍽️',title:'到饭点了',body:'闻着味儿就饿了，该吃点什么。',group:'time',mood:3,hunger:-4},
 {id:'dusk',icon:'🌇',title:'黄昏时分',body:'屋里被染成暖黄色，安安静静的。',group:'time',mood:5},
 {id:'midnight',icon:'🌙',title:'夜深了',body:'四周很安静，只有钟表在走。',group:'time',mood:2,energy:-2},
 // —— 小确幸 / 小烦恼 ——
 {id:'inspire',icon:'✨',title:'灵光一闪',body:'突然想到个好点子。',group:'luck',mood:10},
 {id:'newleaf',icon:'🌱',title:'植物冒新叶',body:'浇水的间隙发现它又长了一点。',group:'luck',mood:6},
 {id:'song',icon:'🎵',title:'听到喜欢的歌',body:'随手放的一首，正好是最近爱听的。',group:'luck',mood:7},
 {id:'laugh',icon:'🤣',title:'笑出声',body:'刷到个视频，一个人笑半天。',group:'luck',mood:8},
 {id:'cozy',icon:'🛋️',title:'窝着真舒服',body:'软软的，一时不想起来。',group:'luck',mood:5,energy:2},
 {id:'sunshine',icon:'☀️',title:'晒到太阳',body:'暖洋洋地照在身上，懒懒的。',group:'luck',mood:6},
 {id:'cup',icon:'☕',title:'杯子差点打翻',body:'手一滑，好在稳住了，惊出一身汗。',group:'luck',mood:-2},
 {id:'bug',icon:'🐛',title:'屋里飞进虫子',body:'追了半天也没抓住，烦人。',group:'luck',mood:-3},
 {id:'noisy',icon:'📢',title:'外面好吵',body:'施工的动静没完，静不下心。',group:'luck',mood:-4},
 {id:'lostsock',icon:'🧦',title:'少了一只袜子',body:'洗衣时发现少了一只，另一只去哪了？',group:'luck',mood:-2},
 {id:'homesick',icon:'🏠',title:'有点想家',body:'也没什么大事，就是忽然想念。',group:'luck',mood:-4},
 {id:'gooddream',icon:'💭',title:'做了个好梦',body:'醒来还记得片段，美滋滋的。',group:'luck',mood:7,energy:3},
 {id:'blackout',icon:'⚡',title:'突然停电',body:'屋里一黑 —— 几秒后电力才会恢复。',group:'life',mood:0,
  run:function(){
    blackout=true;autoMode='PAUSED_EVENT';
    clearTimeout(blackoutTimer);
    blackoutTimer=setTimeout(function(){
      blackout=false;
      if(autoMode==='PAUSED_EVENT')autoMode='AUTONOMOUS';
      updateAutoUI();log('电力恢复，继续日程','sys');
    },3600);
  }}
];
var EV_BY_ID={};EVENT_DEFS.forEach(function(e){EV_BY_ID[e.id]=e;});
// 把一条偶发事件真正发生：数值/特效 → 提示 → 推 AI 日记（带冷却）
function applyEvent(e){
  if(e.mood)clampStat('mood',stats.mood+e.mood);
  if(e.energy)clampStat('energy',stats.energy+e.energy);
  if(e.hunger)clampStat('hunger',stats.hunger+e.hunger);
  if(e.thirst)clampStat('thirst',stats.thirst+e.thirst);
  if(e.hygiene)clampStat('hygiene',stats.hygiene+e.hygiene);
  if(typeof e.run==='function')e.run();
  updateStats();
  // 情绪残留：心情波动大时，短期内情绪偏向这次经历
  if(typeof moodEcho!=='undefined'&&e.mood){
    if(e.mood>=5){moodEcho.mood='开心';moodEcho.until=Date.now()+30000+e.mood*1500;}
    else if(e.mood<=-5){moodEcho.mood=(e.id==='blue'?'有点低落':'烦躁');moodEcho.until=Date.now()+30000+Math.abs(e.mood)*1500;}
  }
  showToast(e.icon,e.title,e.body);
  pushEvent(e.title,e.body,'event');
  log(e.icon+' '+e.title+' · '+e.body,'event');
  noteOccasion('ev_'+e.id,e.title,e.body,'ai',1);   // 偶发 → 推 AI 日记
  autoSave();
}
// 随机抽一件"生活意外 / 小确幸小烦恼"（状态告急、时间氛围由专门逻辑触发）
function rollEvent(){
  if(blackout||Math.random()>0.11)return;
  var pool=EVENT_DEFS.filter(function(e){return e.group==='life'||e.group==='luck';});
  var e=pool[Math.floor(Math.random()*pool.length)];
  applyEvent(e);
}
var ACH_DEFS=[
 {id:'first_day',icon:'🌅',name:'完整一天',desc:'做完 11 步日程'},
 {id:'chef',icon:'🍳',name:'掌勺人',desc:'累计做菜 5 次'},
 {id:'streak3',icon:'🔥',name:'状态管理师',desc:'连续 3 天无状态告急'},
 {id:'guest3',icon:'🎉',name:'人气王',desc:'接待 3 位客人'},
 {id:'tidy',icon:'✨',name:'一尘不染',desc:'清洁 80 以上时完成一天'}
];
var COUNTERS={days:0,cleanDays:0,cook:0,guests:0,meals:0}, unlocked={}, redHit=false;
function unlock(id){if(unlocked[id])return false;unlocked[id]=true;return true;}
function renderAch(){
  var h='';
  ACH_DEFS.forEach(function(a){h+='<span class="badge'+(unlocked[a.id]?' on':'')+'" title="'+a.name+'：'+a.desc+'">'+a.icon+'</span>';});
  var ab=document.getElementById('achbar');if(ab)ab.innerHTML=h;
  var n=ACH_DEFS.filter(function(a){return unlocked[a.id];}).length;
  var as=document.getElementById('achsum');if(as)as.textContent='▤ 成就与统计（'+n+'/'+ACH_DEFS.length+' · 点开查看）';
  var al=document.getElementById('achlist');
  if(al){
    var s='已过 '+COUNTERS.days+' 天 · 连续无告急 '+COUNTERS.cleanDays+' 天 · 做菜 '+COUNTERS.cook+' 次 · 客人 '+COUNTERS.guests+' 位 · 用餐 '+COUNTERS.meals+' 次';
    var d='';
    ACH_DEFS.forEach(function(a){d+='<div class="mi">'+(unlocked[a.id]?a.icon:'▫')+' <b>'+a.name+'</b> <span style="color:#5f7a90">'+a.desc+'</span></div>';});
    al.innerHTML='<div class="mi" style="color:#ffd479">'+s+'</div>'+d;
  }
  // 成就页签若在设置里打开，同步刷新
  if(typeof renderAchView==='function')renderAchView();
}
function checkAch(){
  var got=[];
  if(COUNTERS.days>=1&&unlock('first_day'))got.push('first_day');
  if(COUNTERS.cook>=5&&unlock('chef'))got.push('chef');
  if(COUNTERS.cleanDays>=3&&unlock('streak3'))got.push('streak3');
  if(COUNTERS.guests>=3&&unlock('guest3'))got.push('guest3');
  if(COUNTERS.days>=1&&stats.hygiene>=80&&unlock('tidy'))got.push('tidy');
  got.forEach(function(id){
    var a=ACH_DEFS.filter(function(x){return x.id===id;})[0];
    showToast(a.icon,'成就解锁 · '+a.name,a.desc,true);
    pushEvent('🏆 '+a.name,a.desc,'ach');
    log('成就解锁：'+a.name,'ach');
  });
  if(got.length){renderAch();autoSave();}
  else renderAch();
}
var SAVE_KEY='oneRoom3D_v1';
function setSaveTime(t){var e=document.getElementById('setTime');if(e)e.textContent=t;}
function stamp(){var d=new Date();return ('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);}
function saveGame(silent){
  if(window.oneRoomModeler)return;
  try{
    var data={v:1,stats:stats,bag:bag,aiStep:aiStep,dayDone:dayDone,autoMode:autoMode,autoOn:!!autoTimer,
      events:events.slice(-30),COUNTERS:COUNTERS,unlocked:unlocked,redHit:redHit,life:LIFE,
      needCool:needCool,needChain:needChain,phaseOverride:phaseOverride,
      persona:persona,personaName:personaName,playMode:playMode,memMode:memMode,timeMode:timeMode,
      weatherIdx:weatherIdx,weatherMode:weatherMode,
      lifeEvents:lifeEvents.slice(-200),longMemory:longMemory.slice(-50),
      furn:FURN.map(function(f){return [f.id,f.x,f.z,f.rot,f.lamp?!!f.lamp.on:null,f.lamp&&f.lamp.manual!==null?!!f.lamp.manual:null,(f.floor||0)];}),
      shell:SHELL_CFG,ts:Date.now()};
    localStorage.setItem(SAVE_KEY,JSON.stringify(data));
    // 双磁盘镜像：LocalStorage 被清空/重建时，普通 JSON 仍在桥接目录里
    try{if(window.aiBridge&&window.aiBridge.writeSaveMirror){window.aiBridge.writeSaveMirror(data,1);window.aiBridge.writeSaveMirror(data,2);}}catch(e){}
    setSaveTime('💾 已存 '+stamp());
    if(!silent)log('进度已保存到本机','sys');
  }catch(e){setSaveTime('存档不可用');if(!silent)log('存档失败：'+e.message,'sys');}
}
function loadGame(byUser){
  if(window.oneRoomModeler)return false;
  var d=null;
  try{d=JSON.parse(localStorage.getItem(SAVE_KEY));}catch(e){}
  // LocalStorage 被清空/重建时，从桥接目录的两份磁盘镜像里取最新的一版
  try{
    if(window.aiBridge&&window.aiBridge.readSaveMirror){
      [1,2].forEach(function(slot){
        var m=window.aiBridge.readSaveMirror(slot);
        if(m&&m.v===1&&(!d||(m.ts||0)>(d.ts||0)))d=m;
      });
    }
  }catch(e){}
  if(!d||d.v!==1){if(byUser)log('没有找到可用存档','sys');return false;}
  try{
    stats=Object.assign({},START,d.stats||{});bag=(d.bag||[]).slice(0,5);
    LIFE=mergeLife(d.life);if(typeof updateWalletHud==='function')updateWalletHud();
    aiStep=d.aiStep||0;dayDone=!!d.dayDone;autoMode=d.autoMode||'AUTONOMOUS';
    events=d.events||[];
    COUNTERS=Object.assign({days:0,cleanDays:0,cook:0,guests:0,meals:0},d.COUNTERS||{});
    unlocked=d.unlocked||{};redHit=!!d.redHit;
    needCool=d.needCool||{};needChain=d.needChain||[];
    phaseOverride=(typeof d.phaseOverride==='number')?d.phaseOverride:-1;lastPhase=-2;
    if(d.persona)PERSONA_KEYS.forEach(function(k){if(typeof d.persona[k]==='number')persona[k]=d.persona[k];});
    if(d.personaName)personaName=d.personaName;
    if(d.playMode)playMode=d.playMode;
    if(d.memMode)memMode=d.memMode;
    if(d.timeMode){timeMode=d.timeMode;if(timeMode==='realtime')phaseOverride=-1;}
    if(typeof d.weatherIdx==='number')weatherIdx=Math.max(0,Math.min(WEATHER_CFG.length-1,d.weatherIdx));
    if(d.weatherMode)weatherMode=(d.weatherMode==='fixed'||d.weatherMode==='manual')?'fixed':'random';
    lifeEvents=d.lifeEvents||[];longMemory=d.longMemory||[];
    if(d.shell){SHELL_CFG=Object.assign(defaultShell(),d.shell);SHELL_CFG.floors=Object.assign(defaultShell().floors,d.shell.floors||{});
      SHELL_CFG.upperCellsOff=SHELL_CFG.upperCellsOff||{};buildShell();}
    (d.furn||[]).forEach(function(a){
      var f=FURN_BY_ID[a[0]];
      var baseId=String(a[0]).split('#')[0];
      if(!f&&LIB_BY_ID[baseId]){   // 库家具：读档时重建（放到存档格，不再找空位）；副本 id 取 #N 后缀
        f=spawnLibFurn(baseId,[Math.round(a[1]+5.5),Math.round(a[2]+2.5)],true);
        if(f&&f.id!==a[0]){delete FURN_BY_ID[f.id];f.id=a[0];FURN_BY_ID[f.id]=f;}   // 还原唯一 id（含 #2/#3）
      }
      if(!f)return;
      f.x=a[1];f.z=a[2];f.rot=a[3]||0;f.floor=a[6]||0;
      f.node.position.set(f.x,floorBase(f),f.z);f.node.rotation.y=f.rot*Math.PI/180;
      if(f.lamp){f.lamp.on=(a[4]===true);f.lamp.manual=(a[5]===true||a[5]===false)?a[5]:null;f.lamp.light.position.set(f.x,lampY(f),f.z);f.lamp.bulb.position.set(f.x,lampY(f),f.z);}
    });
    // 存档里被删掉的家具：清掉当前屋里多出来的实例（原有家具也可被删，故不局限 lib）
    var savedIds=(d.furn||[]).map(function(a){return a[0];});
    FURN.slice().forEach(function(f){if(savedIds.indexOf(f.id)<0)removeLibFurn(f,true);});
    if(typeof renderLibPanel==='function')renderLibPanel();
    clearInterval(autoTimer);autoTimer=d.autoOn?setInterval(function(){aiNext(false);},1500):null;
    target=null;anim.actSeg=null;anim.actFurn=null;blackout=false;
    curFloor=0;viewFloor=0;
    if(typeof updateFloorBtn==='function')updateFloorBtn();
    if(typeof camTarget!=='undefined')camTarget.y=0.4;
    spr.position.set(0.5,CHAR_H/2,0.5);sh.position.set(0.5,0.03,0.5);
    updateStats();updateAutoUI();updateHud();renderAch();deriveMood();updateCompanionUI();updateClock();
    setSaveTime('📂 读自 '+stamp());
    // 应用建模台回流的家具尺寸（在存档家具恢复后覆盖）
    try{applyModelSizes();}catch(e){}
    if(byUser)log('已读取存档（第 '+Math.min(aiStep+1,AI_SCRIPT.length)+'/'+AI_SCRIPT.length+' 步）','sys');
    return true;
  }catch(e){if(byUser)log('读取失败：'+e.message,'sys');return false;}
}
function autoSave(){saveGame(true);}

// ===== 建模台共享配置：家具尺寸 / 硬装 从建模台回流到游戏 =====
var MCKEY='oneRoom3D_modelcfg';
function mcfgRead(){
  try{
    if(window.modelCfg&&typeof window.modelCfg.readModelCfg==='function'){
      var c=window.modelCfg.readModelCfg();if(c&&c.v===1)return c;
    }
  }catch(e){}
  try{var s=localStorage.getItem(MCKEY);if(s){var c2=JSON.parse(s);if(c2&&c2.v===1)return c2;}}catch(e){}
  return null;
}
// 应用家具尺寸覆盖：按 baseId 命中，改 f.w/d/h 后重建模型节点（保留位置/旋转/灯态）
function applyModelSizes(){
  var cfg=mcfgRead();if(!cfg||!cfg.furnSize)return 0;
  var n=0;
  FURN.slice().forEach(function(f){
    var base=f.baseId||f.id, ov=cfg.furnSize[base];
    if(!ov)return;
    var wasOn=f.lamp?!!f.lamp.on:false, hadManual=f.lamp?f.lamp.manual:null;
    if(f.lamp){if(f.lamp.light)scene.remove(f.lamp.light);if(f.lamp.bulb)room.remove(f.lamp.bulb);f.lamp=null;}
    if(f.node){room.remove(f.node);f.node=null;}
    pickables=pickables.filter(function(p){return p.userData.furn!==f;});
    if(typeof ov.w==='number')f.w=ov.w;if(typeof ov.d==='number')f.d=ov.d;if(typeof ov.h==='number')f.h=ov.h;
    buildFurnNode(f);
    if(f.flag==='lamp'){addFurnLamp(f);f.lamp.on=wasOn;f.lamp.manual=hadManual;}
    n++;
  });
  return n;
}
window.addEventListener('beforeunload',function(){saveGame(true);});
// P1：状态卡一键派发（沿用需求驱动的去处，饱食走食物链）
var NEED_TIP={hunger:'填饱肚子',thirst:'补水',energy:'休息一会',mood:'放松心情',hygiene:'去清洁'};
function dispatchNeed(k){
  if(typeof outingAway==='function'&&outingAway()){
    showToast('🎡','已经在户外游玩了','它现在不在家，等回来再派它做事',false);
    log('它在户外游玩，屋内活动暂时不能操作','sys');
    needChain=[];
    return;
  }
  var bases=[];
  if(k==='hunger'){
    // 一键连串：按背包状态排好「取食材→做菜→吃饭」整条链，先派第一站
    var chain=[];
    if(bag.indexOf('菜')>=0)chain=[{id:'dining',why:'把做好的菜吃了'}];
    else if(bag.indexOf('食材')>=0)chain=[{id:'stove',why:'把食材做成菜'},{id:'dining',why:'吃完这份菜'}];
    else chain=[{id:'fridge',why:'先取一份食材'},{id:'stove',why:'把食材做成菜'},{id:'dining',why:'吃完这份菜'}];
    bases=[chain[0].id];needChain=chain.slice(1);
  }
  else if(k==='thirst')bases=['sideTable','sink'];
  else if(k==='energy')bases=['bed','sofa'];
  else if(k==='mood')bases=['roundTable','shelf'];
  else if(k==='hygiene')bases=['showerSet','washbasin'];
  log('状态派发（'+Math.round(stats[k])+'）· '+NEED_TIP[k],'human');
  var f=null;
  for(var i=0;i<bases.length&&!f;i++)f=commandByBase(bases[i],'human',true);
  if(!f){showToast('⚠','暂时走不到','附近没有可到达的「'+NEED_TIP[k]+'」目标',false);needChain=[];}
}
// 就近脱困：把角色挪到最近的非障碍、非贴墙空格
function unstick(){
  var b=buildBlocked();
  var cx=Math.round(spr.position.x+5.5),cz=Math.round(spr.position.z+2.5);
  var best=null;
  for(var dx=-3;dx<=3;dx++)for(var dz=-3;dz<=3;dz++){
    var nx=cx+dx,nz=cz+dz;
    if(nx<0||nx>=12||nz<0||nz>=6||b[nx][nz])continue;
    var sc=dx*dx+dz*dz+wallPenalty(nx,nz);
    if(!best||sc<best.sc)best={x:nx,z:nz,sc:sc};
  }
  if(best){spr.position.set(best.x-5.5,0.95,best.z-2.5);sh.position.set(best.x-5.5,0.03,best.z-2.5);}
}
// ===== 楼层系统：楼梯上下楼 =====
var curFloor=0;              // 人物实际所在楼层 0=一楼 1=二楼（走楼梯改变）
var viewFloor=0;             // 视角所在楼层 0=一楼 1=二楼（楼层按钮改变，不影响人物）
var floorYAnim=null;         // {to,t0} 相机高度缓动
function floorHeight(){return curFloor*(SHELL_CFG.levelH||2.0);}   // 人物脚下高度
function viewHeight(){return viewFloor*(SHELL_CFG.levelH||2.0);}   // 视角目标高度
// 家具随查看楼层显隐：高于当前查看层的家具（含灯和灯泡）整体隐藏。
// 一楼视角看不到二楼家具；二楼视角一楼全部保留（与墙的显隐规则一致）。
function tickFurnFloorVisible(){
  var vf=(typeof building!=='undefined'&&building)?bmFloor:viewFloor;
  for(var i=0;i<FURN.length;i++){
    var f=FURN[i],on=(f.floor||0)<=vf;
    if(f.node&&f.node.visible!==on)f.node.visible=on;
    if(f.lamp){
      if(f.lamp.bulb&&f.lamp.bulb.visible!==on)f.lamp.bulb.visible=on;
      if(f.lamp.light&&f.lamp.light.visible!==on)f.lamp.light.visible=on;
    }
  }
}
function tickUpperFade(){
  if(typeof updateFloorBtn==='function')updateFloorBtn();
  // 一楼视角：二楼内容整体隐藏（楼板、墙、灯都在一起）；二楼视角：全部实体显示
  var vis=(typeof building!=='undefined'&&building)?(bmFloor===1):!!viewFloor;
  if(UPPER.visible!==vis)UPPER.visible=vis;
  if(!upperPlates.length)return;
  for(var i=0;i<upperPlates.length;i++){
    var mt=upperPlates[i].material;if(!mt)continue;
    if(mt.transparent){mt.transparent=false;mt.needsUpdate=true;}
    mt.opacity=1;mt.depthWrite=true;
  }
}
function stairAt(gx,gz){
  var list=SHELL_CFG.stairs||[];
  for(var i=0;i<list.length;i++)if(list[i].gx===gx&&list[i].gz===gz)return list[i];
  return null;
}
function anyStairs(){return (SHELL_CFG.stairs||[]).length>0&&SHELL_CFG.upperOn;}
// 常态界面楼层按钮：只切「视角楼层」——镜头升降 + 二楼显隐，人物留在原楼层继续做事
function updateFloorBtn(){
  var el=document.getElementById('floorBtnLabel'),b=document.getElementById('btnFloor');
  if(el)el.textContent=viewFloor?'2F':'1F';
  if(b){b.classList.toggle('on',!!viewFloor);b.title=viewFloor?'视角在 2F · 点击回到一楼':'视角在 1F · 点击切到二楼';}
}
function toggleViewFloor(){
  viewFloor=viewFloor?0:1;
  // 建造模式：楼层按钮切的是编辑楼层（建造墙壁/地板/放家具都落到这一层）
  if(typeof building!=='undefined'&&building&&typeof bmSetFloor==='function'){
    bmSetFloor(viewFloor);
  }else{
    // 只动镜头高度，绝不移动人物 y——人继续在他当前楼层做事
    floorYAnim={to:viewHeight(),t0:performance.now()};
  }
  updateFloorBtn();
  if(typeof syncRoomGrid==='function')syncRoomGrid();   // 网格跟随视角楼层
  var where=viewFloor?'二楼':'一楼';
  showToast('⇅',(typeof building!=='undefined'&&building?'编辑层':'视角')+'切到'+where,
    (typeof building!=='undefined'&&building?'家具/墙将建在这一层':'人物仍在'+(curFloor?'二楼':'一楼')+'照常做事'),false);
}
function setFloorY(y,instant){
  spr.position.y=y+CHAR_H/2;sh.position.y=y+0.03;
  if(typeof camTarget!=='undefined'&&!instant)floorYAnim={to:y,t0:performance.now()};
}
function tickFloorCam(){
  if(!floorYAnim)return;
  var want=floorYAnim.to+0.4,k=0.12;
  camTarget.y+=(want-camTarget.y)*k;
  if(performance.now()-floorYAnim.t0>900||Math.abs(camTarget.y-want)<0.02){camTarget.y=want;floorYAnim=null;}
}
// 角色走到楼梯格：切换楼层（有楼梯且二楼开启才生效）
function maybeChangeFloor(wp){
  if(!anyStairs())return;
  var gx=Math.round(wp.x+5.5),gz=Math.round(wp.z+2.5);
  if(!stairAt(gx,gz))return;
  var nf=curFloor?0:1;
  curFloor=nf;
  setFloorY(floorHeight(),false);
  viewFloor=nf;                       // 人物走楼梯换层时，视角跟随到同一层
  floorYAnim={to:viewHeight(),t0:performance.now()};
  updateFloorBtn();
  log((nf?'沿楼梯上了二楼':'沿楼梯下了一楼'),'sys');
  pushEvent((nf?'上楼':'下楼'),nf?'顺着楼梯到了二楼':'从楼梯回到一楼','human');
}

function moveStep(){
  if(!target)return;
  var wp=target.path[target.idx];
  var legFl=(typeof wp.fl==='number')?wp.fl:curFloor;
  var dx=wp.x-spr.position.x,dz=wp.z-spr.position.z,d=Math.hypot(dx,dz);
  // 原始 walk_run 素材面朝左：向右走需翻转(mir=-1)，向左走用原始(mir=1)。垂直走不改朝向
  if(Math.abs(dx)>0.01)walkFace=dx>0?-1:1;
  if(d<0.08){
    // 走到楼梯格：切到 toFl 指定楼层（上/下楼），并让视角跟随人物
    if(typeof wp.toFl==='number'&&wp.toFl!==curFloor){
      curFloor=wp.toFl;setFloorY(floorHeight(),true);
      viewFloor=curFloor;floorYAnim={to:viewHeight(),t0:performance.now()};updateFloorBtn();
      log((curFloor?'沿楼梯上了二楼':'沿楼梯下了一楼'),'sys');
      pushEvent((curFloor?'上楼':'下楼'),curFloor?'顺着楼梯到了二楼':'从楼梯回到一楼','human');
    }
    target.idx++;
    if(target.idx>=target.path.length){var f=target.f,src=target.src,demand=target.demand,seg=target.seg;curFloor=(f.floor||0);setFloorY(floorHeight(),true);target=null;updateHud();startAction(f,src,demand,seg);}
    return;
  }
  var sp=0.06;spr.position.x+=dx/d*sp;spr.position.z+=dz/d*sp;
  sh.position.x=spr.position.x;sh.position.z=spr.position.z;
  // 人物脚底高度跟随当前所在路径段的楼层（跨层走楼梯时平滑抬升）
  var legY=legFl*(SHELL_CFG.levelH||2.0);
  spr.position.y+=(legY+CHAR_H/2-spr.position.y)*0.25;
  sh.position.y=spr.position.y-CHAR_H/2+0.03;
  // 卡死兜底：连续多帧几乎没位移就重新规划
  if(Math.hypot(spr.position.x-target.lastX,spr.position.z-target.lastZ)<0.005){
    if(++target.stuck>40){var f=target.f;unstick();command(f);return;}
  }else{target.stuck=0;target.lastX=spr.position.x;target.lastZ=spr.position.z;}
}
function applyFurn(f,src){
  var rest={fridge:{},sink:{thirst:28},stove:{},chairL:{energy:3,mood:2},dining:{},chairR:{energy:3,mood:2},
    toilet:{hygiene:-10},washbasin:{hygiene:14},mirror:{mood:3},computer:{},shelf:{mood:7},pcChair:{energy:4},
    sofa:{energy:8,mood:6},table:{mood:4},tv:{mood:12},cabinet:{mood:3},plant:{mood:3},drawer:{mood:3},bed:{energy:25,mood:3},
    nightstand:{energy:5},plant2:{mood:3},armchair:{energy:6,mood:4},table2:{mood:4}};
  var fid=f.baseId||f.id;   // 副本(xxx#2)按原型结算，保证新增的原有家具效果一致
  var r=rest[fid]||(f.rest)||{};
  // 灯开关不在这里结算（toggleFurnLamp 已处理），避免重复
  Object.keys(r).forEach(function(k){stats[k]=Math.max(0,Math.min(100,stats[k]+r[k]));});
  // 食物链：冰箱取食材 → 灶台做成菜 → 餐桌吃菜恢复饱食
  var act=f.name.replace(/[RL2]/g,'')+'（'+ROOM_LABEL[f.room]+'）· 完成';
  if(fid==='fridge'){
    if(bag.indexOf('食材')<0&&bag.length<5){bag.push('食材');act='从冰箱取出一份食材 → 背包';}
    else act='看了眼冰箱，食材还够用';
  }else if(fid==='stove'){
    var i=bag.indexOf('食材');
    if(i>=0){bag.splice(i,1);if(bag.length<5)bag.push('菜');act='食材下锅，做成一份菜 → 背包';}
    else act='灶台空着：背包里没有食材';
  }else if(fid==='dining'){
    var j=bag.indexOf('菜'),k=bag.indexOf('食材');
    if(j>=0){bag.splice(j,1);stats.hunger=Math.min(100,stats.hunger+22);act='吃了做好的菜，饱食 +22';}
    else if(k>=0){stats.hunger=Math.min(100,stats.hunger+8);act='啃了口现成食材，饱食 +8';}
    else act='餐桌上没吃的：先去冰箱取食材、灶台做菜';
  }
  if(fid==='stove'&&bag.indexOf('菜')>=0)COUNTERS.cook++;
  if(fid==='dining'&&act.indexOf('吃了做好的菜')===0)COUNTERS.meals++;
  checkAch();
  updateStats();
  pushEvent(f.name+'：'+act,act,src||'ai');
  log(act,src||'ai');
  maybeNoteLife('act_'+f.id,'在'+f.name+'：'+act,'心情 '+personaMood,src||'ai',0.12);   // 偶记生活片段，非流水线
}

// ===== 自主行为：11 步日程 / 自动播放 / 指挥优先 =====
function updateAutoUI(){
  // 底部控制键已简化为 设置/人物/装修/日记，不再有暂停按钮；自动状态只在人物抽屉里显示
  var b=document.getElementById('btnAuto');
  if(b){
    if(b.querySelector('b')){
      b.querySelector('b').textContent=autoTimer?'⏸':'▶';
      b.querySelector('span').textContent=autoTimer?'暂停':'开始';
    }else b.textContent=autoTimer?'⏸ 暂停':'▶ 开始';
    b.classList.toggle('on',!!autoTimer);
  }
  var m=document.getElementById('modeTag');
  m.textContent=autoMode==='DIRECTED'?'指挥中（AI 暂停）':(playMode==='free'?'自由生活':'自主 (AI)');
  m.style.color=autoMode==='DIRECTED'?'#ff9d5c':'#5fd89a';
  if(playMode==='free'){
    document.getElementById('autoinfo').innerHTML=
      '<b>'+personaName+'</b> · 心情 '+personaMood+' · <b>'+phaseName()+'</b> · 正自己过着日子';
  }else{
    var nx=AI_SCRIPT[Math.min(aiStep,AI_SCRIPT.length-1)],nf=findFurnByBase(nx);
    document.getElementById('autoinfo').innerHTML=
      '需求优先 · 第 '+(COUNTERS.days+1)+' 天 · 第 '+(aiStep+1)+'/'+AI_SCRIPT.length+' 步 · <b>'+phaseName()+'</b> · 日程：'+(nf?nf.name:'—');
  }
}
// 需求优先级：哪项状态最低就先补哪项（阈值 48，低于即插队），补完有冷却防刷屏
// 按基础 id 找同类家具（含 bed#2 等副本、不同楼层），优先当前层，供需求派发/作息选目标
function findFurnsByBase(base){
  if(!base)return [];
  var list=FURN.filter(function(f){return f.id===base||f.baseId===base||f.id.indexOf(base+'#')===0;});
  function score(f){
    var floor=(f.floor||0)===curFloor?0:1;
    var d=(typeof spr!=='undefined')?Math.hypot(f.x-spr.position.x,f.z-spr.position.z):0;
    return floor*1000+d;
  }
  list.sort(function(a,b){return score(a)-score(b);});
  return list;
}
function findFurnByBase(base){var l=findFurnsByBase(base);return l[0]||null;}
// 同类家具逐个尝试：第一张床走不到就试下一张，避免“删了原床就不去新床”
function commandByBase(base,src,demand,seg){
  var list=findFurnsByBase(base);
  for(var i=0;i<list.length;i++)if(command(list[i],src,demand,seg))return list[i];
  return null;
}
var NEED_TH=48, needCool={}, needChain=[], demandStreak=0;
var NEED_LABEL={hunger:'饿了',thirst:'渴了',energy:'困了',mood:'闷了',hygiene:'脏了'};
function pickNeed(){
  if(needChain.length)return needChain.shift();
  var keys=['thirst','hunger','energy','hygiene','mood'],low=null,now=Date.now();
  keys.forEach(function(k){
    if((needCool[k]||0)>now)return;
    if(stats[k]<NEED_TH&&(!low||stats[k]<low.v))low={k:k,v:stats[k]};
  });
  if(!low)return null;
  needCool[low.k]=now+8000;   // 8 秒内不再因同一需求插队
  var k=low.k;
  if(k==='thirst')return {id:'sink',why:'渴了去喝水'};
  if(k==='hunger'){
    // 食物链：有菜→餐桌吃；有食材→灶台做；都没有→冰箱取食材（随后两步自动跟做）
    if(bag.indexOf('菜')>=0)return {id:'dining',why:'饿了吃饭'};
    // 没现成菜也没食材、且真饿狠了：它自己掏小金库点外卖（小金库的自主出口，不打断动作）
    var fridgeAny=false;for(var fk in LIFE.fridge){if((LIFE.fridge[fk]||0)>0){fridgeAny=true;break;}}
    if(!fridgeAny&&stats.hunger<25&&LIFE.pet.coins>=TAKEOUT[0].cost){
      needCool.hunger=now+90000;   // 点外卖后 90 秒不再因饿插队，避免连花
      orderTakeout(0);
      log('大肥鱼饿了自己点了外卖（花的小金库）','sys');
      return null;
    }
    if(bag.indexOf('食材')>=0)return {id:'stove',why:'饿了先做菜'};
    // 整条食物链：先取食材，随后自动做菜、吃饭（存对象，供 needChain.shift() 取用）
    needChain=[{id:'stove',why:'接着把食材做成菜'},{id:'dining',why:'接着把菜吃了'}];
    return {id:'fridge',why:'饿了先取食材'};
  }
  if(k==='energy')return {id:stats.energy<20?'bed':'sofa',why:'困了去休息'};
  if(k==='hygiene')return findFurnByBase('showerSet')?{id:'showerSet',why:'脏了去冲澡'}:{id:'washbasin',why:'脏了去洗漱'};
  if(k==='mood'){var rt=findFurnByBase('roundTable');return {id:rt?'roundTable':'shelf',why:rt?'闷了去聚餐':'闷了去看书'};}
  return null;
}
// ===== 自由作息：状态 + 五维性格加权选下一件事 =====
var playMode='free';  // 'free'=陪伴自由作息 / 'schedule'=旧11步日程（隐藏保留）
var lastActivityId=null, activityCooldown={};
function chooseFreeActivity(){
  var cand=[];
  function add(id,w,why){if(findFurnByBase(id)&&w>0)cand.push({id:id,w:w,why:why});}
  var p=persona, hour=new Date().getHours();
  // 生理需求：越缺权重越高（比固定日程更主动但不告急）
  add('sink',(100-stats.thirst)*0.9,'想喝水');
  add('fridge',(100-stats.hunger)*0.55,'找点吃的');
  if(bag.indexOf('菜')>=0)add('dining',55,'吃做好的菜');
  else if(bag.indexOf('食材')>=0)add('stove',45,'把食材做了');
  if(stats.energy<55)add(stats.energy<28?'bed':'sofa',(60-stats.energy)*1.1,'想休息');
  if(stats.hygiene<50)add('washbasin',(60-stats.hygiene)*0.7,'去洗漱');
  if(stats.mood<45)add('shelf',(55-stats.mood)*0.8,'看点书散心');
  // 性格偏好 + 时段：好奇心高爱到处逛，活跃度高爱动，规律度高按时段作息
  var activeBias=(p.activity-50)/50, warmBias=(p.warmth-50)/50, curBias=(p.curiosity-50)/50, regBias=(p.regularity-50)/50, optBias=(p.optimism-50)/50;
  add('tv',18+activeBias*10+ (stats.mood<60?10:0),'想看电视');
  add('shelf',14+curBias*18,'想看书');
  add('computer',12+curBias*20,'想用电脑');
  add('plant',8+curBias*14-optBias*4,'想去浇花');
  add('plant2',8+curBias*14-optBias*4,'想去看看绿植');
  add('sofa',12-activeBias*6,'想窝着');
  add('armchair',10-activeBias*5,'想坐坐');
  add('table',8,'想发会儿呆');
  add('table2',8,'想坐阳台');
  add('mirror',6-warmBias*3,'想照照镜子');
  add('dining',10+warmBias*8,'想到餐桌边');
  // 装修库新家具（摆出来了才会进候选，和原有家具一起加权过日子）
  if(stats.hygiene<70)add('showerSet',(80-stats.hygiene)*0.9,'想冲个澡');
  add('roundTable',14+warmBias*10,'想在圆桌聚餐');
  add('barstool',9-activeBias*4,'想去吧台凳坐坐');
  add('diningChair',8,'想去餐椅坐会儿');
  add('storageBench',7-activeBias*3,'想在床尾凳歇脚');
  add('sideTable',(100-stats.thirst)*0.5,'想喝口茶');
  // 规律作息：跟着真实时钟过日子——夜里睡、清晨洗漱、饭点觅食、深夜安静
  if(hour>=22||hour<6)add('bed',45+regBias*30,'夜深了该睡了');
  if(hour>=6&&hour<9)add('sink',15+regBias*15,'晨起洗漱');
  if((hour>=11&&hour<=13)||(hour>=17&&hour<=19)){   // 饭点：更想吃东西、去餐桌
    add('fridge',28,'到饭点了，找点吃的');
    add('dining',22+regBias*10,'到饭点了，坐到餐桌边');
  }
  if(hour>=21)add('sofa',14,'夜深了，安静待着');
  // 避免立刻重复刚做的事
  cand.forEach(function(c){if(c.id===lastActivityId)c.w*=0.25;});
  // 今天做过太多次的轻微降权
  cand.forEach(function(c){var n=activityCooldown[c.id]||0;if(n)c.w/=1+n*0.4;});
  if(!cand.length)return {id:'sofa',why:'待着'};
  // 加权随机
  var total=cand.reduce(function(s,c){return s+c.w;},0),r=Math.random()*total,pick=cand[0];
  for(var i=0;i<cand.length;i++){r-=cand[i].w;if(r<=0){pick=cand[i];break;}}
  return {id:pick.id,why:pick.why};
}
function deriveMood(){
  var avg=(stats.hunger+stats.thirst+stats.energy+stats.mood+stats.hygiene)/5;
  var p=persona.optimism;
  if(target||anim.actSeg)personaMood='专注';
  else if(typeof moodEcho!=='undefined'&&moodEcho.mood&&Date.now()<moodEcho.until&&avg>=40)personaMood=moodEcho.mood;   // 情绪残留期
  else if(avg<35)personaMood='有点低落';
  else if(avg<55)personaMood=(p<45?'烦躁':'平静');
  else if(stats.mood>75&&p>60)personaMood='开心';
  else if(stats.energy<40)personaMood='困倦';
  else personaMood='平静';
}
function aiNext(manual){
  // 大肥鱼外出期间不在家：不派发屋内日程，让"外出"在时间上真正发生
  if(outingAway()){
    if(manual)log('它出门玩去了，屋里没人 · '+fmtDur(LIFE.outing.active.end-Date.now())+'后回来','sys');
    return;
  }
  // 兼容旧存档：残留的 dayDone 直接翻到新的一天，不再停摆
  if(dayDone){aiStep=0;dayDone=false;}
  if(blackout){if(manual)log('停电中，等电力恢复…','sys');return;}
  if(loopState){if(manual)log('它正在持续做一件事，点顶部徽标或右键「停止」可中断…','sys');return;}
  if(autoMode==='DIRECTED'){if(manual)log('正在听你指挥，等它做完这步再继续…','sys');return;}
  if(target||anim.actSeg){if(manual)log('它正忙着，等这步走完…','sys');return;}
  if(editing||pressing)return;   // 编辑家具/按着鼠标时不插话
  // 需求优先：告急时插队去补，补完日程继续从原步数走
  // 但连续插队 4 次后强制让日程走一步（饥饿保护），避免状态长期告急时日程永久停摆
  // 已排好的连串链优先消费，不受插队次数限制，保证「取食材→做菜→吃饭」一气呵成
  var need=needChain.length?pickNeed():((demandStreak<4)?pickNeed():null);
  if(need){
    var nf=commandByBase(need.id,'ai',true);
    if(nf){
      demandStreak++;
      log('需求插队：'+need.why+' → '+nf.name,'ai');
      updateAutoUI();return;
    }
    // 补给家具走不到：清掉这条连锁，下次换别的需求或继续日程，避免卡死
    needChain=[];
  }
  demandStreak=0;   // 本轮回到日程，重置插队计数
  // 自由作息：按状态+性格挑一件事，不再走固定 11 步
  if(playMode==='free'){
    var act=chooseFreeActivity(),f=commandByBase(act.id,'ai');
    if(f){
      lastActivityId=act.id;activityCooldown[act.id]=(activityCooldown[act.id]||0)+1;
      log('自由作息：'+act.why+' → '+f.name,'ai');
      maybeNoteLife('free_'+act.id,'它想去'+f.name,act.why,'ai',0.1);   // 偶记，不记每次选择
      updateAutoUI();return;
    }
    log('自由作息：走不到'+(act.id||'目标')+'，换一件事','sys');return;
  }
  // 旧 11 步日程（隐藏保留，schedule 模式可切回）
  var f2=commandByBase(AI_SCRIPT[aiStep],'ai');
  if(!f2){
    log('跳过走不到的「'+AI_SCRIPT[aiStep]+'」，继续下一步','sys');
    aiStep++;
    if(aiStep>=AI_SCRIPT.length){COUNTERS.days++;aiStep=0;dayDone=false;}
    updateAutoUI();return;
  }
  log('自主行动 '+(aiStep+1)+'/'+AI_SCRIPT.length+'：走向'+f2.name,'ai');
  updateAutoUI();
}
function toggleAuto(){
  if(autoTimer){
    clearInterval(autoTimer);autoTimer=null;
    log('自动播放已暂停','sys');
  }else{
    autoTimer=setInterval(function(){aiNext(false);},1500);
    log('自动播放已开启 · '+AI_SCRIPT.length+' 步日程','sys');
  }
  updateAutoUI();
}
function resetDay(){
  if(autoTimer)toggleAuto();
  if(loopState)cancelLoop(true);
  target=null;updateHud();
  anim.actSeg=null;anim.actFrames=0;anim.actFurn=null;anim.actSrc='ai';
  document.getElementById('prog').style.display='none';
  stats=Object.assign({},START);bag=[];aiStep=0;dayDone=false;events=[];decayAcc=0;lastDecayT=0;autoMode='AUTONOMOUS';needCool={};needChain=[];demandStreak=0;
  LIFE=defaultLife();if(typeof updateWalletHud==='function')updateWalletHud();
  phaseOverride=-1;lastPhase=-2;closeActMenu();
  redHit=false;blackout=false;clearTimeout(blackoutTimer);
  spr.position.set(0.5,CHAR_H/2,0.5);sh.position.set(0.5,0.03,0.5);
  logHist=[];document.getElementById('log').innerHTML='';
  updateStats();updateAutoUI();renderAch();setAct('已重置 · 角色回到客厅待机…');
  log('新的一天开始，五状态已复位','sys');autoSave();
}
function renderDiary(){
  var h='';
  var who=personaName||'它';
  document.getElementById('diaryTitle').textContent='📖 '+who+'的生活日记';
  h+='<div class="dcard" style="border-color:#eadabc;color:#9c8567;font-size:11px;line-height:1.6">这里只记<b>偶发小事、心情起伏和真实互动</b>。吃饭喝水走路这类日常动作只在右下角一闪而过、不保存，不会写进日记。</div>';
  var src=lifeEvents.slice().reverse();
  if(!src.length)h+='<div class="dcard">还没有值得记下的小事。让它自己过一会儿日子，偶尔会有新鲜事发生。</div>';
  src.forEach(function(e){
    var cls=e.src==='human'?'human':e.src==='sys'?'sys':'';
    var tag=e.src==='human'?'你':e.src==='sys'?'系统':e.src==='event'?'突发':who;
    h+='<div class="dcard '+cls+'"><span class="dt">'+e.ts+' · '+e.mood+'</span>'+e.title+
       '<span class="dtag">'+tag+'</span><div class="db">'+e.body+'</div></div>';
  });
  if(longMemory.length){
    h+='<div class="dcard" style="border-color:#c9a3ff"><span class="dt">长期记忆 · '+longMemory.length+' 条</span>'+
       longMemory.slice(-12).reverse().map(function(e){return '· '+e.title;}).join('<br>')+'</div>';
  }
  if(memMode==='ai')h+='<div class="dcard" style="border-color:#7fd1ff"><span class="dt">记忆模式</span>这些偶发小事也会同步给接入的 AI（它有自己的记忆系统）。</div>';
  document.getElementById('diaryList').innerHTML=h;
}
function showDiary(){renderDiary();document.getElementById('diaryView').classList.add('on');}
function hideDiary(){document.getElementById('diaryView').classList.remove('on');}
// 面板按钮同样弹动作菜单；菜单浮层定位在场景内，客户端坐标需裁到场景范围
function panelFurn(e,id){
  var f=FURN_BY_ID[id];if(!f)return;
  openActMenu(f,e.clientX||window.innerWidth-360,e.clientY||220);
}
// UI3：编辑器已改为「点画面里的家具选中」，不再用房间分组列表（家具挪位后分组会失真）
// 家具模型清单（23 件已全部就位）
(function(){
  var ml=document.getElementById('misslist');if(!ml)return;   // 家具清单已从人物抽屉移除，保留兼容
  var h='<div class="mi" style="color:#5fd89a">✓ '+FURN.length+'/'+FURN.length+' 件 GLB 模型已全部接入，无占位框</div>';
  FURN.forEach(function(f){
    h+='<div class="mi"><span class="f">'+f.id+'.glb</span>'+f.name+
       ' <span style="color:#5f7a90">'+ROOM_LABEL[f.room]+' · '+f.w+'×'+f.d+'×'+f.h+'</span>'+
       ' <span class="rm">已接入</span></div>';
  });
  ml.innerHTML=h;
})();
updateStats();renderAch();
// 自主行为：桌面版等玩家点「进入这间屋」再开（开始菜单门控），浏览器/建模台立即开（便于调试/回归）
if(!(window.aiBridge&&window.aiBridge.dir)){
  autoTimer=setInterval(function(){aiNext(false);},1500);
  log('自动播放已开启 · '+AI_SCRIPT.length+' 步日程','sys');
}
updateAutoUI();

var t0=performance.now(),frameCount=0;
var _autoQualityDone=false;   // 弱机自适应：只评估一次，不覆盖玩家手动选择的画质
// ===================== 生活系统 v1.0（钱包/打工/外出/种植/厨房/仓库）=====================
// 时间基准：1 游戏小时 = 1 现实小时（3600000 毫秒）；全部用 Date.now() 绝对时间戳，关游戏也在走
var LIFE_HOUR_MS = 3600000;
// 把毫秒时长格式化成「X 小时 Y 分」/「X 分钟」/「X 秒」，供各处倒计时与提示统一使用
function fmtDur(ms){
 ms=Math.max(0,ms);
 if(ms<60000)return Math.max(1,Math.ceil(ms/1000))+' 秒';
 var min=Math.ceil(ms/60000),h=Math.floor(min/60),m=min%60;
 if(h<=0)return m+' 分钟';
 return m?(h+' 小时 '+m+' 分'):(h+' 小时');
}
function dayId(){var d=new Date();return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate();}

var CROPS={
 cabbage:{n:'小白菜',ic:'🥬',seed:3,h:24,y:2,price:5},
 tomato:{n:'番茄',ic:'🍅',seed:8,h:24,y:3,price:9},
 carrot:{n:'胡萝卜',ic:'🥕',seed:5,h:30,y:3,price:7},
 corn:{n:'玉米',ic:'🌽',seed:12,h:30,y:2,price:18},
 rice:{n:'水稻',ic:'🌾',seed:9,h:36,y:3,price:11},
 strawberry:{n:'草莓',ic:'🍓',seed:15,h:48,y:3,price:14}
};
var JOBS=[
 {id:'errand',n:'跑腿送件',ic:'🚴',h:1,pay:8},
 {id:'store',n:'便利店值守',ic:'🏪',h:2.25,pay:18},
 {id:'chef',n:'餐厅帮厨',ic:'🍜',h:3,pay:25},
 {id:'warehouse',n:'仓库分拣',ic:'📦',h:4.5,pay:40},
 {id:'clean',n:'上门保洁',ic:'🧹',h:5,pay:45},
 {id:'writer',n:'兼职撰稿',ic:'✍️',h:6,pay:60}
];
function _ev(){return Array.prototype.slice.call(arguments);}
var PLACES=[
 {id:'cafe',n:'巷口咖啡厅',ic:'☕',cost:15,h:1,free:false,ev:_ev('窗台睡着一只橘猫，我看了很久','拿铁拉花是小熊，舍不得喝','隔壁桌讲故事，跟着笑了一路','被认错成店员，有点尴尬')},
 {id:'movie',n:'看一场电影',ic:'🎬',cost:30,h:2,free:false,ev:_ev('关于深海的片子，久久没说话','前排爆米花桶掉了，全场都笑','太无聊，中途睡着了','散场下雨，在檐下等了好一会')},
 {id:'river',n:'河边闲逛',ic:'🌳',cost:0,h:1.5,free:true,ev:_ev('捡到好看的鹅卵石，放进口袋','有人放风筝，挂树上了','河边坐很久，水声很吵但安心','突然下雨，一路跑回家')},
 {id:'mall',n:'逛商场',ic:'🏬',cost:0,h:2,free:true,ev:_ev('试了一堆衣服，最后什么都没买','免费试吃排了好长的队','在喷泉边看人发呆','迷路了，绕了好久才出去')},
 {id:'book',n:'旧书店',ic:'📚',cost:0,h:1.5,free:true,ev:_ev('翻到一本夹着旧车票的书','老板猫趴在书上睡觉','站着一连读了半本','想买，摸摸口袋又放回去了')},
 {id:'park',n:'小游乐园',ic:'🎡',cost:35,h:3,free:false,ev:_ev('旋转木马转了一圈又一圈','棉花糖黏在了头发上','坐摩天轮，到最高点闭眼','和一个小朋友成了短暂的朋友')},
 {id:'beach',n:'去海边',ic:'🌊',cost:0,h:4,free:true,ev:_ev('捡了一口袋贝壳','看海发呆，忘了时间','浪花打湿了鞋，凉凉的','夕阳把海染成橘色，没说话')},
 {id:'cat',n:'猫咖',ic:'🐱',cost:0,h:2,free:true,ev:_ev('被一群猫包围，不想走了','一只橘猫赖在腿上睡着了','想摸的那只高冷猫终于蹭了我','临走时店员送了张猫咪贴纸')},
 {id:'market',n:'菜市场卖菜',ic:'🧺',cost:0,h:1.5,free:true,sell:true,ev:_ev('今天的菜很新鲜，卖得顺利','摊子前没什么人，剩下的带回来了','有个阿姨多夸了我两句','收摊时天已经黑了')}
];
var RECIPES=[
 {id:'veg',n:'清炒小白菜',ic:'🥗',need:{cabbage:2},fx:{hunger:18},type:'dish'},
 {id:'soup',n:'番茄蛋汤',ic:'🍲',need:{tomato:2},fx:{hunger:22,thirst:8},type:'dish'},
 {id:'carrot',n:'胡萝卜丝',ic:'🥕',need:{carrot:2},fx:{hunger:16,mood:2},type:'dish'},
 {id:'rice',n:'米饭',ic:'🍚',need:{rice:2},fx:{hunger:28},type:'dish'},
 {id:'stew',n:'什锦杂烩',ic:'🥘',need:{carrot:1,corn:1,tomato:1},fx:{hunger:32,mood:4},type:'dish'},
 {id:'cornjuice',n:'玉米汁',ic:'🌽',need:{corn:2},fx:{thirst:28,hunger:6},type:'drink'},
 {id:'berryjuice',n:'草莓汁',ic:'🍓',need:{strawberry:3},fx:{thirst:30,hunger:5},type:'drink'}
];
var SNACK={cost:3,hunger:12};
var FURN_PRICE={barstool:15,diningChair:18,storageBench:35,roundTable:60,sideTable:22,showerSet:45,floorLamp:30,pendantLight:55,washingMachine:70,coatRack:25,
 fridge:80,stove:70,bed:90,table:40,chair:15,sofa:85,sink:35,dining:45,toilet:50,washbasin:40,mirror:25,computer:75,shelf:60,tv:70,cabinet:55,drawer:35,nightstand:25,plant:20,armchair:50};
function furnPrice(id){return FURN_PRICE[id]||30;}

function defaultLife(){return {
 wallet:{coins:30,lastClaimDay:-1,todayEarn:0,todaySpend:0,ledger:[]},
 pet:{coins:0,ledger:[],goal:{n:'看电影',target:30}},
 job:{count:0,lastDay:-1,active:null,cooldownUntil:0},
 outing:{active:null,lastResult:null,visits:{}},
 farm:[null,null,null,null,null,null],
 fridge:{},warehouse:[]
};}
function mergeLife(d){
 var b=defaultLife();if(!d)return b;
 ['wallet','pet','job','outing'].forEach(function(k){b[k]=Object.assign(b[k],d[k]||{});});
 if(Array.isArray(d.farm))b.farm=d.farm;
 if(d.fridge)b.fridge=d.fridge;
 if(Array.isArray(d.warehouse))b.warehouse=d.warehouse;
 return b;
}
var LIFE=defaultLife();
function lifeSave(){try{autoSave();}catch(e){}}

// ---- 钱包：双钱包 + 上线领钱 + 智能扣款 ----
function lifeLog(w,n,r){var leg=(w==='home'?LIFE.wallet:LIFE.pet).ledger;leg.unshift({t:Date.now(),n:n,r:r});if(leg.length>50)leg.length=50;}
function earn(w,n,r){var p=(w==='home'?LIFE.wallet:LIFE.pet);p.coins+=n;if(w==='home')LIFE.wallet.todayEarn+=n;lifeLog(w,n,r);updateWalletHud();return true;}
function spend(w,n,r){var p=(w==='home'?LIFE.wallet:LIFE.pet);if(p.coins<n)return false;p.coins-=n;if(w==='home')LIFE.wallet.todaySpend+=n;lifeLog(w,-n,r);updateWalletHud();return true;}
function spendSmart(n,r){
 var need=n,h=0,p=0;
 if(LIFE.wallet.coins>0){h=Math.min(LIFE.wallet.coins,need);need-=h;}
 if(need>0&&LIFE.pet.coins>=need){p=need;need=0;}
 if(need>0)return false;
 if(h)spend('home',h,r);
 if(p)spend('pet',p,r+'（小金库补差）');
 return true;
}
function claimDaily(){
 var day=dayId();
 if(LIFE.wallet.lastClaimDay===day)return;
 LIFE.wallet.lastClaimDay=day;LIFE.wallet.todayEarn=0;LIFE.wallet.todaySpend=0;
 earn('home',10,'每日上线领取');
 showToast('💰','今日零花钱到账','+10 元已进家钱包',false);
 log('今日 10 元零花钱已到账','sys');
}
// 主人主动给大肥鱼零花钱：家钱包 → 小金库，两边各记一笔，日志留痕
function givePocket(n){
 n=Number(n);
 if(!(n>0))return false;
 if(LIFE.wallet.coins<n){showToast('👛','家钱包不够','你只有 ¥'+Math.floor(LIFE.wallet.coins)+' 了',false);return false;}
 spend('home',n,'给大肥鱼零花钱');
 earn('pet',n,'主人给的零花钱');
 showToast('🐷','零花钱给到了','大肥鱼小金库 +'+n+' 元',false);
 log('给了大肥鱼 '+n+' 元零花钱','sys');
 lifeSave();renderLife();return true;
}
function updateWalletHud(){
 var h=document.getElementById('walletHud');if(!h)return;
 h.innerHTML='钱包：<b>'+Math.floor(LIFE.wallet.coins)+'</b>'+
  '<span class="wh-sep"></span>零花钱：<b>'+Math.floor(LIFE.pet.coins)+'</b>';
}

// ---- 打工（你） ----
function lifeJobState(){var j=LIFE.job,day=dayId();if(j.lastDay!==day){j.count=0;j.lastDay=day;}return j;}
function startJob(id){
 var j=lifeJobState(),def=null;JOBS.forEach(function(x){if(x.id===id)def=x;});if(!def)return;
 if(j.active){showToast('⏳','正在打工','先把手上这份做完',false);return;}
 if(j.count>=3){showToast('📊','今天已满 3 次','明天再来吧',false);return;}
 var now=Date.now();
 if(now<j.cooldownUntil){showToast('😴','还在冷却','再休息 '+fmtDur(j.cooldownUntil-now),false);return;}
 j.active={id:id,n:def.n,start:now,end:now+def.h*LIFE_HOUR_MS,pay:def.pay};
 j.count++;
 showToast('💼','出门打工了',def.n+' · 约 '+fmtDur(def.h*LIFE_HOUR_MS)+'回来',false);
 log('你出门打工：'+def.n,'sys');lifeSave();renderLife();
}
function lifeTickJob(now){
 var j=LIFE.job;
 if(j.active&&now>=j.active.end){
  var a=j.active;j.active=null;j.cooldownUntil=now+2*LIFE_HOUR_MS;
  earn('home',a.pay,'打工·'+a.n);
  showToast('💰','打工结算',a.n+' +'+a.pay+' 元 · 休息 2 小时',false);
  log('打工收入 +'+a.pay+' 元（'+a.n+'）','sys');
  recordLife('今天的打工','去做了'+a.n+'，挣了 '+a.pay+' 元。','job',false,false);
  lifeSave();renderLife();
 }
}

// ---- 外出（大肥鱼） ----
var sellDraft={};
// 大肥鱼真正出门：立刻中断屋内正在做的动作（走去冰箱/开门/持续活动），人不在家就不该留动作残影
 function leaveHomeNow(){
 if(typeof cancelLoop==='function'&&loopState)cancelLoop(true);
 target=null;needChain=[];
 anim.actSeg=null;anim.actFrames=0;anim.actFurn=null;anim.actSrc='ai';anim.actDemand=false;
 // 立刻收起说话气泡/进度条/持续徽标，别留"还在屋里做事"的痕迹
 var pg=document.getElementById('prog');if(pg)pg.style.display='none';
 var badge=document.getElementById('loopBadge');if(badge)badge.classList.remove('on');
 var bub=document.getElementById('sayBubble');if(bub){bub.classList.remove('on');bub.style.visibility='hidden';}
 // 角色与影子立即隐藏；门扇强制回位（不靠逐帧收敛），屋里彻底没人
 if(typeof spr!=='undefined'&&spr)spr.visible=false;
 if(typeof sh!=='undefined'&&sh)sh.visible=false;
 if(typeof doorLeaves!=='undefined')doorLeaves.forEach(function(d){d.ang=0;if(d.pivot)d.pivot.rotation.y=0;});
 if(typeof updateDoors==='function')updateDoors();
}
function startOuting(id,sellItems){
 var o=LIFE.outing,def=null;PLACES.forEach(function(x){if(x.id===id)def=x;});if(!def)return;
 if(o.active){showToast('🎡','它已经出门了','等它回来',false);return;}
 var now=Date.now(),cost=0;
 if(def.sell){
  var carry={},total=0;
  for(var k in sellItems){var qty=Math.min(sellItems[k],LIFE.fridge[k]||0);if(qty>0){carry[k]=qty;total+=qty;LIFE.fridge[k]-=qty;}}
  if(!total){showToast('🧺','冰箱没菜可卖','先收获一些农作物',false);return;}
  o.active={id:id,n:def.n,start:now,end:now+def.h*LIFE_HOUR_MS,cost:0,sell:carry};
  showToast('🧺','托它去卖菜','带了 '+total+' 颗，卖多卖少看运气',false);
 }else{
  if(!def.free&&def.cost>0){
   if(LIFE.pet.coins>=def.cost){cost=def.cost;spend('pet',cost,def.n+' 门票');}
   else{showToast('🐷','小金库不够',def.n+' 要 '+def.cost+' 元，先攒攒',false);return;}
  }else if(LIFE.pet.coins>0&&Math.random()<0.35){
   cost=Math.min(LIFE.pet.coins,2+Math.floor(Math.random()*8));spend('pet',cost,def.n+' 零花');
  }
  o.active={id:id,n:def.n,start:now,end:now+def.h*LIFE_HOUR_MS,cost:cost};
  showToast('🎡','它出门了',def.n+' · 约 '+fmtDur(def.h*LIFE_HOUR_MS)+'回来',false);
 }
 leaveHomeNow();
 log('出门去了：'+def.n,'out');lifeSave();renderLife();renderOutingCard();
}
// 外出中：大肥鱼不在屋里。统一判定，供角色显隐/自主日程/日志分流使用。
function outingAway(){return !!(typeof LIFE!=='undefined'&&LIFE.outing&&LIFE.outing.active);}
// 外出场景卡：有插画(cafe/movie)显示大图，其他地点显示大 emoji；每秒刷倒计时与进度
var _ocLastId=null;
function renderOutingCard(){
  var card=document.getElementById('outingCard');if(!card)return;
  var a=(typeof LIFE!=='undefined'&&LIFE.outing)?LIFE.outing.active:null;
  if(!a){card.classList.remove('on');_ocLastId=null;return;}
  card.classList.add('on');
  if(_ocLastId!==a.id){
    _ocLastId=a.id;
    var vis=document.getElementById('ocVisual'),img=OUT_IMG[a.id];
    if(img)vis.innerHTML='<img class="oc-pic" src="'+img+'" alt="'+a.n+'">';
    else{
      var pl=null;PLACES.forEach(function(x){if(x.id===a.id)pl=x;});
      vis.innerHTML='<div class="oc-emoji">'+(pl?pl.ic:'🎡')+'</div>';
    }
    var nm=document.getElementById('ocName');if(nm)nm.textContent=a.n;
  }
  var pct=Math.max(0,Math.min(100,(Date.now()-a.start)/(a.end-a.start)*100));
  var bar=document.getElementById('ocBar');if(bar)bar.style.width=pct+'%';
  var sub=document.getElementById('ocSub');if(sub)sub.textContent='还剩约 '+fmtDur(Math.max(0,a.end-Date.now()))+' 回来';
}
function lifeTickOuting(now){
 var o=LIFE.outing;
 if(!o.active)return;
 if(now<o.active.end){
  // 外出期间：屋里没人，日志流改记[户外]事件，直到回来。约每 25 秒一条，用场景事件池。
  if(!o._outAt||now-o._outAt>25000){
   o._outAt=now;
   var d=null;PLACES.forEach(function(x){if(x.id===o.active.id)d=x;});
   var ev=d&&d.ev&&d.ev.length?d.ev[Math.floor(Math.random()*d.ev.length)]:'在外面玩';
   log(o.active.n+'：'+ev,'out');
  }
  return;
 }
 var a=o.active;o.active=null;
 var def=null;PLACES.forEach(function(x){if(x.id===a.id)def=x;});
 var mood=6+Math.floor(Math.random()*14),result;
 if(a.sell){
  var got=0,sold={},left={};
  for(var k in a.sell){
   var qty=a.sell[k],n=Math.max(0,Math.min(qty,Math.floor(qty*(0.5+Math.random()*0.5))));
   var c=CROPS[k];if(n>0){got+=n*c.price;sold[k]=n;}
   var back=qty-n;if(back>0){LIFE.fridge[k]=(LIFE.fridge[k]||0)+back;left[k]=back;}
  }
  if(got>0)earn('pet',got,'卖菜收入');
  result={n:a.n,kind:'sell',earn:got,sold:sold,left:left,mood:mood};
  showToast('🧺','卖菜回来了','收入 +'+got+' 元进小金库',false);
  recordLife('托它卖菜','带去的菜卖了 '+got+' 元，剩下的都带回来了。','outing',false,false);
 }else{
  var ev=def.ev[Math.floor(Math.random()*def.ev.length)];
  clampStat('mood',stats.mood+mood);clampStat('energy',stats.energy-(4+Math.floor(Math.random()*5)));updateStats();
  var trinket=0;if(Math.random()<0.4){trinket=2+Math.floor(Math.random()*6);earn('pet',trinket,'捡到小物件卖了');}
  result={n:a.n,kind:'play',ev:ev,cost:a.cost,mood:mood,trinket:trinket};
  showToast('🐟','它回来了',a.n+' · 心情 +'+mood,false);
  recordLife('它去了'+a.n,'「'+ev+'」','outing',false,false);
 }
 o.visits[a.id]=(o.visits[a.id]||0)+1;o.lastResult=result;o._outAt=0;
 pushEvent('🐟 外出归来',a.n+(result.earn?' · 卖菜 +'+result.earn+' 元':''),'sys');
 log('回到家了：'+a.n+(result.ev?' · '+result.ev:''),'out');
 lifeSave();renderLife();renderOutingCard();
}
function sellDraftAdj(k,d){var cur=sellDraft[k]||0,max=LIFE.fridge[k]||0;sellDraft[k]=Math.max(0,Math.min(max,cur+d));renderLife();}
function doSellOuting(){startOuting('market',sellDraft);sellDraft={};}

// ---- 种植（阳台 6 格） ----
function plantSeed(i,crop){
 if(LIFE.farm[i])return;
 var c=CROPS[crop];if(!c)return;
 if(!spendSmart(c.seed,'买'+c.n+'种子')){showToast('💰','钱不够','先去打工或领零花钱',false);return;}
 LIFE.farm[i]={crop:crop,g:0,waterAt:0,growAt:Date.now()};
 showToast('🌱','播种了',c.n+' · 约 '+fmtDur(c.h*LIFE_HOUR_MS)+'成熟',false);lifeSave();renderLife();
}
function plantSeedOnNext(k){for(var i=0;i<6;i++){if(!LIFE.farm[i]){plantSeed(i,k);return;}}showToast('🌱','没有空地','先收获一些',false);}
function waterPlot(i){var p=LIFE.farm[i];if(!p)return;p.waterAt=Date.now();showToast('💧','浇水了','浇过水的时段才生长',false);lifeSave();renderLife();}
function fertPlot(i){var p=LIFE.farm[i];if(!p)return;if(!spendSmart(6,'施肥')){showToast('💰','钱不够','',false);return;}p.g+=8*LIFE_HOUR_MS;showToast('🌿','施肥了','加速 8 小时',false);lifeSave();renderLife();}
function harvestPlot(i){
 var p=LIFE.farm[i];if(!p)return;
 var c=CROPS[p.crop];if(p.g<c.h*LIFE_HOUR_MS){showToast('🌱','还没熟','',false);return;}
 LIFE.fridge[p.crop]=(LIFE.fridge[p.crop]||0)+c.y;LIFE.farm[i]=null;
 showToast('🧺','收获了',c.n+' ×'+c.y+' 已放进冰箱',false);
 recordLife('收获','冰箱里多了 '+c.y+' 个'+c.n+'。','farm',false,false);
 lifeSave();renderLife();
}
// 收获第三去向：直接卖——按市场价全价卖进家钱包（稳、即时，对比托它卖菜的随机小金库）
function sellHarvestDirect(i){
 var p=LIFE.farm[i];if(!p)return;
 var c=CROPS[p.crop];if(!c)return;
 if(p.g<c.h*LIFE_HOUR_MS){showToast('🌱','还没熟','',false);return;}
 var money=c.y*c.price;
 LIFE.farm[i]=null;earn('home',money,'直接卖菜·'+c.n);
 showToast('💰','直接卖了',c.n+' ×'+c.y+' → +'+money+' 元进家钱包',false);
 recordLife('直接卖菜','把 '+c.y+' 个'+c.n+' 直接卖了，稳赚 '+money+' 元。','farm',false,false);
 lifeSave();renderLife();
}
// 种植生长：按绝对时间戳结算，关游戏/切后台期间也照真实时间走（与打工/外出一致）。
// 每格记 growAt=上次结算时刻；本次把 [growAt,now] 与「浇水后24h窗口」求交集，只累计有水的时段。
// 雨天全程有效。旧存档无 growAt 则从本次开始计时，不追补历史（合理）。
function lifeTickFarm(now){
 var rainy=(weather().k==='rain'||weather().k==='storm');
 for(var i=0;i<6;i++){
  var p=LIFE.farm[i];if(!p)continue;var c=CROPS[p.crop];if(!c)continue;
  var total=c.h*LIFE_HOUR_MS;
  var from=(typeof p.growAt==='number'&&p.growAt>0)?p.growAt:now;
  if(from>now)from=now;
  var add=0;
  if(p.g<total){
    if(rainy){add=now-from;}
    else if(p.waterAt>0){
      var wFrom=p.waterAt,wTo=p.waterAt+24*LIFE_HOUR_MS;
      var a=Math.max(from,wFrom),b=Math.min(now,wTo);
      if(b>a)add=b-a;
    }
  }
  if(add>0)p.g=Math.min(total,p.g+add);
  p.growAt=now;
 }
}

// ---- 厨房（冰箱 + 做菜 + 零食） ----
function canCook(r){for(var k in r.need){if((LIFE.fridge[k]||0)<r.need[k])return false;}return true;}
function cook(id){
 var r=null;RECIPES.forEach(function(x){if(x.id===id)r=x;});if(!r)return;
 if(!canCook(r)){showToast('🧊','食材不够','冰箱里缺原料',false);return;}
 for(var k in r.need)LIFE.fridge[k]-=r.need[k];
 for(var k in r.fx)clampStat(k,stats[k]+r.fx[k]);
 updateStats();showToast(r.ic,r.n+' 做好了','状态已补充',false);
 recordLife('做菜','自己做了'+r.n+'。','cook',false,false);
 COUNTERS.cook=(COUNTERS.cook||0)+1;lifeSave();renderLife();
}
function buySnack(){
 if(!spendSmart(SNACK.cost,'买零食')){showToast('💰','钱不够','',false);return;}
 clampStat('hunger',stats.hunger+SNACK.hunger);updateStats();
 showToast('🍪','买了零食','饱食 +'+SNACK.hunger+'（3 元有点亏）',false);lifeSave();renderLife();
}
// 大肥鱼点外卖：花它自己小金库的钱，换开心值 + 饥渴值（小金库核心用途之一）
var TAKEOUT=[{n:'一份外卖',ic:'🍱',cost:12},{n:'奶茶+小食',ic:'🥤',cost:16},{n:'想吃顿好的',ic:'🍜',cost:20}];
function orderTakeout(i){
 var t=TAKEOUT[i];if(!t)return;
 if(!spend('pet',t.cost,'点外卖·'+t.n)){showToast('🐷','小金库不够',t.n+' 要 '+t.cost+' 元',false);return;}
 var hu=18+Math.floor(Math.random()*10),th=14+Math.floor(Math.random()*8),mo=6+Math.floor(Math.random()*6);
 clampStat('hunger',stats.hunger+hu);clampStat('thirst',stats.thirst+th);clampStat('mood',stats.mood+mo);updateStats();
 showToast(t.ic,t.n,'饱食 +'+hu+' · 水分 +'+th+' · 心情 +'+mo,false);
 recordLife('点了外卖','饿了，用自己攒的钱点了'+t.n+'，吃得很满足。','cook',false,false);
 lifeSave();renderLife();
}

// ---- 仓库 / 家具库 ----
function buyFurnToWarehouse(id){
 // 统一走购买确认（防误触），confirmBuyOk 已扣钱，回调只入库不重复扣款
 if(typeof askBuyFurn==='function'){askBuyFurn(id,function(){addBoughtToWarehouse(id);});return;}
 if(!LIB_BY_ID[id])return;
 var pr=furnPrice(id);
 if(!spendSmart(pr,'买家具·'+id)){showToast('💰','钱不够','先去打工',false);return;}
 LIFE.warehouse.push({id:id,n:LIB_BY_ID[id].name,ic:(LIB_ICON[id]||'🪑'),price:pr});
 showToast('📦','放进仓库',LIB_BY_ID[id].name+' · −'+pr+' 元',false);lifeSave();renderLife();
}
function sellWarehouse(i){
 var f=LIFE.warehouse[i];if(!f)return;
 var back=Math.floor(f.price*2/3);LIFE.warehouse.splice(i,1);
 earn('home',back,'卖家具·'+f.n);
 showToast('💰','卖掉了',f.n+' +'+back+' 元（原价 ⅔）',false);lifeSave();renderLife();
 if(typeof renderLibWarehouse==='function')renderLibWarehouse();
}
// 从仓库取出选位：pendingWarehouseIdx 记住来源索引，落地成功才真正出库
function placeFromWarehouse(i){
 var f=LIFE.warehouse[i];if(!f)return;
 if(!LIB_BY_ID[f.id]){showToast('📦','无法摆放','这件家具暂无模型',false);return;}
 pendingWarehouseIdx=i;
 beginPlace(f.id);   // 进入鼠标选位：绿=可放，红=被占；Esc 取消则仍留在仓库
 showToast('📍','摆放「'+f.n+'」','移到屋里点绿格放下；Esc 取消（家具仍在仓库）',false);
}

// ---- 面板 ----
var LIFE_TABS=[['money','👛 钱包'],['job','💼 打工'],['outing','🎡 外出'],['farm','🌱 种植'],['kitchen','🧊 厨房'],['store','📦 仓库']];
var lifeTab='money';
function switchLifeTab(t){lifeTab=t;renderLife();}
function toggleLife(force){
 var v=document.getElementById('lifeView');if(!v)return;
 var on=(force===undefined)?!v.classList.contains('on'):!!force;
 v.classList.toggle('on',on);
 var b=document.getElementById('btnLife');if(b)b.classList.toggle('on',on);
 if(on){lifeJobState();updateWalletHud();renderLife();}
}
function renderLife(){
 var box=document.getElementById('lifeBody');if(!box)return;
 var tabs='<div class="lf-tabs">';
 LIFE_TABS.forEach(function(t){tabs+='<button class="lf-tab'+(lifeTab===t[0]?' on':'')+'" onclick="switchLifeTab(\''+t[0]+'\')">'+t[1]+'</button>';});
 tabs+='</div>';
 var fn={money:moneyView,job:jobView,outing:outingView,farm:farmView,kitchen:kitchenView,store:storeView}[lifeTab]||moneyView;
 box.innerHTML=tabs+'<div class="lf-content">'+fn()+'</div>';
}
function fxText(fx){var s='';for(var k in fx)s+=(k==='hunger'?'饱食':k==='thirst'?'水分':k==='mood'?'心情':k==='energy'?'精力':k)+' +'+fx[k]+' ';return s;}
function moneyView(){
 var w=LIFE.wallet,p=LIFE.pet;
 var h='<div class="lf-cards">';
 h+='<div class="lf-card"><div class="lf-ct">👛 家钱包（你的）</div><div class="lf-big">¥'+Math.floor(w.coins)+'</div><div class="lf-sub">今日收 +'+w.todayEarn+' · 支 −'+w.todaySpend+'</div></div>';
 h+='<div class="lf-card pet"><div class="lf-ct">🐷 小金库（大肥鱼的）</div><div class="lf-big">¥'+Math.floor(p.coins)+'</div><div class="lf-sub">攒钱目标：'+p.goal.n+' ¥'+p.goal.target+'</div></div>';
 h+='</div>';
 // 给零花钱：主人 wallet → 小金库
 h+='<div class="lf-sechead">💸 给大肥鱼零花钱</div>';
 h+='<div class="lf-note">你手头 <b>¥'+Math.floor(w.coins)+'</b>，匀一点给它自己玩（外出、点外卖都花这里）。转多少由你定：</div>';
 h+='<div class="lf-chips">';
 [1,5,10,20].forEach(function(n){h+='<button class="lf-chip" onclick="givePocket('+n+')"'+(w.coins<n?' disabled style="opacity:.4;cursor:not-allowed"':' style="cursor:pointer"')+'>给 ¥'+n+'</button>';});
 h+='</div>';
 h+='<div class="lf-note">每天上线自动领 10 元进家钱包。买食材、零食、种子、家具、装修统一先从家钱包扣，不够才动小金库。小金库是它自己玩的钱：外出、点外卖、卖菜收入都记这里。</div>';
 h+='<div class="lf-sechead">家钱包账本</div><div class="lf-ledger">';
 if(!w.ledger.length)h+='<div class="lf-empty">还没有收支记录</div>';
 w.ledger.slice(0,12).forEach(function(e){h+='<div class="lf-row"><span>'+new Date(e.t).toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit'})+'</span><span>'+e.r+'</span><b class="'+(e.n>=0?'pos':'neg')+'">'+(e.n>=0?'+':'')+e.n+'</b></div>';});
 h+='</div><div class="lf-sechead">小金库账本</div><div class="lf-ledger">';
 if(!p.ledger.length)h+='<div class="lf-empty">还没有收支记录</div>';
 p.ledger.slice(0,12).forEach(function(e){h+='<div class="lf-row"><span>'+new Date(e.t).toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit'})+'</span><span>'+e.r+'</span><b class="'+(e.n>=0?'pos':'neg')+'">'+(e.n>=0?'+':'')+e.n+'</b></div>';});
 h+='</div>';return h;
}
function jobView(){
 var j=lifeJobState(),now=Date.now();
 var h='<div class="lf-note">每天最多 <b>3 次</b> · 每次结束休息 <b>2 小时</b> · 时长按真实小时算，关游戏也在走 · 你打工时大肥鱼照常在家生活</div>';
 if(j.active){
  var pct=Math.min(100,(now-j.active.start)/(j.active.end-j.active.start)*100);
  h+='<div class="lf-progress"><div class="lf-pt">💼 正在打工：'+j.active.n+' · 预计 +'+j.active.pay+' 元</div><div class="lf-bar"><i style="width:'+pct+'%"></i></div><div class="lf-sub">还剩约 '+fmtDur(j.active.end-now)+'</div></div>';
 }else if(now<j.cooldownUntil){h+='<div class="lf-note cool">😴 冷却中 · 还需约 '+fmtDur(j.cooldownUntil-now)+'</div>';}
 h+='<div class="lf-grid">';
 var dis=!!j.active||j.count>=3||now<j.cooldownUntil;
 JOBS.forEach(function(d){h+='<button class="lf-item" '+(dis?'disabled':'')+' onclick="startJob(\''+d.id+'\')"><div class="lf-ic">'+d.ic+'</div><div class="lf-nm">'+d.n+'</div><div class="lf-meta">'+d.h+'h · ¥'+d.pay+'</div></button>';});
 h+='</div><div class="lf-note">今日已打 <b>'+j.count+'/3</b> 次</div>';return h;
}
function outingView(){
 var o=LIFE.outing,now=Date.now();
 var h='<div class="lf-note">绝大多数场景 <b>0 元起步</b>，没钱也能出门；有零花钱时它可能随机花一点。只有看电影/游乐园要门票。花钱从<b>小金库</b>扣，不动家钱包。</div>';
 if(o.active){
  var pct=Math.min(100,(now-o.active.start)/(o.active.end-o.active.start)*100);
  h+='<div class="lf-progress"><div class="lf-pt">🎡 大肥鱼正在外面：'+o.active.n+'</div><div class="lf-bar"><i style="width:'+pct+'%"></i></div><div class="lf-sub">还剩约 '+fmtDur(o.active.end-now)+'回来</div></div>';
 }
 if(o.lastResult){var r=o.lastResult;h+='<div class="lf-note result">🐟 上次回来：'+r.n+' · '+(r.kind==='sell'?('卖菜 +'+r.earn+' 元'):('心情 +'+r.mood+(r.ev?' · '+r.ev:'')))+'</div>';}
 h+='<div class="lf-grid places">';
 PLACES.forEach(function(d){
  var cost=d.sell?'赚钱':(d.free?'0元起':('¥'+d.cost));
  h+='<button class="lf-item '+(d.sell?'money':'')+'" onclick="'+(d.sell?'document.getElementById(\'sellBox\').scrollIntoView({behavior:\'smooth\',block:\'center\'})':'startOuting(\''+d.id+'\')')+'" '+((!d.sell&&o.active)?'disabled':'')+'><div class="lf-ic">'+d.ic+'</div><div class="lf-nm">'+d.n+'</div><div class="lf-meta">'+(d.h+'h · ')+cost+'</div></button>';
 });
 h+='</div>';
 h+='<div id="sellBox"><div class="lf-sechead">🧺 委托大肥鱼卖菜（从冰箱取）</div>';
 var any=false;
 for(var k in CROPS){var q=LIFE.fridge[k]||0;if(q>0){any=true;h+='<div class="lf-row"><span>'+CROPS[k].ic+' '+CROPS[k].n+'（有 '+q+'）</span><span><button class="lf-mini-btn" onclick="sellDraftAdj(\''+k+'\',-1)">−</button> <b>'+(sellDraft[k]||0)+'</b> <button class="lf-mini-btn" onclick="sellDraftAdj(\''+k+'\',1)">＋</button></span></div>';}}
 if(!any)h+='<div class="lf-empty">冰箱空空的，先收获一些作物</div>';
 else h+='<div class="lf-note">带去后它会随机卖出一部分，钱全进它的小金库，没卖掉的带回来。</div><button class="lf-primary" onclick="doSellOuting()">让它带去卖</button>';
 h+='</div>';return h;
}
function farmView(){
 var h='<div class="lf-note">阳台 6 格 · 浇过水的时段才生长（雨天自动浇）· 漏浇暂停不枯死 · 24h=1 天 · 各作物按真实小时成熟</div><div class="lf-plotgrid">';
 var rainy=(weather().k==='rain'||weather().k==='storm');
 for(var i=0;i<6;i++){
  var p=LIFE.farm[i];
  if(!p){h+='<div class="lf-plot empty"><div class="lf-pic">＋</div><div class="lf-pl">空地</div></div>';}
  else{
   var c=CROPS[p.crop],total=c.h*LIFE_HOUR_MS,pct=Math.min(100,p.g/total*100);
   var st=pct>=100?'成熟':(pct>=75?'生长中':(pct>=30?'发芽':'种子'));
   var wet=rainy||(p.waterAt>0&&Date.now()-p.waterAt<24*LIFE_HOUR_MS);
   var eta=pct>=100?'可以收获了':(wet?('约 '+fmtDur(total-p.g)+' 成熟'):'缺水 · 暂停生长');
   h+='<div class="lf-plot'+(wet?'':' dry')+'"><div class="lf-pic">'+c.ic+'</div><div class="lf-pl">'+c.n+' · '+st+'</div>'+
    '<div class="lf-eta">'+eta+'</div>'+
    '<div class="lf-mini"><i style="width:'+pct+'%"></i></div>'+
    '<div class="lf-btns"><button onclick="waterPlot('+i+')" title="浇水">💧</button><button onclick="fertPlot('+i+')" title="施肥 6 元">🌿</button><button class="ok" onclick="harvestPlot('+i+')" title="收获进冰箱">🧺</button>'+
    (pct>=100?'<button class="sell" onclick="sellHarvestDirect('+i+')" title="直接卖 +'+(c.y*c.price)+' 元（家钱包）">💰</button>':'')+'</div></div>';
  }
 }
 h+='</div><div class="lf-sechead">播种（买种子 → 自动放第一块空地）</div><div class="lf-grid seeds">';
 for(var k in CROPS){var c=CROPS[k];h+='<button class="lf-item" onclick="plantSeedOnNext(\''+k+'\')"><div class="lf-ic">'+c.ic+'</div><div class="lf-nm">'+c.n+'</div><div class="lf-meta">¥'+c.seed+' · '+c.h+'h</div></button>';}
 h+='</div>';return h;
}
function kitchenView(){
 var h='<div class="lf-sechead">🧊 冰箱库存</div><div class="lf-chips">';
 var any=false;for(var k in CROPS){var q=LIFE.fridge[k]||0;if(q>0){any=true;h+='<span class="lf-chip">'+CROPS[k].ic+' '+CROPS[k].n+' ×'+q+'</span>';}}
 if(!any)h+='<span class="lf-empty">冰箱空空的，先收获作物</span>';h+='</div>';
 h+='<div class="lf-note">做菜<b>必须有对应食材</b>，缺料就做不了。玉米汁/草莓汁是<b>自己榨的饮品</b>（绿色），大幅解渴；没食材时只能花 3 元买零食兜底。</div>';
 h+='<div class="lf-grid recipes">';
 RECIPES.forEach(function(r){
  var ok=canCook(r),need='';for(var k in r.need)need+=CROPS[k].ic+r.need[k]+' ';
  h+='<button class="lf-item '+(r.type==='drink'?'drink':'')+(ok?'':' lack')+'" '+(ok?'':'disabled')+' onclick="cook(\''+r.id+'\')"><div class="lf-ic">'+r.ic+'</div><div class="lf-nm">'+r.n+'</div><div class="lf-meta">'+need+'</div><div class="lf-fx">'+fxText(r.fx)+'</div></button>';
 });
 h+='</div><div class="lf-note">🍪 没菜也能 <button class="lf-mini-btn" onclick="buySnack()">家钱包花 3 元买零食（饱食 +12）</button></div>';
 h+='<div class="lf-sechead">🛵 大肥鱼点外卖（花它自己的小金库 · 换开心值 + 饥渴值）</div><div class="lf-note">它饿了懒得等做饭，就会自己花小金库的钱点一顿。当前小金库 <b>¥'+Math.floor(LIFE.pet.coins)+'</b>。</div><div class="lf-chips">';
 TAKEOUT.forEach(function(t,i){h+='<button class="lf-chip" onclick="orderTakeout('+i+')" '+(LIFE.pet.coins<t.cost?'disabled style="opacity:.4;cursor:not-allowed"':'style="cursor:pointer"')+'>'+t.ic+' '+t.n+' ¥'+t.cost+'</button>';});
 h+='</div>';return h;
}
function storeView(){
 var h='<div class="lf-note">买家具 → 存进仓库或直接摆放；仓库里的家具可免费取出摆放，或卖掉回血 <b>原价 ⅔</b>（恒亏 ⅓，防刷钱）。</div>';
 h+='<div class="lf-sechead">🛍 家具库（点一下买进仓库）</div><div class="lf-grid shop">';
 var ids=Object.keys(LIB_BY_ID);
 ids.forEach(function(id){var d=LIB_BY_ID[id];h+='<button class="lf-item" onclick="buyFurnToWarehouse(\''+id+'\')"><div class="lf-ic">'+(LIB_ICON[id]||'🪑')+'</div><div class="lf-nm">'+d.name+'</div><div class="lf-meta">¥'+furnPrice(id)+'</div></button>';});
 h+='</div><div class="lf-sechead">📦 仓库（'+LIFE.warehouse.length+' 件）</div>';
 if(!LIFE.warehouse.length)h+='<div class="lf-empty">仓库是空的</div>';
 LIFE.warehouse.forEach(function(f,i){
  h+='<div class="lf-row"><span>'+f.ic+' '+f.n+' <span class="lf-dim">（买价 ¥'+f.price+'）</span></span><span><button class="lf-mini-btn" onclick="placeFromWarehouse('+i+')">取出摆放</button> <button class="lf-mini-btn sell" onclick="sellWarehouse('+i+')">卖 +¥'+Math.floor(f.price*2/3)+'</button></span></div>';
 });
 return h;
}

var lifeTickAcc=0;
function lifeTick(sec){
 var now=Date.now();
 try{if(typeof claimDaily==='function')claimDaily();}catch(e){}  // 上线/跨零点自动领每日10元（幂等）
 lifeTickJob(now);lifeTickOuting(now);lifeTickFarm(now);renderOutingCard();
 lifeTickAcc+=sec;
 if(lifeTickAcc>=5){lifeTickAcc=0;var v=document.getElementById('lifeView');if(v&&v.classList.contains('on'))renderLife();}
}

function loop(){
  var now=performance.now();
  tickCamAim();
  var wasdMoved=tickWASD();                       // WASD 平移（动作中仍可用）
  if(followChar&&!camAim&&!editing&&!wasdMoved){  // 跟随人物：镜头平滑追上小人
    camTarget.x+=(spr.position.x-camTarget.x)*0.10;
    camTarget.z+=(spr.position.z-camTarget.z)*0.10;
    updateCam();
  }
  updateFadeWalls();   // UI3：视角前方的墙半透明
  if(typeof updateDoors==='function')updateDoors();   // 门：人物靠近自动开合
  tickDaylight();
  animTick(!!target);
  moveStep();
  // 五状态按真实时间缓慢流失（每秒 DECAY 点）；切后台单帧最多补算 0.5 秒，避免一次性掉光
  var dt=Math.min(now-(lastDecayT||now),500);lastDecayT=now;decayAcc+=dt;
  if(decayAcc>=1000){
    var sec=decayAcc/1000;decayAcc=0;
    Object.keys(DECAY).forEach(function(k){stats[k]=Math.max(FLOOR[k],stats[k]-DECAY[k]*sec);});
    // 深夜睡眠时段精力缓慢自然恢复（角色在床/沙发时更明显），不做"越睡越累"
    var ph=phaseIndex();
    if((ph===5||ph===6)&&(!target||!target.f))stats.energy=Math.min(100,stats.energy+0.05*sec);
    if(stats.hygiene<WARN)stats.mood=Math.max(FLOOR.mood,stats.mood-DECAY.mood*sec);
    updateStats();
    updateClock();
    if(typeof loopTick==='function')loopTick(sec);
    if(typeof ambientTick==='function')ambientTick(sec);
    if(typeof weatherTick==='function')weatherTick(sec);
    if(typeof deriveMood==='function'){deriveMood();updateCompanionUI();}
    if(typeof bridgeTick==='function')bridgeTick();
    if(typeof lifeTick==='function')lifeTick(sec);
  }
  // 编辑态：屋内角色隐藏，待机动作画到右下角小窗（用 idle 段持续站立）
  if(editing){
    if(sheetReady){var idleFrame=segFrame('idle_breath',now,220);
      var ic=idleFrame%SHEET_COLS,ir=Math.floor(idleFrame/SHEET_COLS);
      buddyCtx.clearRect(0,0,FW,FH);buddyCtx.drawImage(sheetImg,ic*FW,ir*FH,FW,FH,0,0,FW,FH);}
  }
  // 人物/影子随所在楼层显隐：所在层高于视角层就隐藏（与二楼家具、UPPER 同一规则）。
  // 否则一楼视角下二楼地板已隐藏，人物 plane 会穿透浮在一楼画面上，像贴在界面最上层。
  var vfC=(typeof building!=='undefined'&&building)?bmFloor:viewFloor;
  // 大肥鱼外出游玩期间不在家：屋内角色与影子一起隐藏，回家后恢复
  var charHidden=editing||outingAway()||((typeof curFloor!=='undefined'?curFloor:0)>vfC);
  if(charHidden){spr.visible=false;sh.visible=false;}
  else if(!spr.visible){spr.visible=true;sh.visible=true;}
  drawPet(currentFrame(!!target));
  // Plane 面向相机（billboard 效果），保持竖直不倾斜
  spr.quaternion.copy(camera.quaternion);
  // 坐/躺家具上做动作：不再把人物强制置顶（否则前景墙的半透明虚掩盖不到人，看起来像浮在二楼）。
  // 改为让坐卧家具自身半透明、人物保持正常深度测试：家具不挡人，同时前景墙照常虚掩人物。
  var sitFurn=(anim.actSeg&&isOnFurn(anim.actFurn))?anim.actFurn:null;
  if(sitFurn!==sitGhostFurn){
    if(sitGhostFurn)setFurnGhost(sitGhostFurn,false);
    if(sitFurn)setFurnGhost(sitFurn,true);
    sitGhostFurn=sitFurn;
  }
  if(spr.material.depthTest!==true){spr.material.depthTest=true;spr.renderOrder=0;spr.material.needsUpdate=true;}
  // 进度条跟随角色头顶（仅单次动作）；编辑态 / 持续活动一律隐藏
  var pg=document.getElementById('prog');
  var curLoop=loopState&&loopState.f===anim.actFurn&&CONT_SEGS[anim.actSeg];
  if(editing||curLoop||charHidden){pg.style.display='none';}
  else if(anim.actSeg){
    pg.style.display='block';
    var v=spr.position.clone();v.y+=CHAR_H/2+0.08;v.project(camera);
    pg.style.left=((v.x+1)/2*W)+'px';pg.style.top=((-v.y+1)/2*H)+'px';
  }
  // AI 说话气泡跟随人物头顶（与进度条同源投影，toggle/on 由 showBubble 控制）
  var bub=document.getElementById('sayBubble');
  if(bub){
    if(charHidden){bub.style.visibility='hidden';}   // 人物被楼层隐藏时气泡也别浮着
    else{
      bub.style.visibility='';
      if(bub.classList.contains('on')){
        var vb=spr.position.clone();vb.y+=CHAR_H/2+0.62;vb.project(camera);
        bub.style.left=((vb.x+1)/2*W)+'px';bub.style.top=((-vb.y+1)/2*H)+'px';
      }
    }
  }
  if(typeof updateSelMark==='function')updateSelMark();   // 内部按 editing 自动显示/清理
  if(typeof tickFloorCam==='function')tickFloorCam();
  if(typeof tickUpperFade==='function')tickUpperFade();
  if(typeof tickFurnFloorVisible==='function')tickFurnFloorVisible();
  // 阴影按需更新：门扇插值中 / 镜头在转 / 场景变更标记时才重算阴影贴图，静止帧直接复用
  // 门扇：只在真正开合动画中才重算阴影（关闭静止的门不再每帧重算）
  if(typeof doorAnimating!=='undefined'&&doorAnimating)markShadowDirty();
  // 镜头位置/朝向变化（旋转/缩放/跟随/楼层缓动）时重算阴影，避免投影错位
  var _cp=camera.position,_cq=camera.quaternion;
  if(!loop._lastCP||Math.abs(_cp.x-loop._lastCP.x)+Math.abs(_cp.y-loop._lastCP.y)+Math.abs(_cp.z-loop._lastCP.z)>0.02||
     !loop._lastCQ||Math.abs(_cq.x-loop._lastCQ.x)+Math.abs(_cq.y-loop._lastCQ.y)+Math.abs(_cq.z-loop._lastCQ.z)+Math.abs(_cq.w-loop._lastCQ.w)>0.002){
    markShadowDirty();loop._lastCP={x:_cp.x,y:_cp.y,z:_cp.z};loop._lastCQ={x:_cq.x,y:_cq.y,z:_cq.z,w:_cq.w};
  }
  renderer.shadowMap.autoUpdate=false;
  renderer.shadowMap.needsUpdate=shadowDirty;
  if(shadowDirty)shadowDirty=false;
  renderer.render(scene,camera);
  // 弱机自适应：开局 4 秒采样帧率，若低于 24fps 且当前像素比>1，自动降一档保流畅。
  // 只在玩家未手动改过画质(qual===1)时评估，只降一次，不写入偏好、下次启动重新评估。
  if(!_autoQualityDone&&PREFS.qual===1&&renderer.getPixelRatio()>1){
    frameCount++;
    var _aq=now-t0;
    if(_aq>=4000){
      var _fps=frameCount/(_aq/1000);
      if(_fps<24){try{renderer.setPixelRatio(1);renderer.setSize(W,H);markShadowDirty();}catch(e){}
        if(typeof showToast==='function')showToast('⚡','已自动降低画质','检测到设备帧率偏低，已切到流畅档',false);}
      _autoQualityDone=true;
    }
  }
  requestAnimationFrame(loop);
}
// 启动自动读档：恢复上次保存的家具布局与进度（静默，无存档则跳过）
try{if(!loadGame(false))applyModelSizes();}catch(e){try{applyModelSizes();}catch(e2){}}
// 陪伴系统初始化：时间/心情/UI；AI 桥接若存在则读 persona.json 覆盖性格
try{timeMode=(timeMode==='realtime')?'realtime':timeMode;deriveMood();updateCompanionUI();updateClock();renderAch();}catch(e){}
try{
  if(bridgeReady()&&window.aiBridge.readPersona){
    var pj=window.aiBridge.readPersona();
    if(pj){importPersona(pj.persona||pj,pj.name);if(typeof pj.memoryMode==='string')memMode=pj.memoryMode==='ai'?'ai':'local';}
  }
}catch(e){}
// 桌面版：恢复设置偏好 + 显示开始菜单（进入后再启动自主行为）；浏览器版自动跳过
try{setQuality(PREFS.qual);setUiScale(PREFS.uiScale);}catch(e){}
initStartScreen();
if(window.aiBridge&&window.aiBridge.openMinigames){
  var minigameButton=document.getElementById('btnMinigames');
  minigameButton.hidden=false;
  minigameButton.onclick=function(){
    var avatar=document.createElement('canvas');avatar.width=avatar.height=160;
    var frame=ACT_SEG.idle_breath[0];
    if(sheetReady)avatar.getContext('2d').drawImage(sheetImg,frame%SHEET_COLS*FW,
      Math.floor(frame/SHEET_COLS)*FH,FW,FH,0,0,160,160);
    window.aiBridge.openMinigames(sheetReady?avatar.toDataURL('image/png'):null);
  };
  if(window.aiBridge.watchMinigames){
    var watchStart=setInterval(function(){
      if(sheetReady){clearInterval(watchStart);minigameButton.click();}
    },120);
  }
}
loop();
</script></body></html>'''

HTML = (HTML.replace('__THREE__', THREE).replace('__GLTF__', GLTF)
        .replace('__SHEET__', SHEET_B64).replace('__FURN__', furn_json)
        .replace('__GLBS__', glb_json).replace('__LIB__', lib_json)
        .replace('__BASELIB__', base_lib_json)
        .replace('__OUTIMG__', json.dumps(OUT_IMG, ensure_ascii=False)))
outputs = {args.output / 'room_full_layout.html': HTML}
if args.prepare_desktop:
    modeler_html = make_modeler(HTML)
    desktop = args.output / 'yijianwu-desktop'
    outputs.update({
        desktop / 'game' / 'index.html': HTML,
        args.output / 'modeler.html': modeler_html,
        desktop / 'modeler-app' / 'game' / 'index.html': modeler_html,
    })

for output, contents in outputs.items():
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(contents, encoding='utf-8')
    print('written', output.resolve())
