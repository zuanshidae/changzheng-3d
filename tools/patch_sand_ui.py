#!/usr/bin/env python3
from pathlib import Path
import sys
p = Path(sys.argv[1] if len(sys.argv) > 1 else 'src/app.js')
t = p.read_text(encoding='utf-8')
orig_len = len(t)
assert '0x2f6fb0' in t, 'expected pre-patch enemy color'
assert 'sandCorridorNames' not in t

helper = '''
/* 选中城市后：沿线/战区相关节点名集合（用于沙盘开启时只显示这些城名，不全图放开大牌） */
function sandCorridorNames(nd) {
  const set = Object.create(null);
  if (!nd) return set;
  set[nd.name] = 1;
  const z = cityZone(nd);
  if (z) {
    (z.nodes || []).forEach(function (n) { set[n] = 1; });
    (z.ft || []).forEach(function (f) {
      nodes.forEach(function (n) {
        if (distDeg(n.lon, n.lat, f[1], f[2]) < 0.18) set[n.name] = 1;
      });
    });
  }
  const r0 = nd.routes && nd.routes[0];
  if (r0) {
    const pts = r0.route.pts;
    for (let k = Math.max(0, r0.seq - 1); k <= Math.min(pts.length - 1, r0.seq + 2); k++) {
      set[pts[k].n] = 1;
    }
  }
  return set;
}

'''
anchor = 'function buildCitySandtable(nd) {'
t = t.replace(anchor, helper + anchor, 1)

t = t.replace('''  forceDefense.length = 0;
  siegeRings.length = 0;
  sandStart = 0;
}''', '''  forceDefense.length = 0;
  siegeRings.length = 0;
  sandStart = 0;
  if (typeof state !== 'undefined') state.sandCorridor = null;
}''', 1)

t = t.replace('''function buildCitySandtable(nd) {
  clearForces();
  if (!situationOn || !nd) return;
  const y = MAP_DEPTH + terrainDelta(nd.lon, nd.lat) * TERRAIN_K + 30;
  sandBaseY = y;
  const center = v3(nd.lon, nd.lat, y);''', '''function buildCitySandtable(nd) {
  clearForces();
  if (!situationOn || !nd) return;
  state.sandCorridor = sandCorridorNames(nd);
  const y = MAP_DEPTH + terrainDelta(nd.lon, nd.lat) * TERRAIN_K + 30;
  sandBaseY = y;
  const center = v3(nd.lon, nd.lat, y);''', 1)

t = t.replace(
"ar = sandPolyArrow(poly, enemy ? 0x2f6fb0 : 0xd2321c, arrowWidth(div) * (enemy ? 0.9 : 1), enemy ? 5 : 6, enemy ? 0x9fe3ff : 0xffc46b);",
"ar = sandPolyArrow(poly, enemy ? 0x0b2f66 : 0xd2321c, arrowWidth(div) * (enemy ? 0.95 : 1.05), enemy ? 6 : 7, enemy ? 0x3a6ea8 : 0xffc46b);", 1)
t = t.replace(
"const ar = sandPolyArrow(chain, 0xd2321c, arrowWidth(rs.div), 7, 0xffc46b);",
"const ar = sandPolyArrow(chain, 0xd2321c, arrowWidth(rs.div) * 1.05, 8, 0xffc46b);", 1)
t = t.replace(
"const mk = glowDisc(enemy ? 0x5fb6ff : 0xff8a4a, 8 + arrowWidth(div) * 1.6, 0.5);",
"const mk = glowDisc(enemy ? 0x1a4f8c : 0xff8a4a, (enemy ? 14 : 9) + arrowWidth(div) * (enemy ? 2.15 : 1.6), enemy ? 0.62 : 0.5);", 1)

old_lab = '''    const lab = unitSprite(u.name, u.side);
    const off0 = labelOffsetCandidates(labIdx)[0];
    lab.position.set(a.x + off0[0], gy + 30, a.z + off0[1]);
    lab.userData.anchor = new THREE.Vector3(a.x, gy + 8, a.z);
    lab.userData.offList = labelOffsetCandidates(labIdx);
    lab.userData.lod = 5200; lab.userData.pri = 3;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, enemy ? 0x7ccfff : 0xff7a52);'''
