"""Builds and lights scenes in Blender, then renders them small so they become pixel art.

The camera looks into the picture: x runs right, y runs away from us and z runs up.
"""

import math
import random

import bpy
import numpy as np
from mathutils import Euler, Vector
from PIL import Image

from voxel import rgb


def linear(color):
    if isinstance(color, str):
        color = rgb(color)
    return tuple((c / 255 / 12.92) if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in color)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS.clear()


MATERIALS = {}


def material(color, glow=0.0):
    key = (color, glow)
    if key not in MATERIALS:
        made = bpy.data.materials.new(str(key))
        made.use_nodes = True
        nodes = made.node_tree.nodes
        shader = nodes.get("Principled BSDF") or next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        if color is None:  # painted cube by cube
            paint = nodes.new("ShaderNodeAttribute")
            paint.attribute_name = "paint"
            made.node_tree.links.new(paint.outputs["Color"], shader.inputs["Base Color"])
            made.node_tree.links.new(paint.outputs["Color"], shader.inputs["Emission Color"])
        else:
            shader.inputs["Base Color"].default_value = (*linear(color), 1)
            shader.inputs["Emission Color"].default_value = (*linear(color), 1)
        shader.inputs["Emission Strength"].default_value = glow
        shader.inputs["Roughness"].default_value = 0.85
        shader.inputs["Specular IOR Level"].default_value = 0.15
        MATERIALS[key] = made
    return MATERIALS[key]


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


