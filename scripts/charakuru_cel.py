"""Blender側: Charakuru の VRM（拡張子を .glb にして glTF として読み込んだもの）をセルルックにする。
影は面と太陽の向きで決める1段。輪郭線は裏返しの殻（STYLE が line のとき）。Blender 3.6 の glTF 取り込みで確認。

使い方（Blender の中で）:
  CEL_TEX_DIR = ".../assets/charakuru/pastel"   # ベタ塗りのテクスチャ（pastel=控えめ、anime=強め。無ければ元の画像のまま）
  exec(open(".../scripts/charakuru_cel.py").read())
  make_cel(scene)
"""
import bpy, os

# 見た目の種類（CHARAKURU_STYLE で選ぶ。既定は "anime"）
#   anime: アウトラインなし。はっきりした大きめのラベンダーの影1段（2026-12-02 ユーザーの参考動画のアニメ調3Dに合わせた）
#   line : 紺の細い輪郭線＋髪と服の内側の線、淡い影（その前の版。「アウトライン太すぎ、セルルックはほどほど」を受けて細くした）
# 最初の版（ゆうちゅすと同じ濃い影と黒い線）は SHADOW=(0.74,0.70,0.78,1)、SHADOW_AT=0.32、LINE=(0.04,0.03,0.05,1)、OUTLINE_W=0.0035
STYLES = {
    # KEY: キャラだけの光の向き（光が来る方向、ワールド座標）。None ならシーンの太陽に合わせる。
    #   正面上からの光だと見える面がほぼ全部明るくなり、後ろからだと正面がほぼ全部影になる。
    #   anime は左前・上から当てて、体の右側と下側をはっきり影にする（ピンクや肌に掛けても見える濃さ）
    "anime": {"OUTLINE_W": 0.0, "LINES": False, "SHADOW": (0.68, 0.64, 0.90, 1), "SHADOW_AT": 0.25,
              "KEY": (-0.55, -0.45, 0.7)},
    "line": {"OUTLINE_W": 0.0012, "LINES": True, "SHADOW": (0.88, 0.84, 0.95, 1), "SHADOW_AT": 0.12, "KEY": None},
}
STYLE = globals().get("CHARAKURU_STYLE") or "anime"
OUTLINE_W = STYLES[STYLE]["OUTLINE_W"]   # 輪郭線の太さ（m、身長1.75m）。0 で線なし
LINES = STYLES[STYLE]["LINES"]           # 髪と服の内側の線（Freestyle）
SHADOW = STYLES[STYLE]["SHADOW"]         # 影の色（テクスチャに掛ける）
KEY = STYLES[STYLE]["KEY"]
SHADOW_AT = STYLES[STYLE]["SHADOW_AT"]   # 面と太陽の向きの内積がこれより小さいと影（0 で真横。大きいほど影が広い）
NO_SHADOW = ("Material_head",)  # 顔（頭のテクスチャ）は影なし
LINE = (0.035, 0.035, 0.20, 1)  # 紺の線
SKIP = ("Eye",)             # 目・キャッチライトは元の unlit のまま