new_lab = '''    const lab = unitSprite(u.name, u.side);
    if (enemy) lab.userData.baseH = 36; /* 敌军短标签略放大，易读但不回退到叠牌 */
    const off0 = labelOffsetCandidates(labIdx)[0];
    lab.position.set(a.x + off0[0] * (enemy ? 1.15 : 1), gy + (enemy ? 36 : 30), a.z + off0[1] * (enemy ? 1.15 : 1));
    lab.userData.anchor = new THREE.Vector3(a.x, gy + 8, a.z);
    lab.userData.offList = labelOffsetCandidates(labIdx).map(function (o) {
      return enemy ? [o[0] * 1.2, o[1] * 1.15] : o;
    });
    lab.userData.lod = 5200; lab.userData.pri = enemy ? 3.4 : 3;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, enemy ? 0x2a5f9e : 0xff7a52);'''
if old_lab not in t: raise SystemExit('lab block missing')
t = t.replace(old_lab, new_lab, 1)

t = t.replace(
"  const enemy = side === 'enemy';\n  const line = enemy ? '#bfe6ff' : '#ffd9a8', fill = enemy ? 'rgba(33,92,158,0.9)' : 'rgba(170,36,22,0.92)';",
"  const enemy = side === 'enemy';\n  const line = enemy ? '#8eb6e0' : '#ffd9a8', fill = enemy ? 'rgba(11,47,102,0.94)' : 'rgba(170,36,22,0.92)';", 1)
t = t.replace(
"  c.shadowColor = enemy ? 'rgba(120,200,255,0.75)' : 'rgba(255,170,90,0.75)'; c.shadowBlur = 12;",
"  c.shadowColor = enemy ? 'rgba(40,90,160,0.7)' : 'rgba(255,170,90,0.75)'; c.shadowBlur = enemy ? 14 : 12;", 1)

old_font = '''  c.font = '700 36px "PingFang SC","Microsoft YaHei",sans-serif';
  c.lineWidth = 8; c.strokeStyle = 'rgba(14,16,22,0.88)'; c.strokeText(label, W / 2, 118, W - 12);
  c.fillStyle = '#ffffff'; c.fillText(label, W / 2, 118, W - 12);
  const tex = new THREE.CanvasTexture(cv);
  tex.minFilter = THREE.LinearFilter;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
  sp.renderOrder = 26;
  sp.userData.aspect = W / H;
  sp.userData.baseH = 28;'''
new_font = '''  c.font = enemy ? '700 40px "PingFang SC","Microsoft YaHei",sans-serif' : '700 36px "PingFang SC","Microsoft YaHei",sans-serif';
  c.lineWidth = 8; c.strokeStyle = 'rgba(14,16,22,0.88)'; c.strokeText(label, W / 2, 118, W - 12);
  c.fillStyle = '#ffffff'; c.fillText(label, W / 2, 118, W - 12);
  const tex = new THREE.CanvasTexture(cv);
  tex.minFilter = THREE.LinearFilter;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
  sp.renderOrder = 26;
  sp.userData.aspect = W / H;
  sp.userData.baseH = enemy ? 34 : 28;'''
if old_font not in t: raise SystemExit('font block missing')
t = t.replace(old_font, new_font, 1)

t = t.replace("  const N = Math.max(16, Math.ceil(total / 8));",
              "  const N = Math.max(20, Math.ceil(total / 6)); /* 更密采样，弧线更顺、箭头方向更清楚 */", 1)
t = t.replace("  const head = Math.min(total * 0.4, 12 + w * 2.0);",
              "  const head = Math.min(total * 0.42, 14 + w * 2.25); /* 箭头帽略放大，方向更易辨 */", 1)
