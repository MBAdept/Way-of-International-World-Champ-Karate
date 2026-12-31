"""Stage (camera, light), sprite rendering and the 2D post process.

Every frame is rendered twice with Cycles:
  * beauty  - the lit character on a transparent film (super sampled)
  * aux     - flat emission pass that stores a part id and the camera depth
The post process turns the aux pass into ink lines (between parts and at depth
steps), adds a silhouette outline and scales the frame down to sprite size.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from kk_model import aux_material

PX_PER_M = 200.0            # final sprite scale
CANVAS_M = (3.0, 2.9)       # width / height of the rendered cell in metres
CANVAS_Z0 = -0.35           # world height at the bottom edge of the cell
TILT = 7.0                  # camera looks slightly down on the fighter
CAM_DIST = 20.0
INK = np.array([0.045, 0.05, 0.10])
# parts that share a group get no ink line between them
LINE_GROUP = np.arange(32)
LINE_GROUP[9] = 8       # chest skin == head / neck skin
LINE_GROUP[15] = 8      # eyes and brows are dark enough on their own
LINE_GROUP[16] = 8
LINE_GROUP[17] = 7      # both lapels
LINE_GROUP[18] = 6      # belt ends == belt
LINE_GROUP[19] = 8      # ears
# [a, b]: do two groups get a line where they meet?  Cloth that runs over the
# shoulder (yoke) goes over into jacket and sleeve without one.
LINE = ~np.eye(32, dtype=bool)
for _yoke, _sleeve in ((20, 2), (21, 3)):
    for _other in (1, _sleeve):
        LINE[_yoke, _other] = LINE[_other, _yoke] = False


class Stage:
    def __init__(self, char, ss=2, samples=40, px_per_m=PX_PER_M):
        self.char = char
        self.ss = ss
        self.px = px_per_m
        sc = self.scene = bpy.context.scene
        sc.render.engine = "CYCLES"
        cy = sc.cycles
        cy.device = "CPU"
        cy.samples = samples
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.03
        cy.use_denoising = True
        cy.denoiser = "OPENIMAGEDENOISE"
        cy.max_bounces = 4
        cy.diffuse_bounces = 2
        cy.glossy_bounces = 2
        cy.transparent_max_bounces = 4
        cy.caustics_reflective = False
        cy.caustics_refractive = False
        cy.pixel_filter_type = "BLACKMAN_HARRIS"
        cy.filter_width = 1.5
        sc.render.threads_mode = "AUTO"
        sc.render.film_transparent = True
        sc.render.use_persistent_data = True
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.image_settings.compression = 15
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0.0
        sc.view_settings.gamma = 1.0
        sc.display_settings.display_device = "sRGB"
        self.set_size(ss)

        # camera -------------------------------------------------------------
        cd = bpy.data.cameras.new("SpriteCam")
        cd.type = "ORTHO"
        cd.ortho_scale = max(CANVAS_M)
        cd.clip_start, cd.clip_end = 1.0, 60.0
        cam = self.cam = bpy.data.objects.new("SpriteCam", cd)
        sc.collection.objects.link(cam)
        t = math.radians(TILT)
        centre_z = CANVAS_Z0 + CANVAS_M[1] * 0.5
        # the cell is centred on (0, 0, centre_z) *as seen by the tilted camera*
        cam.location = Vector((0.0, 0.0, centre_z / math.cos(t))) + Vector((0.0, -math.cos(t), math.sin(t))) * CAM_DIST
        cam.rotation_euler = (math.radians(90.0) - t, 0.0, 0.0)
        sc.camera = cam

        # light --------------------------------------------------------------
        def sun(name, direction, strength, color, angle):
            ld = bpy.data.lights.new(name, "SUN")
            ld.energy = strength
            ld.color = color
            ld.angle = math.radians(angle)
            ob = bpy.data.objects.new(name, ld)
            sc.collection.objects.link(ob)
            d = Vector(direction).normalized()          # direction the light travels
            ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
            return ob

        # symmetric in X on purpose: the sprite is mirrored for the other facing
        sun("Key", (0.0, 0.42, -0.91), 2.75, (1.0, 0.96, 0.89), 12.0)     # from above
        sun("Front", (0.0, 0.94, -0.34), 0.10, (1.0, 0.98, 0.95), 30.0)    # soft frontal fill
        sun("RimA", (-0.80, -0.50, -0.34), 0.5, (0.80, 0.88, 1.0), 20.0)
        sun("RimB", (0.80, -0.50, -0.34), 0.5, (0.80, 0.88, 1.0), 20.0)
        sun("Bounce", (0.0, 0.25, 0.97), 0.20, (1.0, 0.82, 0.62), 60.0)

        w = bpy.data.worlds.new("SpriteWorld")
        w.use_nodes = True
        bg = w.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.50, 0.62, 0.92, 1.0)
        bg.inputs["Strength"].default_value = 0.21
        sc.world = w

        # invisible floor: contact shadows / occlusion and warm bounce on the feet
        me = bpy.data.meshes.new("Floor")
        s = 12.0
        me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        fl = self.floor = bpy.data.objects.new("Floor", me)
        sc.collection.objects.link(fl)
        fm = bpy.data.materials.new("kk_floor")
        fm.use_nodes = True
        fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.36, 0.30, 1.0)
        fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
        me.materials.append(fm)
        fl.visible_camera = False

    # -----------------------------------------------------------------------
    def set_size(self, ss):
        self.ss = ss
        self.w = int(round(CANVAS_M[0] * self.px))
        self.h = int(round(CANVAS_M[1] * self.px))
        self.scene.render.resolution_x = self.w * ss
        self.scene.render.resolution_y = self.h * ss

    def project(self, p):
        """World point -> pixel position in the final (down sampled) cell."""
        t = math.radians(TILT)
        x = (p[0] + CANVAS_M[0] * 0.5) * self.px
        up = p[2] * math.cos(t) + p[1] * math.sin(t)
        y = (CANVAS_Z0 + CANVAS_M[1] - up) * self.px
        return x, y

    def anchor(self):
        return self.project((0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    def _swap(self, aux):
        for ob in self.char["parts"]:
            me = ob.data
            if aux:
                ob["kk_keep"] = [m.name for m in me.materials]
                for i, pid in enumerate(ob["kk_ids"]):
                    me.materials[i] = aux_material(int(pid))
            else:
                for i, nm in enumerate(ob["kk_keep"]):
                    me.materials[i] = bpy.data.materials[nm]

    def render(self, path_prefix, floor_z=0.0):
        """<path_prefix>_a.png (part ids, depth) and _b.png (the picture)."""
        sc = self.scene
        self.floor.location.z = floor_z
        keep = (sc.cycles.samples, sc.cycles.use_denoising, sc.view_settings.view_transform,
                sc.cycles.filter_width, sc.cycles.use_adaptive_sampling)
        self._swap(True)
        sc.cycles.samples = 1
        sc.cycles.use_denoising = False
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.filter_width = 0.01
        sc.view_settings.view_transform = "Raw"
        sc.render.image_settings.color_depth = "16"
        sc.render.filepath = path_prefix + "_a.png"
        sc.render.use_border = False
        bpy.ops.render.render(write_still=True)
        self._swap(False)
        (sc.cycles.samples, sc.cycles.use_denoising, sc.view_settings.view_transform,
         sc.cycles.filter_width, sc.cycles.use_adaptive_sampling) = keep
        # the slow pass only where the fighter is
        ys, xs = np.where(_load(path_prefix + "_a.png", raw=True)[..., 3] > 0.0)
        w, h, m = self.w * self.ss, self.h * self.ss, 8
        sc.render.border_min_x, sc.render.border_max_x = max(xs.min() - m, 0) / w, min(xs.max() + 1 + m, w) / w
        sc.render.border_min_y, sc.render.border_max_y = max(h - ys.max() - 1 - m, 0) / h, min(h - ys.min() + m, h) / h
        sc.render.use_border = True
        sc.render.use_crop_to_border = False
        sc.render.image_settings.color_depth = "8"
        sc.render.filepath = path_prefix + "_b.png"
        bpy.ops.render.render(write_still=True)
        sc.render.use_border = False


# ---------------------------------------------------------------------------
# 2D post process (numpy only)
# ---------------------------------------------------------------------------
def _load(path, raw=False):
    img = bpy.data.images.load(path, check_existing=False)
    if raw:
        img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1].copy()      # top row first


def _dilate(m, r):
    """Dilate a float mask with a disc of radius r (max filter)."""
    out = m.copy()
    ri = int(math.ceil(r))
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            if dx * dx + dy * dy > r * r + 0.5 or (dx == 0 and dy == 0):
                continue
            sh = np.roll(np.roll(m, dy, axis=0), dx, axis=1)
            np.maximum(out, sh, out=out)
    return out


def _blur(m, n=1):
    for _ in range(n):
        m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5.0
    return m


def _down(img, ss):
    h, w, c = img.shape
    return img.reshape(h // ss, ss, w // ss, ss, c).mean(axis=(1, 3))


def postprocess(prefix, ss, outline=True, lines=True):
    """Combine <prefix>_b.png / <prefix>_a.png -> float RGBA array (straight alpha)."""
    b = _load(prefix + "_b.png")
    rgb = b[..., :3].astype(np.float64)
    alpha = b[..., 3].astype(np.float64)
    if os.path.exists(prefix + "_a.png") and lines:
        a = _load(prefix + "_a.png", raw=True)
        cov = a[..., 3] > 0.5
        pid = LINE_GROUP[np.clip(np.rint(a[..., 0] * 32.0).astype(np.int32), 0, 31)]
        pid[~cov] = 0
        depth = a[..., 1].astype(np.float64) * 10.0          # metres along the view axis
        depth[~cov] = 1e3
        edge = np.zeros(alpha.shape, dtype=np.float64)
        for axis in (0, 1):
            for sgn in (1, -1):
                pn = np.roll(pid, sgn, axis=axis)
                dn = np.roll(depth, sgn, axis=axis)
                both = cov & (pn > 0)
                # ink goes on the pixel that lies behind
                step = both & (dn < depth - 0.030)
                idl = both & LINE[pid, pn] & (dn <= depth + 1e-4)
                edge = np.maximum(edge, step.astype(np.float64))
                edge = np.maximum(edge, idl.astype(np.float64) * 0.85)
        edge = _dilate(edge, 1.0 * ss / 2.0)
        edge = np.clip(_blur(edge, 1) * 1.25, 0.0, 1.0)
        soft = np.stack([_blur(rgb[..., i], 2) for i in range(3)], axis=-1)
        ink = soft * 0.30 * np.array([0.80, 0.86, 1.10]) + INK * 0.4
        k = (edge * 0.82)[..., None]
        rgb = rgb * (1.0 - k) + ink * k
    if outline:
        solid = (alpha > 0.5).astype(np.float64)
        grown = _blur(_dilate(solid, 1.4 * ss), 1)
        out_a = np.maximum(alpha, grown)
        mix = np.where(out_a > 1e-6, alpha / np.maximum(out_a, 1e-6), 0.0)[..., None]
        rgb = rgb * mix + INK * (1.0 - mix)
        alpha = out_a
    prem = np.concatenate([rgb * alpha[..., None], alpha[..., None]], axis=-1)
    d = _down(prem, ss)
    al = d[..., 3]
    out = np.zeros_like(d)
    nz = al > 1e-5
    out[..., :3][nz] = d[..., :3][nz] / al[nz][:, None]
    out[..., 3] = al
    return np.clip(out, 0.0, 1.0)


def save_png(arr, path):
    from PIL import Image
    Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=True)
