/* 情景再现视频：按"视频文件标题"中的关键词匹配城市节点。
   视频本体放在本地视频目录（serve.py 中 VIDEO_DIR，默认 /Users/lijunyan/Documents/长征/assets/videos），
   页面启动时请求 /videos/index.json 取文件列表，再用下表把标题关键词映射到节点名。
   新增视频：放进目录即可；若标题里出现下表任一关键词，就会自动挂到对应城市。 */
const VIDEO_KEYWORDS = [
  { kw: ['会师', '吴起', '会宁', '三大主力'],                        nodes: ['吴起镇', '懋功（小金）'] },
  { kw: ['松潘草地', '草地', '沼泽', '泥'],       nodes: ['松潘草地', '毛儿盖', '巴西'] },
  { kw: ['夹金', '雪山'],                                nodes: ['夹金山', '懋功（小金）'] },
  { kw: ['泸定', '铁索', '22名勇士', '二十二勇士', '勇攀'], nodes: ['泸定桥'] },
  { kw: ['于都', '夜渡'],                        nodes: ['于都', '瑞金'] },
  { kw: ['四渡赤水', '赤水'],                    nodes: ['土城', '二郎滩', '茅台渡口', '威信·扎西', '娄山关'] },
  { kw: ['湘江'],                                nodes: ['全州·湘江'] },
  { kw: ['遵义'],                                nodes: ['遵义'] },
  { kw: ['大渡河', '安顺场'],                    nodes: ['安顺场'] },
  { kw: ['金沙江', '皎平渡'],                    nodes: ['皎平渡'] },
  { kw: ['腊子口'],                              nodes: ['腊子口'] },
  { kw: ['吴起'],                                nodes: ['吴起镇'] }
];
/* 把文件名整理成可读标题："01_第一视角体验长征_1936年10月，…mp4" → "第一视角体验长征 · 1936年10月，…" */
function videoTitle(file) {
  return String(file).normalize('NFC').replace(/\.[^.]+$/, '').replace(/^\d+[_\-\s]*/, '').replace(/_/g, ' · ');
}
/* 节点名 → 视频列表（按关键词命中数排序） */
function videosForNode(name, files) {
  const out = [];
  (files || []).forEach(function (f) {
    const t = videoTitle(f);
    if (name === '二郎滩' && t.startsWith('老蒋40万大军')) return;
    // 会宁三大主力会师不是达维桥会师；仅排除该片在达维桥的入口。
    if (name === '懋功（小金）' && t === '第一视角体验长征 · 1936年10月，红军三大主力先后在甘肃会宁和') return;
    let score = 0;
    VIDEO_KEYWORDS.forEach(function (g) {
      if (g.nodes.indexOf(name) < 0) return;
      g.kw.forEach(function (k) { if (t.indexOf(k) >= 0) score += k.length; });
    });
    if (score) out.push({ file: f, title: t, score: score });
  });
  return out.sort(function (a, b) { return b.score - a.score; });
}