t = t.replace("  const hn = [-dz / l, dx / l], hw = w * 2.1 + 2, sEnd = s0 + head;",
              "  const hn = [-dz / l, dx / l], hw = w * 2.25 + 2.5, sEnd = s0 + head;", 1)

old_aw = '''function arrowWidth(div) {
  return Math.max(1.8, Math.min(6.5, 1.2 + 1.9 * Math.sqrt(Math.max(0.05, div))));
}'''
new_aw = '''function arrowWidth(div) {
  /* 半宽略抬，但封顶仍压住多路叠堆 */
  return Math.max(2.0, Math.min(6.8, 1.35 + 2.0 * Math.sqrt(Math.max(0.05, div))));
}'''
if old_aw not in t: raise SystemExit('arrowWidth missing')
t = t.replace(old_aw, new_aw, 1)

t = t.replace("    u.uOpacity.value = m.side === 'ours' ? 0.9 : 0.82;",
              "    u.uOpacity.value = m.side === 'ours' ? 0.92 : 0.9;", 1)
t = t.replace("    uniforms: { uColor: { value: new THREE.Color(0x4fb4ff) }, uTime: { value: 0 } },",
              "    uniforms: { uColor: { value: new THREE.Color(0x1a4a8a) }, uTime: { value: 0 } },", 1)
t = t.replace("  const col = { line: '#62c0ff', fort: '#f0c46a', enemy: '#7ccfff', ours: '#ff7a52' }[kind] || '#f0c46a';",
              "  const col = { line: '#3a6ea8', fort: '#f0c46a', enemy: '#2a5f9e', ours: '#ff7a52' }[kind] || '#f0c46a';", 1)
t = t.replace("attachLeaderLine(lab, 0x62c0ff);", "attachLeaderLine(lab, 0x2a5f9e);", 1)

old_forts = '''  }).slice(0, 3);
  forts.forEach(function (f, fi) {
    const p = v3(f[1], f[2], y);
    const gy = groundXZ(p.x, p.z, 0);
    const ic = fortSprite(); ic.position.copy(p); ic.position.y = gy + 10;
    ic.userData.baseH = 20;
    forcesGroup.add(ic); forceLabels.push(ic);
    /* 地图只留地名；「桂军大本营」等说明只在面板「重要城池」 */
    const lab = hudTag(f[0], '', 'fort');
    lab.position.copy(p); lab.position.y = gy + 28;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5);
    lab.userData.lod = 3600; lab.userData.pri = 1;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, 0xf0c46a);
  });
}'''
new_forts = '''  }).slice(0, 6); /* 沿线重要城池多留几座，配合碰撞避让 */
  forts.forEach(function (f, fi) {
    const p = v3(f[1], f[2], y);
    const gy = groundXZ(p.x, p.z, 0);
    const ic = fortSprite(); ic.position.copy(p); ic.position.y = gy + 10;
    ic.userData.baseH = 22;
    forcesGroup.add(ic); forceLabels.push(ic);
    /* 地图只留地名；「桂军大本营」等说明只在面板「重要城池」 */
    const lab = hudTag(f[0], '', 'fort');
    lab.userData.baseH = 20; /* 城名略放大，仍小于常规节点大牌 */
    lab.position.copy(p); lab.position.y = gy + 30;
    lab.userData.anchor = new THREE.Vector3(p.x, gy + 10, p.z);
    lab.userData.offList = labelOffsetCandidates(fi + 5);
    lab.userData.lod = 4200; lab.userData.pri = 2.2;
    forcesGroup.add(lab); forceLabels.push(lab);
    attachLeaderLine(lab, 0xf0c46a);
  });
}'''
if old_forts not in t: raise SystemExit('forts block missing')
t = t.replace(old_forts, new_forts, 1)

