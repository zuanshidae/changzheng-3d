#!/usr/bin/env python3
from pathlib import Path
import sys
p = Path(sys.argv[1] if len(sys.argv)>1 else 'src/app.js')
t = p.read_text(encoding='utf-8')
if 'arrowWidth(rs.div) * 0.55' in t and "sp.userData.kind !== 'fort'" in t:
    print('already patched')
    raise SystemExit(0)

def must_replace(old, new, label):
    global t
    if old not in t:
        raise SystemExit('missing: '+label)
    t = t.replace(old, new, 1)

must_replace('''function labelOffsetCandidates(i) {
  /* 候选更多：密集战役（湘江、泸定等）也能轮换到空位 */
  const base = [
    [0, 0], [28, -10], [-28, -10], [42, 4], [-42, 4],
    [18, -24], [-18, -24], [0, -32], [55, -14], [-55, -14],
    [36, -28], [-36, -28], [0, 18], [48, 16], [-48, 16]
  ];
  const rot = ((i % base.length) + base.length) % base.length;
  return base.slice(rot).concat(base.slice(0, rot));
}''', '''function labelOffsetCandidates(i) {
  /* 候选更疏、更远：优先让开部署点与行军线，[0,0]放最后减少叠在锚点上 */
  const base = [
    [36, -16], [-36, -16], [52, 6], [-52, 6],
    [24, -34], [-24, -34], [0, -42], [68, -18], [-68, -18],
    [44, -36], [-44, -36], [0, 26], [60, 20], [-60, 20],
    [78, 0], [-78, 0], [30, 32], [-30, 32], [0, 0]
  ];
  const rot = ((i % (base.length - 1)) + (base.length - 1)) % (base.length - 1);
  const ring = base.slice(0, -1);
  const ordered = ring.slice(rot).concat(ring.slice(0, rot));
  ordered.push(base[base.length - 1]);
  return ordered;
}''', 'offsets')

must_replace('  const far = Math.hypot(dx, dz) > 14 || Math.abs(sp.position.y - ay) > 18;',
             '  const far = Math.hypot(dx, dz) > 10 || Math.abs(sp.position.y - ay) > 14;', 'leader far')

must_replace('const ar = sandPolyArrow(chain, 0xd2321c, arrowWidth(rs.div) * 1.05, 8, 0xffc46b);',
             'const ar = sandPolyArrow(chain, 0xd2321c, arrowWidth(rs.div) * 0.55, 8, 0xffc46b); /* 红军红线调细一档 */', 'ours main')

must_replace('ar = sandPolyArrow(poly, enemy ? 0x0b2f66 : 0xd2321c, arrowWidth(div) * (enemy ? 0.95 : 1.05), enemy ? 6 : 7, enemy ? 0x3a6ea8 : 0xffc46b);',
             'ar = sandPolyArrow(poly, enemy ? 0x0b2f66 : 0xd2321c, arrowWidth(div) * (enemy ? 0.95 : 0.55), enemy ? 6 : 7, enemy ? 0x3a6ea8 : 0xffc46b);', 'ours unit')

must_replace('''      const ar = sandPolyArrow(fm.poly, enemy ? 0x0b2f66 : 0xd2321c,
        Math.max(2.2, (fm.w || 3) * 0.85), enemy ? 6 : 7, enemy ? 0x3a6ea8 : 0xffc46b);''',
'''      const ar = sandPolyArrow(fm.poly, enemy ? 0x0b2f66 : 0xd2321c,
        Math.max(enemy ? 2.2 : 1.4, (fm.w || 3) * (enemy ? 0.85 : 0.5)), enemy ? 6 : 7, enemy ? 0x3a6ea8 : 0xffc46b);''', 'ephem')

must_replace('''    if (enemy) lab.userData.baseH = 36; /* 敌军短标签略放大，易读但不回退到叠牌 */
    const off0 = labelOffsetCandidates(labIdx)[0];
    lab.position.set(a.x + off0[0] * (enemy ? 1.15 : 1), gy + (enemy ? 36 : 30), a.z + off0[1] * (enemy ? 1.15 : 1));
    lab.userData.anchor = new THREE.Vector3(a.x, gy + 8, a.z);
    lab.userData.offList = labelOffsetCandidates(labIdx).map(function (o) {
      return enemy ? [o[0] * 1.2, o[1] * 1.15] : o;
    });
    lab.userData.lod = 5200; lab.userData.pri = enemy ? 3.4 : 3;''',
'''    if (enemy) lab.userData.baseH = 36; /* 敌军短标签略放大，易读但不回退到叠牌 */
    const off0 = labelOffsetCandidates(labIdx)[0];
    const spread = enemy ? 1.35 : 1.25;
    lab.position.set(a.x + off0[0] * spread, gy + (enemy ? 38 : 32), a.z + off0[1] * spread);
    lab.userData.anchor = new THREE.Vector3(a.x, gy + 8, a.z);
    lab.userData.offList = labelOffsetCandidates(labIdx).map(function (o) {
      return [o[0] * spread, o[1] * spread];
    });
    lab.userData.lod = 5200; lab.userData.pri = enemy ? 3.4 : 3.2;''', 'labpos')

