import re

_cn_map = {
    '零':0,'〇':0,'一':1,'二':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9
}
_cn_unit = {'十':10,'百':100,'千':1000}

def _cn_to_num(s):
    s = ''.join([c for c in s if c in _cn_map or c in _cn_unit])
    if not s:
        return None
    total = 0
    num = 0
    last_unit = 1
    i = 0
    while i < len(s):
        c = s[i]
        if c in _cn_map:
            num = _cn_map[c]
            i += 1
            if i < len(s) and s[i] in _cn_unit:
                total += num * _cn_unit[s[i]]
                num = 0
                i += 1
            else:
                total += num
                num = 0
        elif c in _cn_unit:
            unit = _cn_unit[c]
            if num == 0:
                total += 1 * unit
            else:
                total += num * unit
                num = 0
            last_unit = unit
            i += 1
        else:
            i += 1
    return total if total != 0 else None

def _unit_scale(seg):
    if seg is None:
        return 1.0
    if any(u in seg for u in ['毫米','mm','MM']):
        return 1.0
    if any(u in seg for u in ['厘米','cm','CM']):
        return 10.0
    if any(u in seg for u in ['米','m','M']):
        return 1000.0
    return 1.0

def _num(seg, d=0):
    if seg is None:
        return d
    m = re.search(r'([-+]?\d+\.?\d*)(?:\s*(毫米|mm|厘米|cm|米|m))?', seg)
    if m:
        val = float(m.group(1))
        sc = _unit_scale(m.group(2))
        return val * sc
    m2 = re.search(r'([零〇一二两三四五六七八九十百千]+)(?:\s*(毫米|mm|厘米|cm|米|m))?', seg)
    if m2:
        v = _cn_to_num(m2.group(1))
        sc = _unit_scale(m2.group(2))
        return (v if v is not None else d) * sc
    return d

def _find_kw_num(t, kw, d=0):
    m = re.search(kw + r'\s*([-+]?\d+\.?\d*|[零〇一二两三四五六七八九十百千]+)\s*(毫米|mm|厘米|cm|米|m)?', t)
    return _num(m.group(0), d) if m else d