old_skip = '''    nd.label.visible = false;
    /* 任一城市沙盘开启时：隐藏全部节点大号地名牌（含邻城），避免遵义/泸定等战区被旁侧城名压住；
       当前城名改由角落小芯片 + 右侧「作战态势」面板承担——对全部沙盘城市生效，非湘江特例 */
    if (situationOn && forcesGroup.visible) {
      /* skip all map title sprites while sandtable is up */
    } else {
    const lodOK = dist < nd.label.userData.lod || nd === state.selected || nd === state.hover;
    if (vis && lodOK) {
      const p = _projV.copy(nd.label.position).project(camera);
      if (p.z < 1 && Math.abs(p.x) < 1.25 && Math.abs(p.y) < 1.25) {
        const s = Math.max(0.5, Math.min(3.2, dist / REF_DIST));
        const sh = (nd.label.userData.baseH * s) / (2 * dist * tanHalf) * H;
        cands.push({
          nd: nd,
          x: (p.x * 0.5 + 0.5) * W,
          y: (-p.y * 0.5 + 0.5) * H,
          w: sh * nd.label.userData.aspect, h: sh,
          prio: (nd === state.selected ? 1000 : 0) + (nd === state.hover ? 500 : 0) +
                (nd.key ? 100 : 0) + (4 - nd.lv) * 10
        });
      }
    }
    } /* end else: sandtable not open */'''
new_skip = '''    nd.label.visible = false;
    /* 沙盘开启：不全图放开大号地名牌；只放出本战区/行军沿线节点的缩小城名，并走碰撞避让。
       焦点城本身用角落芯片，避免与沙盘短标签叠牌。 */
    if (situationOn && forcesGroup.visible) {
      const corr = state.sandCorridor || {};
      const along = !!corr[nd.name] && nd !== state.selected;
      if (vis && along && dist < Math.max(2800, (nd.label.userData.lod || 3000) * 0.85)) {
        const p = _projV.copy(nd.label.position).project(camera);
        if (p.z < 1 && Math.abs(p.x) < 1.25 && Math.abs(p.y) < 1.25) {
          const s = Math.max(0.5, Math.min(3.2, dist / REF_DIST));
          const shrink = 0.62; /* 沿线城名小于常规大牌 */
          const sh = (nd.label.userData.baseH * s * shrink) / (2 * dist * tanHalf) * H;
          cands.push({
            nd: nd,
            x: (p.x * 0.5 + 0.5) * W,
            y: (-p.y * 0.5 + 0.5) * H,
            w: sh * nd.label.userData.aspect, h: sh,
            prio: 80 + (4 - nd.lv) * 8
          });
        }
      }
    } else {
    const lodOK = dist < nd.label.userData.lod || nd === state.selected || nd === state.hover;
    if (vis && lodOK) {
      const p = _projV.copy(nd.label.position).project(camera);
      if (p.z < 1 && Math.abs(p.x) < 1.25 && Math.abs(p.y) < 1.25) {
        const s = Math.max(0.5, Math.min(3.2, dist / REF_DIST));
        const sh = (nd.label.userData.baseH * s) / (2 * dist * tanHalf) * H;
        cands.push({
          nd: nd,
          x: (p.x * 0.5 + 0.5) * W,
          y: (-p.y * 0.5 + 0.5) * H,
          w: sh * nd.label.userData.aspect, h: sh,
          prio: (nd === state.selected ? 1000 : 0) + (nd === state.hover ? 500 : 0) +
                (nd.key ? 100 : 0) + (4 - nd.lv) * 10
        });
      }
    }
    } /* end else: sandtable not open */'''
if old_skip not in t: raise SystemExit('skip block missing')
t = t.replace(old_skip, new_skip, 1)

t = t.replace(
"  const ring = siegeRing(46, cityUnits(nd).some(function (u) { return u.side === 'enemy'; }) ? 0x8fd8ff : 0xffc46b);",
"  const ring = siegeRing(46, cityUnits(nd).some(function (u) { return u.side === 'enemy'; }) ? 0x3a6ea8 : 0xffc46b);", 1)

p.write_text(t, encoding='utf-8')
print('patched', p, 'bytes', p.stat().st_size, 'delta', len(t) - orig_len)
assert '0x0b2f66' in t and 'sandCorridorNames' in t and 'shrink = 0.62' in t
assert '0x2f6fb0' not in t
print('OK')
