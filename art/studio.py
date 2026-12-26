"""Builds, paints and lights voxel scenes in Blender, then renders them as see-through layers.

The camera looks into the picture: x runs right, y runs away from us and z runs up.
"""

import math
import os
import random

import bpy
import numpy as np
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

KINDS = ("paint", "glow", "metal", "glass", "leaf", "water", "cloud", "smooth")
MATERIALS: dict[tuple, bpy.types.Material] = {}


def rgb(value):
    return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5)) if isinstance(value, str) else tuple(value)


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def shade(color, amount):
    return tuple(min(255, c * amount) for c in rgb(color))


def linear(color):
    return tuple(c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb(color))


def scatter(seed):
    return random.Random(seed)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS.clear()


def material(kind="paint", texel=0.25, power=1.15, bevel=0.0):
    """Paint is stored cube by cube. `texel` is the size of the small squares that texture each face."""
    key = (kind, texel, power, bevel)
    if key in MATERIALS:
        return MATERIALS[key]
    made = bpy.data.materials.new(str(key))
    made.use_nodes = True
    tree = made.node_tree
    add, join = tree.nodes.new, tree.links.new
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    paint = add("ShaderNodeAttribute")
    paint.attribute_name = "paint"
    color = paint.outputs["Color"]
    if kind in ("paint", "leaf", "metal"):
        spot, face, back = add("ShaderNodeTexCoord"), add("ShaderNodeNewGeometry"), add("ShaderNodeVectorMath")
        back.operation = "MULTIPLY_ADD"  # step just inside the face, so squares never flicker
        join(face.outputs["Normal"], back.inputs[0])
        back.inputs[1].default_value = (-0.02,) * 3
        join(spot.outputs["Object"], back.inputs[2])
        size, cell, noise, span, tint = (add("ShaderNodeVectorMath"), add("ShaderNodeVectorMath"), add("ShaderNodeTexWhiteNoise"), add("ShaderNodeMapRange"), add("ShaderNodeVectorMath"))
        size.operation, cell.operation, tint.operation = "SCALE", "FLOOR", "SCALE"
        size.inputs["Scale"].default_value = 1 / texel
        join(back.outputs[0], size.inputs[0])
        join(size.outputs[0], cell.inputs[0])
        join(cell.outputs[0], noise.inputs["Vector"])
        join(noise.outputs["Value"], span.inputs["Value"])
        span.inputs["To Min"].default_value, span.inputs["To Max"].default_value = 0.8, 1.14
        join(color, tint.inputs[0])
        join(span.outputs["Result"], tint.inputs["Scale"])
        color = tint.outputs[0]
    if kind == "glow":  # light only, so bright colours stay rich
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    else:
        join(color, shader.inputs["Base Color"])
    shader.inputs["Specular IOR Level"].default_value = 0.2
    shader.inputs["Roughness"].default_value = 0.85
    if kind == "glow":
        join(color, shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = power
    elif kind == "metal":
        shader.inputs["Metallic"].default_value, shader.inputs["Roughness"].default_value = 0.75, 0.32
    elif kind == "glass":
        shader.inputs["Metallic"].default_value, shader.inputs["Roughness"].default_value = 0.35, 0.08
        shader.inputs["Specular IOR Level"].default_value = 0.9
        join(color, shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 0.15
    elif kind == "water":
        shader.inputs["Roughness"].default_value = 0.12
        join(color, shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 0.35
    elif kind == "leaf":
        shader.inputs["Subsurface Weight"].default_value = 0.35
        shader.inputs["Subsurface Radius"].default_value = (0.8, 0.5, 0.3)
    elif kind == "cloud":
        shader.inputs["Subsurface Weight"].default_value = 0.4
        shader.inputs["Subsurface Radius"].default_value = (1.0, 0.8, 0.9)
        shader.inputs["Subsurface Scale"].default_value = 1.5
        shader.inputs["Emission Color"].default_value = (*linear("#c9c4ff"), 1)
        shader.inputs["Emission Strength"].default_value = 0.3
    if bevel:
        soft = add("ShaderNodeBevel")
        soft.samples = 4
        soft.inputs["Radius"].default_value = bevel
        join(soft.outputs[0], shader.inputs["Normal"])
    MATERIALS[key] = made
    return made


def place(thing, parent=None):
    bpy.context.scene.collection.objects.link(thing)
    if parent:
        thing.parent = parent
    return thing


def group(at=(0, 0, 0), turn=0.0, scale=1.0):
    holder = place(bpy.data.objects.new("group", None))
    holder.location, holder.scale = at, (scale,) * 3
    holder.rotation_euler = Euler((0, 0, math.radians(turn)))
    return holder


SIDES = [
    ((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
    ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
    ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
    ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
    ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
    ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))),
]


def quads(corners, paint, which, parent, texel, power, bevel):
    """One mesh from numpy arrays of quads: (n, 4, 3) corners, (n, 3) paint and (n,) kinds."""
    count = len(corners)
    mesh = bpy.data.meshes.new("cubes")
    mesh.vertices.add(count * 4)
    mesh.vertices.foreach_set("co", corners.astype(np.float32).ravel())
    mesh.loops.add(count * 4)
    mesh.loops.foreach_set("vertex_index", np.arange(count * 4, dtype=np.int32))
    mesh.polygons.add(count)
    mesh.polygons.foreach_set("loop_start", np.arange(0, count * 4, 4, dtype=np.int32))
    for kind in KINDS:
        mesh.materials.append(material(kind, texel, power, bevel if kind in ("paint", "metal") else 0))
    mesh.polygons.foreach_set("material_index", which.astype(np.int32))
    layer = mesh.color_attributes.new("paint", "FLOAT_COLOR", "CORNER")
    whole = np.ones((count, 4), np.float32)
    whole[:, :3] = paint
    layer.data.foreach_set("color", np.repeat(whole, 4, axis=0).ravel())
    mesh.update(calc_edges=True)
    return place(bpy.data.objects.new("cubes", mesh), parent)


def to_linear(colors):
    c = np.clip(np.asarray(colors, np.float32) / 255, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def cubes(scene, parent=None, power=1.15, bevel=0.06, turn=True, texel=0.34):
    """Turns a voxel scene into one mesh, keeping only the faces that show."""
    spots = np.array(list(scene.cubes), np.int32)
    paint = to_linear([v[0] for v in scene.cubes.values()])
    which = np.array([KINDS.index(v[1]) for v in scene.cubes.values()], np.int32)
    low = spots.min(0) - 1
    grid = np.zeros(spots.max(0) - low + 2, bool)
    at = spots - low
    grid[at[:, 0], at[:, 1], at[:, 2]] = True
    corners, colors, kinds = [], [], []
    for step, square in SIDES:
        beside = at + step
        open_ = ~grid[beside[:, 0], beside[:, 1], beside[:, 2]]
        corners.append(spots[open_][:, None, :] + np.array(square)[None])
        colors.append(paint[open_])
        kinds.append(which[open_])
    corners = np.concatenate(corners).astype(np.float64)
    corners[..., 1] *= -1  # y comes towards us
    made = quads(corners, np.concatenate(colors), np.concatenate(kinds), parent, texel, power, bevel)
    if turn:
        made.rotation_euler.z = -math.pi / 4
    return made


def bricks(boxes, parent=None, texel=0.19, lean=0.0, bevel=0.04, power=1.15):
    """Boxes of (centre, size, colour[, kind]) of any size, as one mesh.

    `lean` pushes far things to the right, which turns the right side of every box towards us.
    """
    centre = np.array([b[0] for b in boxes], np.float64)
    size = np.array([b[1] if isinstance(b[1], tuple) else (b[1],) * 3 for b in boxes], np.float64)
    paint = to_linear([rgb(b[2]) for b in boxes])
    which = np.array([KINDS.index(b[3]) if len(b) > 3 else 0 for b in boxes], np.int32)
    corners = np.concatenate([centre[:, None] + (np.array(square)[None] - 0.5) * size[:, None] for _, square in SIDES])
    corners[..., 0] += lean * corners[..., 1]
    return quads(corners, np.tile(paint, (6, 1)), np.tile(which, 6), parent, texel, power, bevel)


def solid(corners, faces, color, parent=None, soft=0.0, kind="smooth", texel=0.3):
    """One hard-edged shape in one colour. `soft` rounds its edges so they catch the light."""
    mesh = bpy.data.meshes.new("solid")
    mesh.from_pydata([tuple(c) for c in corners], [], faces)
    mesh.materials.append(material(kind, texel))
    layer = mesh.color_attributes.new("paint", "FLOAT_COLOR", "CORNER")
    layer.data.foreach_set("color", np.tile((*linear(color), 1.0), len(mesh.loops)).astype(np.float32))
    made = place(bpy.data.objects.new("solid", mesh), parent)
    if soft:
        edge = made.modifiers.new("soft", "BEVEL")
        edge.width, edge.segments, edge.limit_method, edge.angle_limit = soft, 2, "ANGLE", 0.5
    return made


class Sculpt:
    """Smooth shapes that are turned into small cubes at the end, so round things stay voxels."""

    def __init__(self):
        self.parts = []

    def _keep(self, made, color, kind, parent):
        self.parts.append((place(made, parent), rgb(color), kind))
        return made

    def tube(self, points, radii, color, parent=None, kind="paint"):
        """A tube through some points, as thick at each as `radii` says. Taper to 0 for a spike."""
        curve = bpy.data.curves.new("tube", "CURVE")
        curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = "3D", 1, 2, True
        line = curve.splines.new("NURBS")
        line.points.add(len(points) - 1)
        for spot, at, radius in zip(line.points, points, radii):
            spot.co, spot.radius = (*at, 1), max(radius, 0.001)
        line.use_endpoint_u, line.order_u, line.resolution_u = True, min(3, len(points)), 5
        return self._keep(bpy.data.objects.new("tube", curve), color, kind, parent)

    def ball(self, at, size, color, parent=None, turn=(0, 0, 0), kind="paint"):
        import bmesh

        mesh, shape = bpy.data.meshes.new("ball"), bmesh.new()
        bmesh.ops.create_uvsphere(shape, u_segments=20, v_segments=14, radius=1)
        shape.to_mesh(mesh)
        shape.free()
        made = bpy.data.objects.new("ball", mesh)
        made.location, made.scale = at, size if isinstance(size, tuple) else (size,) * 3
        made.rotation_euler = Euler([math.radians(a) for a in turn])
        return self._keep(made, color, kind, parent)

    def slab(self, at, size, color, parent=None, turn=(0, 0, 0), round_=0.1, kind="paint"):
        mesh = bpy.data.meshes.new("slab")
        corners = [(x * size[0] / 2, y * size[1] / 2, z * size[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        mesh.from_pydata(corners, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        made = bpy.data.objects.new("slab", mesh)
        made.location, made.rotation_euler = at, Euler([math.radians(a) for a in turn])
        if round_:
            soft = made.modifiers.new("soft", "BEVEL")
            soft.width, soft.segments = round_, 3
        return self._keep(made, color, kind, parent)

    def carve(self, cube, seed=1, grain=0.035, power=1.0, bevel=0.0, turn=0.0):
        """Fills every shape with cubes of one size and removes the smooth originals.

        `turn` is the angle of the cube grid, so a figure's cubes can face the way it does.
        """
        bpy.context.view_layer.update()
        graph, pick, found = bpy.context.evaluated_depsgraph_get(), scatter(seed), {}
        facing = Euler((0, 0, math.radians(turn))).to_matrix().to_4x4()
        for made, color, kind in self.parts:
            solid = made.evaluated_get(graph)
            mesh = solid.to_mesh()
            world = facing.inverted() @ solid.matrix_world
            corners = [world @ v.co for v in mesh.vertices]
            tree = BVHTree.FromPolygons(corners, [tuple(p.vertices) for p in mesh.polygons])
            low = [math.floor(min(c[i] for c in corners) / cube) for i in range(3)]
            high = [math.ceil(max(c[i] for c in corners) / cube) for i in range(3)]
            flip = 1 if world.determinant() > 0 else -1
            for x in range(low[0], high[0] + 1):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        point = Vector(((x + 0.5) * cube, (y + 0.5) * cube, (z + 0.5) * cube))
                        near, normal, _, far = tree.find_nearest(point, cube * 40)
                        if near is None:
                            continue
                        if (point - near).dot(normal) * flip < 0 or far < cube * 0.28:
                            found[x, -y - 1, z] = (tuple(c * (1 + pick.uniform(-grain, grain)) for c in color), kind)
            solid.to_mesh_clear()
        for made, *_ in self.parts:
            bpy.data.objects.remove(made)
        self.parts = []

        class Cubes:
            cubes = found

        made = cubes(Cubes, None, power, bevel, turn=False, texel=2.0)
        made.scale = (cube,) * 3
        made.rotation_euler.z = math.radians(turn)
        return made


def sun(toward, color, strength, soft=8):
    lamp = bpy.data.lights.new("sun", "SUN")
    lamp.energy, lamp.color, lamp.angle = strength, linear(color), math.radians(soft)
    made = place(bpy.data.objects.new("sun", lamp))
    made.rotation_euler = Vector(toward).to_track_quat("-Z", "Y").to_euler()


def daybreak(warm=4.6, cool=0.9, rim=3.0, sky=0.62, tone="#6f9bea"):
    """Low golden sun from the right, a bright edge from the sun behind, and blue sky everywhere else."""
    sun((-1.0, 0.42, -0.62), "#ffc98c", warm, 2.5)
    sun((-0.25, -1.0, -0.42), "#ffe9b0", rim, 3)
    sun((0.9, 0.8, -0.8), "#8fbcff", cool, 25)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value, back.inputs[1].default_value = (*linear(tone), 1), sky
    bpy.context.scene.world = world


def shoot(width, height, middle, wide, lift=8.0, samples=64, lens=0.0, turn=0.0):
    """Renders `wide` units across at `middle`, looking down by `lift` degrees.

    With `lens` the picture has perspective, seen from that many units away.
    """
    scene = bpy.context.scene
    eye = bpy.data.cameras.new("eye")
    eye.clip_end = 20000
    far = lens or 3000
    if lens:
        eye.sensor_fit, eye.angle = "HORIZONTAL", 2 * math.atan(wide / 2 / lens)
    else:
        eye.type, eye.ortho_scale = "ORTHO", wide * max(1, height / width)
    camera = place(bpy.data.objects.new("eye", eye))
    tilt, spin = math.radians(lift), math.radians(turn)
    camera.location = Vector(middle) + Vector((math.sin(spin) * -math.cos(tilt), -math.cos(spin) * math.cos(tilt), math.sin(tilt))) * far
    camera.rotation_euler = Euler((math.pi / 2 - tilt, 0, -spin))
    scene.camera = camera
    scene.render.engine, scene.cycles.samples = "CYCLES", samples
    scene.cycles.use_denoising, scene.cycles.max_bounces = True, 5
    scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, 0.03
    scene.cycles.sample_clamp_indirect = 4
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.35
    scene.render.filepath = f"/tmp/levelup-shot-{os.getpid()}.png"
    bpy.ops.render.render(write_still=True)
    return Image.open(scene.render.filepath).convert("RGBA")