def generate_code(instr):
    t = instr.replace('，', ' ').replace(',', ' ')
    if '长方体' in t:
        L = _find_kw_num(t, '长', 10)
        W = _find_kw_num(t, '宽', 10)
        H = _find_kw_num(t, '高', 10)
        name_m = re.search(r'命名([A-Za-z0-9_\-]+)', t)
        name = name_m.group(1) if name_m else 'Box'
        return '\n'.join([
            'import FreeCAD, Part',
            'doc = FreeCAD.newDocument("Model")',
            f'box = doc.addObject("Part::Box","{name}")',
            f'box.Length = {int(L)}',
            f'box.Width = {int(W)}',
            f'box.Height = {int(H)}',
            'doc.recompute()'
        ])
    if '圆柱' in t:
        R = _find_kw_num(t, '半径', 5)
        H = _find_kw_num(t, '高', 10)
        return '\n'.join([
            'import FreeCAD, Part',
            'doc = FreeCAD.newDocument("Model")',
            'cyl = doc.addObject("Part::Cylinder","Cylinder")',
            f'cyl.Radius = {int(R)}',
            f'cyl.Height = {int(H)}',
            'doc.recompute()'
        ])
    if '球' in t and '圆柱' not in t:
        R = _find_kw_num(t, '半径', 5)
        return '\n'.join([
            'import FreeCAD, Part',
            'doc = FreeCAD.newDocument("Model")',
            'sph = doc.addObject("Part::Sphere","Sphere")',
            f'sph.Radius = {int(R)}',
            'doc.recompute()'
        ])
    if '并集' in t:
        a = 'Box'
        b = 'Cylinder'
        return '\n'.join([
            'import FreeCAD',
            'doc = FreeCAD.ActiveDocument',
            f'a = doc.getObject("{a}")',
            f'b = doc.getObject("{b}")',
            'fuse = doc.addObject("Part::Fuse","Fusion")',
            'fuse.Base = a',
            'fuse.Tool = b',
            'doc.recompute()'
        ])
    if '差集' in t:
        a = 'Box'
        b = 'Sphere'
        return '\n'.join([
            'import FreeCAD',
            'doc = FreeCAD.ActiveDocument',
            f'a = doc.getObject("{a}")',
            f'b = doc.getObject("{b}")',
            'cut = doc.addObject("Part::Cut","Cut")',
            'cut.Base = a',
            'cut.Tool = b',
            'doc.recompute()'
        ])
    if '交集' in t:
        a = 'Cylinder'
        b = 'Sphere'
        return '\n'.join([
            'import FreeCAD',
            'doc = FreeCAD.ActiveDocument',
            f'a = doc.getObject("{a}")',
            f'b = doc.getObject("{b}")',
            'common = doc.addObject("Part::Common","Common")',
            'common.Base = a',
            'common.Tool = b',
            'doc.recompute()'
        ])
    if '倒圆' in t or '圆角' in t or '倒角' in t:
        is_fillet = ('倒圆' in t) or ('圆角' in t)
        obj = 'Box'
        val = _num(t)
        if is_fillet:
            return '\n'.join([
                'import FreeCAD',
                'doc = FreeCAD.ActiveDocument',
                f'obj = doc.getObject("{obj}")',
                'fillet = doc.addObject("Part::Fillet","Fillet")',
                'fillet.Base = obj',
                'fillet.Edges = [f"Edge{i}" for i in range(1, len(obj.Shape.Edges)+1)]',
                f'fillet.Radius = {int(val) if val else 2}',
                'doc.recompute()'
            ])
        else:
            return '\n'.join([
                'import FreeCAD',
                'doc = FreeCAD.ActiveDocument',
                f'obj = doc.getObject("{obj}")',
                'ch = doc.addObject("Part::Chamfer","Chamfer")',
                'ch.Base = obj',
                'ch.Edges = [f"Edge{i}" for i in range(1, len(obj.Shape.Edges)+1)]',
                f'ch.Size = {int(val) if val else 1}',
                'doc.recompute()'
            ])
    if '矩形草图' in t and ('拉伸' in t or '挤出' in t or 'Pad' in t):
        L = _find_kw_num(t, '长', 20)
        W = _find_kw_num(t, '宽', 10)
        H = _find_kw_num(t, '高度', 10)
        return '\n'.join([
            'import FreeCAD, Sketcher, Part',
            'doc = FreeCAD.newDocument("Model")',
            'sk = doc.addObject("Sketcher::SketchObject","Sketch")',
            'sk.addGeometry(Part.LineSegment(FreeCAD.Vector(0,0,0), FreeCAD.Vector(%d,0,0)))' % L,
            'sk.addGeometry(Part.LineSegment(FreeCAD.Vector(%d,0,0), FreeCAD.Vector(%d,%d,0)))' % (L, L, W),
            'sk.addGeometry(Part.LineSegment(FreeCAD.Vector(%d,%d,0), FreeCAD.Vector(0,%d,0)))' % (L, W, W),
            'sk.addGeometry(Part.LineSegment(FreeCAD.Vector(0,%d,0), FreeCAD.Vector(0,0,0)))' % W,
            'sk.addConstraint(Sketcher.Constraint("Horizontal",0))',
            'sk.addConstraint(Sketcher.Constraint("Vertical",1))',
            'sk.addConstraint(Sketcher.Constraint("Horizontal",2))',
            'sk.addConstraint(Sketcher.Constraint("Vertical",3))',
            'face = Part.Face(Part.Wire([g.toShape() for g in sk.Geometry]))',
            'prism = face.extrude(FreeCAD.Vector(0,0,%d))' % H,
            'obj = doc.addObject("Part::Feature","Extrude")',
            'obj.Shape = prism',
            'doc.recompute()'
        ])
    if '路径扫掠' in t or '扫掠' in t or '沿路径' in t:
        R = _find_kw_num(t, '半径', 5)
        return '\n'.join([
            'import FreeCAD, Part',
            'doc = FreeCAD.newDocument("Model")',
            'profile = Part.Wire([Part.makeCircle(%d).toShape()])' % R,
            'path = Part.makePolygon([FreeCAD.Vector(0,0,0),FreeCAD.Vector(0,50,0),FreeCAD.Vector(30,80,0)])',
            'sweep = doc.addObject("Part::Sweep","Sweep")',
            'sweep.Profile = profile',
            'sweep.Path = path',
            'doc.recompute()'
        ])
    if '导出全部' in t or '批量导出' in t or ('导出' in t and '全部' in t):
        fmt = 'STL' if 'STL' in t.upper() else ('OBJ' if 'OBJ' in t.upper() else ('STEP' if 'STEP' in t.upper() else 'STL'))
        path_m = re.search(r'[A-Za-z]:\\[^\s]+|[A-Za-z]:/[^\s]+', t)
        path = path_m.group(0) if path_m else 'C:/temp/all.%s' % fmt.lower()
        if fmt == 'STEP':
            return '\n'.join([
                'import FreeCAD, ImportGui',
                'doc = FreeCAD.ActiveDocument',
                'objs = [o for o in doc.Objects]',
                f'ImportGui.export(objs,"{path}")'
            ])
        else:
            mod = 'Mesh'
            return '\n'.join([
                f'import FreeCAD, {mod}',
                'doc = FreeCAD.ActiveDocument',
                'objs = [o for o in doc.Objects]',
                f'{mod}.export(objs,"{path}")'
            ])
    if '导出' in t:
        fmt = 'STL' if 'STL' in t.upper() else ('OBJ' if 'OBJ' in t.upper() else ('STEP' if 'STEP' in t.upper() else 'STL'))
        path_m = re.search(r'[A-Za-z]:\\[^\s]+|[A-Za-z]:/[^\s]+', t)
        path = path_m.group(0) if path_m else 'C:/temp/out.%s' % fmt.lower()
        name_m = re.search(r'把([A-Za-z0-9_\-]+)导出', t)
        name = name_m.group(1) if name_m else 'Box'
        if fmt == 'STEP':
            return '\n'.join([
                'import FreeCAD, ImportGui',
                'doc = FreeCAD.ActiveDocument',
                f'obj = doc.getObject("{name}")',
                f'ImportGui.export([obj],"{path}")'
            ])
        else:
            mod = 'Mesh'
            return '\n'.join([
                f'import FreeCAD, {mod}',
                'doc = FreeCAD.ActiveDocument',
                f'obj = doc.getObject("{name}")',
                f'{mod}.export([obj],"{path}")'
            ])
    if '移动' in t:
        obj_m = re.search(r'移动([A-Za-z0-9_\-]+)', t)
        obj = obj_m.group(1) if obj_m else 'Box'
        x = _num(re.search(r'X\s*([-+]?\d+\.?\d*)', t).group(1)) if re.search(r'X\s*[-+]?\d+\.?\d*', t) else 0
        y = _num(re.search(r'Y\s*([-+]?\d+\.?\d*)', t).group(1)) if re.search(r'Y\s*[-+]?\d+\.?\d*', t) else 0
        z = _num(re.search(r'Z\s*([-+]?\d+\.?\d*)', t).group(1)) if re.search(r'Z\s*[-+]?\d+\.?\d*', t) else 0
        return '\n'.join([
            'import FreeCAD',
            'doc = FreeCAD.ActiveDocument',
            f'obj = doc.getObject("{obj}")',
            f'obj.Placement.Base = FreeCAD.Vector({x},{y},{z})',
            'doc.recompute()'
        ])
    if '装配定位' in t or ('定位' in t):
        obj_m = re.search(r'(装配定位|定位)([A-Za-z0-9_\-]+)', t)
        obj = obj_m.group(2) if obj_m else 'Box'
        x = _find_kw_num(t, 'X', 0)
        y = _find_kw_num(t, 'Y', 0)
        z = _find_kw_num(t, 'Z', 0)
        axis = 'Z'
        if 'X轴' in t: axis = 'X'
        elif 'Y轴' in t: axis = 'Y'
        deg_m = re.search(r'([0-9]+|[零〇一二两三四五六七八九十百千]+)度', t)
        deg = int(_cn_to_num(deg_m.group(1)) if not deg_m.group(1).isdigit() else deg_m.group(1)) if deg_m else 0
        vec = {'X':'FreeCAD.Vector(1,0,0)','Y':'FreeCAD.Vector(0,1,0)','Z':'FreeCAD.Vector(0,0,1)'}[axis]
        return '\n'.join([
            'import FreeCAD',
            'doc = FreeCAD.ActiveDocument',
            f'obj = doc.getObject("{obj}")',
            f'obj.Placement.Base = FreeCAD.Vector({int(x)},{int(y)},{int(z)})',
            f'obj.Placement.Rotation = FreeCAD.Rotation({vec},{deg})',
            'doc.recompute()'
        ])
    if '旋转' in t:
        obj_m = re.search(r'旋转([A-Za-z0-9_\-]+)', t)
        obj = obj_m.group(1) if obj_m else 'Box'
        axis = 'Z'
        if 'X轴' in t: axis = 'X'
        elif 'Y轴' in t: axis = 'Y'
        deg_m = re.search(r'([0-9]+|[零〇一二两三四五六七八九十百千]+)度', t)
        deg = int(_cn_to_num(deg_m.group(1)) if not deg_m.group(1).isdigit() else deg_m.group(1)) if deg_m else 45
        vec = {'X':'FreeCAD.Vector(1,0,0)','Y':'FreeCAD.Vector(0,1,0)','Z':'FreeCAD.Vector(0,0,1)'}[axis]
        return '\n'.join([
            'import FreeCAD',
            'doc = FreeCAD.ActiveDocument',
            f'obj = doc.getObject("{obj}")',
            f'obj.Placement.Rotation = FreeCAD.Rotation({vec},{deg})',
            'doc.recompute()'
        ])
    if ('并集' in t or '差集' in t or '交集' in t) and re.search(r'[A-Za-z0-9_\-]+(\s*[，,]\s*[A-Za-z0-9_\-]+)+', t):
        names = re.split(r'[，,]\s*', re.search(r'[A-Za-z0-9_\-]+(\s*[，,]\s*[A-Za-z0-9_\-]+)+', t).group(0))
        op = 'Fuse' if '并集' in t else ('Cut' if '差集' in t else 'Common')
        lines = [
            'import FreeCAD',
            'doc = FreeCAD.ActiveDocument'
        ]
        for i, n in enumerate(names):
            lines.append(f'o{i} = doc.getObject("{n}")')
        lines.append(f'res = doc.addObject("Part::{op}","Res")')
        lines.append('res.Base = o0')
        lines.append('res.Tool = o1')
        for i in range(2, len(names)):
            lines.append('doc.recompute()')
            lines.append(f'tmp = doc.addObject("Part::{op}","Res{i}")')
            lines.append('tmp.Base = res')
            lines.append(f'tmp.Tool = o{i}')
            lines.append('res = tmp')
        lines.append('doc.recompute()')
        return '\n'.join(lines)
    return None
