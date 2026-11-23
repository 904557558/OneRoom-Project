# -*- coding: utf-8 -*-
"""从游戏 HTML 生成独立建模调试台 HTML：复制主 HTML + 注入建模台覆盖脚本"""
import io, os

BASE = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(BASE, 'room_full_layout.html')
inj = os.path.join(BASE, '_modeler_inject.js')
out = os.path.join(BASE, 'modeler.html')

html = io.open(src, encoding='utf-8').read()
js = io.open(inj, encoding='utf-8').read()

block = '\n<script>\n' + js + '\n</script>\n'
# 注入到 </body> 前（原脚本执行完之后）
idx = html.rfind('</body>')
if idx < 0:
    raise SystemExit('no </body> found')
html = html[:idx] + block + html[idx:]

io.open(out, 'w', encoding='utf-8').write(html)
print('modeler.html written, size=%d KB' % (len(html) // 1024))