must_replace('''        forcesGroup.add(sp); forceLabels.push(sp);
        redMarchers.push({ sp: sp, poly: ar.userData.path, y: 8, gap: k * 0.055, speed: 0.07, side: (k % 2 ? 1 : -1) * 3.5 });''',
'''        sp.userData.pri = 0.35; /* 低于番号/城名，挤时让位 */
        sp.userData.offList = [[0, 0], [8, 0], [-8, 0]];
        sp.userData.anchor = sp.position.clone();
        forcesGroup.add(sp); forceLabels.push(sp);
        redMarchers.push({ sp: sp, poly: ar.userData.path, y: 8, gap: k * 0.055, speed: 0.07, side: (k % 2 ? 1 : -1) * 3.5 });''', 'marchers')

# Fort block: may still be pre-visual (baseH 20, pri 2.2) on Mac
if '''    lab.userData.baseH = 20; /* 城名略放大，仍小于常规节点大牌 */
    lab.position.copy(p); lab.position.y = gy + 30;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5);
    lab.userData.lod = 4200; lab.userData.pri = 2.2;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, 0xf0c46a);
  });
}''' in t:
    must_replace('''    lab.userData.baseH = 20; /* 城名略放大，仍小于常规节点大牌 */
    lab.position.copy(p); lab.position.y = gy + 30;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5);
    lab.userData.lod = 4200; lab.userData.pri = 2.2;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, 0xf0c46a);
  });
}''',
'''    lab.userData.baseH = 19; /* 仍清晰，略让番号牌 */
    lab.position.copy(p); lab.position.y = gy + 30;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5).map(function (o) { return [o[0] * 1.2, o[1] * 1.2]; });
    lab.userData.lod = 4200; lab.userData.pri = 1.6;
    lab.userData.kind = 'fort'; /* 城池图例：无引线 */
    forcesGroup.add(lab); forceLabels.push(lab);
  });
}''', 'fort')
elif '''    lab.userData.baseH = 19; /* 仍清晰，略让番号牌 */
    lab.position.copy(p); lab.position.y = gy + 30;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5).map(function (o) { return [o[0] * 1.2, o[1] * 1.2]; });
    lab.userData.lod = 4200; lab.userData.pri = 1.6;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, 0xf0c46a);
  });
}''' in t:
    must_replace('''    lab.userData.baseH = 19; /* 仍清晰，略让番号牌 */
    lab.position.copy(p); lab.position.y = gy + 30;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5).map(function (o) { return [o[0] * 1.2, o[1] * 1.2]; });
    lab.userData.lod = 4200; lab.userData.pri = 1.6;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, 0xf0c46a);
  });
}''',
'''    lab.userData.baseH = 19; /* 仍清晰，略让番号牌 */
    lab.position.copy(p); lab.position.y = gy + 30;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5).map(function (o) { return [o[0] * 1.2, o[1] * 1.2]; });
    lab.userData.lod = 4200; lab.userData.pri = 1.6;
    lab.userData.kind = 'fort'; /* 城池图例：无引线 */
    forcesGroup.add(lab); forceLabels.push(lab);
  });
}''', 'fort2')

# line labels
if '''    lab.userData.offList = labelOffsetCandidates(li + 2);
    lab.userData.lod = 3800; lab.userData.pri = 1.5;''' in t:
    must_replace('''    lab.userData.offList = labelOffsetCandidates(li + 2);
    lab.userData.lod = 3800; lab.userData.pri = 1.5;''',
'''    lab.userData.offList = labelOffsetCandidates(li + 2).map(function (o) { return [o[0] * 1.25, o[1] * 1.25]; });
    lab.userData.lod = 3800; lab.userData.pri = 1.15;''', 'line')

must_replace('      const b = { x1: x - w / 2 - 2, x2: x + w / 2 + 2, y1: y - h / 2 - 2, y2: y + h / 2 + 2 };',
'''      const pad = (sp.userData.pri >= 3) ? 7 : 10; /* 高优先略紧，次要图例更疏 */
      const b = { x1: x - w / 2 - pad, x2: x + w / 2 + pad, y1: y - h / 2 - pad, y2: y + h / 2 + pad };''', 'pad')

must_replace("      const lift = (sp.userData.kind === 'title') ? 0 : 22;",
             "      const lift = (sp.userData.kind === 'title') ? 0 : 28;", 'lift')

# chip no leader
must_replace('''    forcesGroup.add(chip); forceLabels.push(chip);
    attachLeaderLine(chip, 0xf0c46a);
  }''',
'''    forcesGroup.add(chip); forceLabels.push(chip);
    /* 城池/焦点城名：只用位置避让，不画引出线 */
  }''', 'chip')

# collision loop leader skip for fort/title
must_replace('''    placed.push(chosenBox);
    if (sp.userData.anchor) updateLeaderLine(sp, sp.userData.anchor.x, sp.userData.anchor.y, sp.userData.anchor.z);
  });''',
'''    placed.push(chosenBox);
    /* 城池/地名类（title、fort）不画引线；部队番号等仍用引出线 */
    if (sp.userData.anchor && sp.userData.kind !== 'title' && sp.userData.kind !== 'fort') {
      updateLeaderLine(sp, sp.userData.anchor.x, sp.userData.anchor.y, sp.userData.anchor.z);
    } else if (sp.userData.leader) {
      sp.userData.leader.visible = false;
    }
  });''', 'noleader')

p.write_text(t, encoding='utf-8')
assert 'arrowWidth(rs.div) * 0.55' in t
assert "sp.userData.kind !== 'fort'" in t
assert 'attachLeaderLine(chip' not in t
assert 'attachLeaderLine(lab, 0xf0c46a)' not in t
print('patched', p)
