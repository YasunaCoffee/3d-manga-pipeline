"""小道具の共通部品: セルルックの材質、アウトライン（裏返しの殻）、形を作る小さな関数。
見た目は scripts/potoke.py に合わせている（Diffuse → Shader to RGB → ColorRamp の2階調、Emissionで出す）。

各小道具の台本は先頭でこのファイルを exec で読み込む:
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())

■ 大きさのきまり
  ポトケは高さ約1.05（Blender単位）。漫画では「人の手でつまめる大きさ」なので、
  ひと・お店の世界の 1m を HUMAN_SCALE=10 単位として作る（ポトケ ≒ 実物10cm強）。
  各台本は部品を「実物のメートル」で組み、親Emptyの scale を HUMAN_SCALE にする。
  アウトラインの太さ（outline）も実物のメートルで渡す（0.002 → 画面上はポトケと同じくらい）。
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

PROPS_DIR = globals().get("PROPS_DIR", "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props")
HUMAN_SCALE = globals().get("HUMAN_SCALE", 10.0)
PROPS_GRAY = globals().get("PROPS_GRAY", False)     # True で色を明るさだけにする（白黒ネーム用）


def _gray(rgb):
    if not PROPS_GRAY:
        return rgb
    y = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return (y, y, y)


def _lin(c):
    """画面に出したい色（sRGB 0〜1）を、ノードに入れる値（リニア）に直す。"""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def prop_mat(name, lit, shade=None, edge=0.5):
    """セルルックの2階調。色は「画面に出したい色」（sRGB、カラーピッカーの16進と同じ）で渡す。
    shade を省くと lit を少し青みがかった暗さにする。
    同じ名前があれば、それを作り直して使う（何度呼んでも増えない）。"""
    name = "Prop_" + name
    if shade is None:
        shade = (lit[0] * 0.78, lit[1] * 0.8, lit[2] * 0.88)
    lit, shade = _gray(lit), _gray(shade)
    lit, shade = tuple(_lin(c) for c in lit), tuple(_lin(c) for c in shade)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*lit, 1)
    nt = m.node_tree
    nt.nodes.clear()
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    emit = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*shade, 1)
    ramp.color_ramp.elements[1].position = edge
    ramp.color_ramp.elements[1].color = (*lit, 1)
    nt.links.new(diff.outputs[0], to_rgb.inputs[0])
    nt.links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    for i, n in enumerate((diff, to_rgb, ramp, emit, out)):
        n.location = (i * 250, 0)
    return m


def outline_mat():
    """ポトケと同じ、ほぼ黒の Emission ＋ 裏面カリング。"""
    m = bpy.data.materials.get("PropOutline")
    if m:
        return m
    m = bpy.data.materials.new("PropOutline")
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.02, 0.02, 0.02, 1)
    nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def add_outline(ob, width):
    """裏返しの殻を Solidify でかぶせる（ポトケと同じやり方）。width は親の scale がかかる前の太さ。"""
    if width <= 0:
        return
    ob.data.materials.append(outline_mat())
    mod = ob.modifiers.new("Outline", "SOLIDIFY")
    mod.thickness = width
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_even_offset = True
    mod.use_rim = False
    mod.material_offset = len(ob.data.materials) - 1


class Kit:
    """ひとつの小道具を組む道具箱。部品はすべて root（Empty）の子になる。
    部品は root から見た座標で置く（root は組み終わるまで原点・回転なし・scale 1）。"""

    def __init__(self, name, outline):
        self.name = name
        self.outline = outline
        self.coll = bpy.context.scene.collection
        self.root = bpy.data.objects.new(name, None)
        self.root.empty_display_type = "PLAIN_AXES"
        self.coll.objects.link(self.root)

    # --- 内部: bmesh からオブジェクトを作る ---
    def _obj(self, part, bm, mat, smooth=False, outline=None, bevel=0.0, loc=(0, 0, 0), rot=(0, 0, 0)):
        me = bpy.data.meshes.new(f"{self.name}_{part}")
        bm.to_mesh(me)
        bm.free()
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
            me.use_auto_smooth = True
            me.auto_smooth_angle = math.radians(40)
        ob = bpy.data.objects.new(f"{self.name}_{part}", me)
        ob.location = loc
        ob.rotation_euler = [math.radians(a) for a in rot]
        ob.parent = self.root
        self.coll.objects.link(ob)
        me.materials.append(mat)
        if bevel > 0:
            b = ob.modifiers.new("Bevel", "BEVEL")
            b.width = bevel
            b.segments = 2
            b.limit_method = "ANGLE"
        add_outline(ob, self.outline if outline is None else outline)
        return ob

    def box(self, part, size, loc, mat, rot=(0, 0, 0), bevel=None, outline=None):
        """size=(幅x, 奥行y, 高さz) の箱。loc は箱の中心。"""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
        if bevel is None:
            bevel = min(size) * 0.12
        return self._obj(part, bm, mat, bevel=bevel, loc=loc, rot=rot, outline=outline)

    def cyl(self, part, r1, r2, depth, loc, mat, rot=(0, 0, 0), segs=24, outline=None, profile=None):
        """円柱/円すい台。loc は底面の中心ではなく「中心」。profile(t)->半径の倍率 で胴をふくらませる。"""
        bm = bmesh.new()
        rings = 8 if profile else 1
        verts_rings = []
        for k in range(rings + 1):
            t = k / rings
            r = (r1 + (r2 - r1) * t) * (profile(t) if profile else 1.0)
            z = -depth / 2 + depth * t
            verts_rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segs),
                                              r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
        for a, b in zip(verts_rings, verts_rings[1:]):
            for i in range(segs):
                j = (i + 1) % segs
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(list(reversed(verts_rings[0])))
        if r2 > 1e-5:
            bm.faces.new(verts_rings[-1])
        else:
            pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(part, bm, mat, smooth=True, loc=loc, rot=rot, outline=outline)

    def cone(self, part, r1, depth, loc, mat, rot=(0, 0, 0), segs=24, outline=None):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=0.0, depth=depth)
        return self._obj(part, bm, mat, smooth=segs > 8, loc=loc, rot=rot, outline=outline)

    def ball(self, part, radii, loc, mat, rot=(0, 0, 0), segs=24, outline=None, deform=None):
        """楕円体。deform(v: Vector) -> Vector で形を崩せる（v は単位球の点）。"""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=1.0)
        for v in bm.verts:
            co = deform(v.co.copy()) if deform else v.co
            v.co = Vector((co.x * radii[0], co.y * radii[1], co.z * radii[2]))
        return self._obj(part, bm, mat, smooth=True, loc=loc, rot=rot, outline=outline)

    def torus(self, part, R, r, loc, mat, rot=(0, 0, 0), outline=None, segs=32):
        bm = bmesh.new()
        rings = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring = []
            for j in range(8):
                b = 2 * math.pi * j / 8
                ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a),
                                          (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
            rings.append(ring)
        for i in range(segs):
            a, b = rings[i], rings[(i + 1) % segs]
            for j in range(8):
                k = (j + 1) % 8
                bm.faces.new((a[j], b[j], b[k], a[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(part, bm, mat, smooth=True, loc=loc, rot=rot, outline=outline)

    def mesh(self, part, verts, faces, mat, loc=(0, 0, 0), smooth=False, outline=None, bevel=0.0, thick=0.0):
        """頂点と面を直接渡す。thick>0 なら厚みをつける（布や板）。"""
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in verts]
        for f in faces:
            bm.faces.new([vs[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = self._obj(part, bm, mat, smooth=smooth, loc=loc, outline=0, bevel=bevel)
        if thick > 0:
            s = ob.modifiers.new("Thick", "SOLIDIFY")
            s.thickness = thick
            s.offset = 0.0
        add_outline(ob, self.outline if outline is None else outline)
        return ob

    def finish(self, location=(0, 0, 0), rotation_z=0.0, scale=1.0, **props):
        """root を置き場所へ動かす。props は root のカスタムプロパティに入る（座載面の高さなど）。"""
        r = self.root
        r.location = location
        r.rotation_euler = (0, 0, math.radians(rotation_z))
        r.scale = (scale, scale, scale)
        for k, v in props.items():
            r[k] = v
        r["prop"] = self.name.split(".")[0]
        bpy.context.view_layer.update()
        return r


def prop_point(root, key):
    """root のカスタムプロパティ key（root から見た座標 [x,y,z]）を、ワールド座標にして返す。"""
    return root.matrix_world @ Vector(root[key])


def prop_points(root, key):
    """key に [x,y,z, x,y,z, ...] の平たい列が入っているとき、ワールド座標の list にして返す。"""
    a = list(root[key])
    return [root.matrix_world @ Vector(a[i:i + 3]) for i in range(0, len(a), 3)]


def load_prop(name):
    """ほかの小道具の台本を読み込む（例: load_prop("bench") で build_bench が使えるようになる）。"""
    exec(open(f"{PROPS_DIR}/{name}.py", encoding="utf-8").read(), globals())