def tube(points, radii, color, parent=None, glow=0.0, flat=1.0):
    """A smooth tube through some points, as thick at each as `radii` says. Taper to 0 for a spike."""
    curve = bpy.data.curves.new("tube", "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = "3D", 1, 3, True
    line = curve.splines.new("NURBS")
    line.points.add(len(points) - 1)
    for spot, at, radius in zip(line.points, points, radii):
        spot.co, spot.radius = (*at, 1), max(radius, 0.001)
    line.use_endpoint_u, line.order_u, line.resolution_u = True, min(3, len(points)), 6
    curve.materials.append(material(color, glow))
    return place(bpy.data.objects.new("tube", curve), parent)


def ball(at, size, color, parent=None, turn=(0, 0, 0), glow=0.0):
    mesh = bpy.data.meshes.new("ball")
    import bmesh

    shape = bmesh.new()
    bmesh.ops.create_uvsphere(shape, u_segments=24, v_segments=16, radius=1)
    for face in shape.faces:
        face.smooth = True
    shape.to_mesh(mesh)
    shape.free()
    mesh.materials.append(material(color, glow))
    made = place(bpy.data.objects.new("ball", mesh), parent)
    made.location, made.scale = at, size if isinstance(size, tuple) else (size,) * 3
    made.rotation_euler = Euler([math.radians(a) for a in turn])
    return made


def slab(at, size, color, parent=None, turn=(0, 0, 0), round_=0.1, glow=0.0):
    """A box with softened edges, centred on `at`."""
    mesh = bpy.data.meshes.new("slab")
    corners = [(x * size[0] / 2, y * size[1] / 2, z * size[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    mesh.from_pydata(corners, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mesh.materials.append(material(color, glow))
    made = place(bpy.data.objects.new("slab", mesh), parent)
    made.location, made.rotation_euler = at, Euler([math.radians(a) for a in turn])
    if round_:
        soft = made.modifiers.new("soft", "BEVEL")
        soft.width, soft.segments = round_, 3
    return made


SIDES = [
    ((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
    ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
    ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
    ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
    ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
    ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))),
]


def cubes(scene, parent=None, glow=1.0):
    """Turns a voxel scene into one mesh, seen corner on, keeping only the faces that show."""
    corners, faces, paint, which = [], [], [], []
    for (x, y, z), (color, glows) in scene.cubes.items():
        shade = (*linear(tuple(max(0, min(255, c)) for c in color)), 1)
        for (dx, dy, dz), square in SIDES:
            if (x + dx, y + dy, z + dz) in scene.cubes:
                continue
            start = len(corners)
            corners += [(x + a, -y - b, z + c) for a, b, c in square]
            faces.append((start, start + 1, start + 2, start + 3))
            paint += shade * 4
            which.append(int(glows))
    mesh = bpy.data.meshes.new("cubes")
    mesh.from_pydata(corners, [], faces)
    layer = mesh.color_attributes.new("paint", "FLOAT_COLOR", "CORNER")
    layer.data.foreach_set("color", paint)
    mesh.materials.append(material(None))
    mesh.materials.append(material(None, glow))
    mesh.polygons.foreach_set("material_index", which)
    made = place(bpy.data.objects.new("cubes", mesh), parent)
    made.rotation_euler.z = -math.pi / 4
    return made


def bricks(boxes, parent=None, round_=0.0, glow=0.0, lean=0.0):
    """Many boxes of (centre, size, colour) as one mesh. Much faster than one object each.

    `lean` pushes far things to the right, which turns the right side of every box towards us.
    """
    corners, faces, paint = [], [], []
    for (x, y, z), size, color in boxes:
        w, d, h = size if isinstance(size, tuple) else (size,) * 3
        shade = (*linear(color), 1)
        for _, square in SIDES:
            start = len(corners)
            corners += [(x + (a - 0.5) * w + lean * (y + (b - 0.5) * d), y + (b - 0.5) * d, z + (c - 0.5) * h) for a, b, c in square]
            faces.append((start, start + 1, start + 2, start + 3))
            paint += shade * 4
    mesh = bpy.data.meshes.new("bricks")
    mesh.from_pydata(corners, [], faces)
    mesh.color_attributes.new("paint", "FLOAT_COLOR", "CORNER").data.foreach_set("color", paint)
    mesh.materials.append(material(None, glow))
    made = place(bpy.data.objects.new("bricks", mesh), parent)
    if round_:
        weld = made.modifiers.new("weld", "WELD")
        weld.merge_threshold = 0.0005
        soft = made.modifiers.new("soft", "BEVEL")
        soft.width, soft.segments = round_, 1
    return made


def sun(toward, color, strength, soft=8):
    lamp = bpy.data.lights.new("sun", "SUN")
    lamp.energy, lamp.color, lamp.angle = strength, linear(color), math.radians(soft)
    made = place(bpy.data.objects.new("sun", lamp))
    made.rotation_euler = Vector(toward).to_track_quat("-Z", "Y").to_euler()


def moonlight(warm=5.0, cool=1.6, sky=0.75):
    """A low golden light from the right, a blue one from the left and a deep blue sky."""
    sun((-1.0, 0.35, -0.55), "#ffc27a", warm, 4)
    sun((0.9, 0.8, -0.9), "#7fb4ff", cool, 20)
    sun((0.1, -1.0, -0.5), "#fff0a8", warm * 0.7, 6)  # from the moon behind, for bright edges
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value, back.inputs[1].default_value = (*linear("#5a86e0"), 1), sky
    bpy.context.scene.world = world


def shoot(width, height, middle, wide, lift=12.0, samples=48):
    """Renders `wide` units across, looking slightly down by `lift` degrees."""
    scene = bpy.context.scene
    eye = bpy.data.cameras.new("eye")
    eye.type, eye.ortho_scale, eye.clip_end = "ORTHO", wide * max(1, height / width), 4000
    camera = place(bpy.data.objects.new("eye", eye))
    tilt = math.radians(lift)
    camera.location = Vector(middle) + Vector((0, -math.cos(tilt), math.sin(tilt))) * 1000
    camera.rotation_euler = Euler((math.pi / 2 - tilt, 0, 0))
    scene.camera = camera
    scene.render.engine, scene.cycles.samples = "CYCLES", samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces, scene.cycles.pixel_filter_type = 4, "BOX"
    scene.render.resolution_x, scene.render.resolution_y = width * 3, height * 3
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = "/tmp/levelup-shot.png"
    bpy.ops.render.render(write_still=True)
    return Image.open(scene.render.filepath).convert("RGBA")


def pixels(shot, colors=64, outline="#14123a", crisp=0.35):
    """Shrinks a render by three into hard-edged pixels with few colours and a dark outline."""
    big = np.asarray(shot, np.float32) / 255
    tall, wide = big.shape[0] // 3, big.shape[1] // 3
    cells = big[: tall * 3, : wide * 3].reshape(tall, 3, wide, 3, 4).transpose(0, 2, 1, 3, 4).reshape(tall, wide, 9, 4)
    solid = cells[..., 3:].sum(2)
    body = (cells[..., :3] * cells[..., 3:]).sum(2) / np.maximum(solid, 1e-6)
    # Lean towards the middle sample, so small details stay sharp.
    centre = cells[:, :, 4]
    body = np.where(centre[..., 3:] > 0.9, body * (1 - crisp) + centre[..., :3] * crisp, body)
    shown = solid[..., 0] > 4.5
    picture = np.dstack([np.clip(body, 0, 1) * 255, shown * 255]).astype(np.uint8)
    if outline:
        around = np.zeros_like(shown)
        around[1:] |= shown[:-1]
        around[:-1] |= shown[1:]
        around[:, 1:] |= shown[:, :-1]
        around[:, :-1] |= shown[:, 1:]
        picture[around & ~shown] = (*rgb(outline), 255)
        shown = shown | around
    flat = Image.fromarray(picture[..., :3]).quantize(colors, method=Image.Quantize.MAXCOVERAGE, kmeans=3, dither=0).convert("RGB")
    out = np.dstack([np.asarray(flat), shown * 255]).astype(np.uint8)
    out[~shown] = 0
    return Image.fromarray(out)


def scatter(seed):
    return random.Random(seed)
