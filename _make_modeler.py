# -*- coding: utf-8 -*-
"""从游戏 HTML 生成独立建模调试台 HTML：复制主 HTML + 注入建模台覆盖脚本"""
from pathlib import Path

BASE = Path(__file__).resolve().parent


def make_modeler(html):
    js = (BASE / '_modeler_inject.js').read_text(encoding='utf-8')
    block = '\n<script>\n' + js + '\n</script>\n'
    # 注入到 </body> 前（原脚本执行完之后）
    idx = html.rfind('</body>')
    if idx < 0:
        raise SystemExit('no </body> found')
    page = html[:idx] + block + html[idx:]
    return page.replace('<head>', '<head><script>window.oneRoomModeler = true;</script>', 1)


if __name__ == '__main__':
    html = make_modeler((BASE / 'room_full_layout.html').read_text(encoding='utf-8'))
    (BASE / 'modeler.html').write_text(html, encoding='utf-8')
    print('modeler.html written, size=%d KB' % (len(html) // 1024))