def _src_image(mat):
    return next((n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)


def cel_material(src, img, shadow=SHADOW):
    """影は「面の向き・太陽の向き」で決める（環境光の強さに左右されない。ポトケの cel_mat と同じ考え方）。
    太陽の向きは LightDir ノードに入れる（set_light_dir）。"""
    m = bpy.data.materials.new(src.name + "_Cel")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    ldir = nt.nodes.new("ShaderNodeCombineXYZ")
    ldir.name = ldir.label = "LightDir"
    ldir.inputs[0].default_value, ldir.inputs[1].default_value, ldir.inputs[2].default_value = (0.3, -0.6, 0.75)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = shadow
    ramp.color_ramp.elements[1].position = SHADOW_AT
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    emit = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(ldir.outputs[0], dot.inputs[1])
    nt.links.new(dot.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(tex.outputs["Color"], mix.inputs[1])
    nt.links.new(ramp.outputs["Color"], mix.inputs[2])
    nt.links.new(mix.outputs[0], emit.inputs["Color"])
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    return m


def set_light_dir(light_ob):
    """光の向き（光が来る方向）を、このファイルのセル材質の LightDir に入れる。STYLE に KEY があればそちらを使う。"""
    from mathutils import Vector
    d = Vector(KEY).normalized() if KEY else (light_ob.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    for m in bpy.data.materials:
        if m.name.split(".")[0].endswith("_Cel") and m.use_nodes and "LightDir" in m.node_tree.nodes:   # 読み込むと .001 が付く
            n = m.node_tree.nodes["LightDir"]
            n.inputs[0].default_value, n.inputs[1].default_value, n.inputs[2].default_value = d


def outline_material():
    m = bpy.data.materials.get("CharakuruOutline") or bpy.data.materials.new("CharakuruOutline")
    m.use_nodes = True
    m.use_backface_culling = True     # 表側を消して、裏返しの殻の縁だけを線として見せる
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = LINE
    nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def make_cel(scene, outline_w=OUTLINE_W):
    tex_dir = globals().get("CEL_TEX_DIR", "")
    done = {}
    line = outline_material()
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        for slot in ob.material_slots:
            src = slot.material
            if not src or src.name.startswith(SKIP) or src.name.endswith("_Cel") or src == line:
                continue
            if src.name not in done:
                img = _src_image(src)
                flat_face = src.name in NO_SHADOW
                flat = os.path.join(tex_dir, src.name + ".png") if tex_dir else ""
                if flat and os.path.exists(flat):
                    img = bpy.data.images.load(flat, check_existing=True)
                    img.reload()
                done[src.name] = cel_material(src, img, (1, 1, 1, 1) if flat_face else SHADOW)
            slot.material = done[src.name]
        if outline_w > 0 and "Outline" not in ob.modifiers:
            n = len(ob.material_slots)
            ob.data.materials.append(line)
            sol = ob.modifiers.new("Outline", "SOLIDIFY")   # アーマチュアで曲げたあとに殻をかぶせる
            sol.thickness = outline_w
            sol.offset = 1.0
            sol.use_flip_normals = True
            sol.use_rim = False
            sol.material_offset = n
    return list(done)


def freestyle_lines(scene, objects, thickness=1.2):
    """髪や服の内側の線（Freestyle、紺）。顔は縫い目に線が出るので objects に入れない。描画は約10倍遅くなる。"""
    col = bpy.data.collections.get("CharakuruLines") or bpy.data.collections.new("CharakuruLines")
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    for o in objects:
        if col not in o.users_collection:
            col.objects.link(o)
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 1.0          # potoke.py は 3.0 にしている（太すぎる）
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = 2.2
    for other in fs.linesets:                  # ほかの線（ポトケ用など）は描かない
        other.show_render = other.name == "CharakuruLines"
    ls = fs.linesets.get("CharakuruLines") or fs.linesets.new("CharakuruLines")
    ls.show_render = True
    ls.select_by_visibility = True
    # 外側の輪郭は殻（Outline）が描く。Freestyle で輪郭も拾うと、殻の縁と交互に出て点線になる
    ls.select_silhouette, ls.select_border, ls.select_crease = False, False, True
    ls.select_by_collection, ls.collection, ls.collection_negation = True, col, "INCLUSIVE"
    ls.linestyle.color = LINE[:3]
    ls.linestyle.use_length_min, ls.linestyle.length_min = True, 12.0   # 短い線のごみを消す
    ls.linestyle.use_chaining = True
    ls.linestyle.thickness = thickness
    return col


def anime_world(scene):
    """確認用シーンの背景（白）。影は LightDir で決めるので、環境光は見た目に効かない。"""
    w = scene.world or bpy.data.worlds.new("CharakuruWorld")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    lp = nt.nodes.new("ShaderNodeLightPath")
    cam_bg, amb = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
    cam_bg.inputs[1].default_value, amb.inputs[1].default_value = 1.0, 0.15
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(amb.outputs[0], mix.inputs[1])
    nt.links.new(cam_bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
