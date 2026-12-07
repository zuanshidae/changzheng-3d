#!/usr/bin/env python3
from pathlib import Path
import sys
p = Path(sys.argv[1] if len(sys.argv) > 1 else 'src/app.js')
t = p.read_text(encoding='utf-8')
if '切章即自动打开部署/视频面板' in t and 'gOpenPanel' not in t:
    print('already patched')
    raise SystemExit(0)

old1 = '''function selectNode(nd, opts) {
  opts = opts || {};
  state.selected = nd;
  buildCitySandtable(nd);         // 该城军事沙盘：部署位置 + 进军方向
  /* 引导模式默认只出章节卡，避免与城市面板叠两段相同史实；需用户点「查看此地部署/视频」 */
  if (opts.forcePanel) {
    renderPanel(nd);
  } else if (state.mode === 'guided' && !opts.openPanel) {
    panel.classList.remove('open');
  } else {
    renderPanel(nd);
  }
  /* 点击城市：镜头缩放至屏幕 1 厘米 ≈ 实地 18 公里，显示周边城市、主要山川河流 */
  const dist = focusDistFor(nd.lat);
  flyTo(viewCenterFor(nd.pos3, dist), dist, opts.elev || 52, opts.dur || 1400);
  if (nd.dateT > state.t) updateTime(nd.dateT + 43200000);
}'''
new1 = '''function selectNode(nd, opts) {
  opts = opts || {};
  state.selected = nd;
  buildCitySandtable(nd);         // 该城军事沙盘：部署位置 + 进军方向
  /* 切换/点选城市即自动显示作战部署与视频（无需再点「查看此地部署/视频」） */
  if (opts.skipPanel) {
    panel.classList.remove('open');
  } else {
    renderPanel(nd);
  }
  /* 点击城市：镜头缩放至屏幕 1 厘米 ≈ 实地 18 公里，显示周边城市、主要山川河流 */
  const dist = focusDistFor(nd.lat);
  flyTo(viewCenterFor(nd.pos3, dist), dist, opts.elev || 52, opts.dur || 1400);
  if (nd.dateT > state.t) updateTime(nd.dateT + 43200000);
}'''
if old1 not in t:
    raise SystemExit('selectNode block missing')
t = t.replace(old1, new1, 1)

old2 = '''  selectNode(nd, { elev: 50, dur: 1600 }); /* 引导下默认不强制打开城市面板 */
  const hasPrev = i > 0, hasNext = i < CHAPTERS.length - 1;
  let html = '<div class="g-progress"><span>第 ' + (i + 1) + ' / ' + CHAPTERS.length + ' 章</span><span class="g-place">' + esc(nd.name) + ' · ' + esc(fmtDate(nd.dateT)) + '</span></div>';
  html += '<div class="g-title">' + esc(ch.title) + '</div>';
  html += '<div class="g-text">' + esc(ch.text) + '</div>';
  html += '<div class="g-actions">';
  html += '<div class="g-nav">';
  html += '<button type="button" class="btn" id="gPrev" ' + (hasPrev ? '' : 'disabled') + ' aria-label="上一章">← 上一章</button>';
  html += '<button type="button" class="btn primary" id="gNext" ' + (hasNext ? '' : 'disabled') + ' aria-label="下一章">' + (hasNext ? '下一章 →' : '已是末章') + '</button>';
  html += '</div>';
  html += '<button type="button" class="btn" id="gOpenPanel">查看此地部署/视频</button>';
  html += '</div>';
  html += '<button id="gExit" class="g-close" title="退出章节" aria-label="退出章节课件">✕</button>';
  guideCard.innerHTML = html;
  guideCard.classList.remove('hide');
  expandDrawer();
  $('gExit').addEventListener('click', showGuideExitConfirm);
  if (hasPrev) $('gPrev').addEventListener('click', function () { enterChapter(i - 1); });
  if (hasNext) $('gNext').addEventListener('click', function () { enterChapter(i + 1); });
  $('gOpenPanel').addEventListener('click', function () {
    if (state.selected) renderPanel(state.selected);
  });'''
new2 = '''  selectNode(nd, { elev: 50, dur: 1600 }); /* 切章即自动打开部署/视频面板 */
  const hasPrev = i > 0, hasNext = i < CHAPTERS.length - 1;
  let html = '<div class="g-progress"><span>第 ' + (i + 1) + ' / ' + CHAPTERS.length + ' 章</span><span class="g-place">' + esc(nd.name) + ' · ' + esc(fmtDate(nd.dateT)) + '</span></div>';
  html += '<div class="g-title">' + esc(ch.title) + '</div>';
  html += '<div class="g-text">' + esc(ch.text) + '</div>';
  html += '<div class="g-actions">';
  html += '<div class="g-nav">';
  html += '<button type="button" class="btn" id="gPrev" ' + (hasPrev ? '' : 'disabled') + ' aria-label="上一章">← 上一章</button>';
  html += '<button type="button" class="btn primary" id="gNext" ' + (hasNext ? '' : 'disabled') + ' aria-label="下一章">' + (hasNext ? '下一章 →' : '已是末章') + '</button>';
  html += '</div>';
  html += '</div>';
  html += '<button id="gExit" class="g-close" title="退出章节" aria-label="退出章节课件">✕</button>';
  guideCard.innerHTML = html;
  guideCard.classList.remove('hide');
  expandDrawer();
  $('gExit').addEventListener('click', showGuideExitConfirm);
  if (hasPrev) $('gPrev').addEventListener('click', function () { enterChapter(i - 1); });
  if (hasNext) $('gNext').addEventListener('click', function () { enterChapter(i + 1); });'''
if old2 not in t:
    raise SystemExit('enterChapter block missing')
t = t.replace(old2, new2, 1)

old3 = "    if (state.mode === 'guided') selectNode(nd, { openPanel: false });\n    else selectNode(nd, { forcePanel: true });"
new3 = "    selectNode(nd, { forcePanel: true }); /* 自由/引导均自动显示部署与视频 */"
if old3 not in t:
    raise SystemExit('pick click block missing')
t = t.replace(old3, new3, 1)

p.write_text(t, encoding='utf-8')
assert 'gOpenPanel' not in t
print('patched', p, 'ok')
