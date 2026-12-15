"""Build and render the procedural Last Traveller camera smoke scene in Blender."""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


FPS = 30
END_FRAME = 180


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frame", type=int)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


def material(name: str, color: tuple[float, float, float, float], metallic=0.0, roughness=0.65):
    value = bpy.data.materials.new(name)
    value.diffuse_color = color
    value.use_nodes = True
    shader = value.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return value


def finish(obj, mat, bevel=0.0):
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Soft bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
    return obj


def cube(name, location, scale, mat, bevel=0.08):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, bevel)


def cylinder(name, location, radius, depth, mat, vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    return finish(obj, mat, 0.035)


def sphere(name, location, scale, mat, segments=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat)


def look_at(camera, target):
    constraint = camera.constraints.new("TRACK_TO")
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"


def keyframe(obj, path, frame, interpolation="BEZIER"):
    obj.keyframe_insert(data_path=path, frame=frame)


def build_scene(output: Path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Last Traveller Camera Smoke"
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = END_FRAME
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 25
    scene.render.filepath = str(output / "frames" / "frame_")
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("Dusk world")
    scene.world.color = (0.015, 0.025, 0.055)
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.012, 0.022, 0.052, 1)
    background.inputs["Strength"].default_value = 0.22
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass

    sand = material("Night sand", (0.105, 0.12, 0.15, 1), roughness=0.95)
    path_mat = material("Dust path", (0.27, 0.19, 0.12, 1), roughness=0.9)
    stone = material("Settlement stone", (0.18, 0.24, 0.29, 1), roughness=0.82)
    roof = material("Copper roofs", (0.38, 0.16, 0.08, 1), metallic=0.15, roughness=0.55)
    teal = material("Traveller teal", (0.03, 0.38, 0.42, 1), metallic=0.05, roughness=0.45)
    cloth = material("Traveller cloak", (0.11, 0.14, 0.24, 1), roughness=0.92)
    leather = material("Traveller leather", (0.24, 0.09, 0.035, 1), roughness=0.72)
    skin = material("Traveller face", (0.58, 0.31, 0.19, 1), roughness=0.78)
    gold = material("Lamp gold", (0.95, 0.41, 0.08, 1), metallic=0.2, roughness=0.3)
    window = material("Window glow", (1.0, 0.24, 0.035, 1), roughness=0.25)
    shader = window.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (1.0, 0.12, 0.015, 1)
    shader.inputs["Emission Strength"].default_value = 5.0

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=15, depth=0.3, location=(0, 0, -0.18))
    ground = bpy.context.object
    ground.name = "Complete circular set"
    finish(ground, sand)
    cube("Traveller path", (0, -0.2, 0.01), (1.1, 8.0, 0.05), path_mat, 0.12)

    for index, (x, y, height, rotation) in enumerate((
        (-4.8, 2.8, 1.5, 0.25), (4.6, 3.5, 1.9, -0.35),
        (-5.5, -3.2, 1.25, -0.2), (5.2, -2.6, 1.55, 0.4),
    )):
        house = cube(f"House {index + 1}", (x, y, height / 2), (1.25, 1.0, height / 2), stone, 0.12)
        house.rotation_euler.z = rotation
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.75, radius2=0.2, depth=1.05,
                                        location=(x, y, height + 0.48), rotation=(0, 0, rotation + math.pi / 4))
        finish(bpy.context.object, roof)
        cube(f"Window {index + 1}", (x, y - 1.015, height * 0.58), (0.28, 0.025, 0.34), window, 0.025)

    for index, angle in enumerate((0.15, 1.25, 2.35, 3.65, 4.8, 5.65)):
        radius = 10.8
        x, y = radius * math.cos(angle), radius * math.sin(angle)
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=2.4, radius2=0.15, depth=5.8,
                                        location=(x, y, 2.45), rotation=(0, 0, angle))
        finish(bpy.context.object, stone)

    for index, (x, y, size) in enumerate(((-2.8, -1.8, 0.55), (2.7, 1.2, 0.4), (3.3, -4.1, 0.7))):
        sphere(f"Rock {index + 1}", (x, y, size * 0.38), (size, size * 0.8, size * 0.55), stone, 8, 4)

    actor = bpy.data.objects.new("Traveller root", None)
    bpy.context.collection.objects.link(actor)
    actor.location = (-2.0, -0.2, 0)
    keyframe(actor, "location", 1)
    actor.location = (0, 0, 0)
    keyframe(actor, "location", 52)
    keyframe(actor, "location", END_FRAME)

    torso = cube("Traveller torso", (0, 0, 1.48), (0.48, 0.29, 0.58), teal, 0.14)
    cloak = cube("Traveller cloak", (0, 0.16, 1.38), (0.58, 0.17, 0.68), cloth, 0.12)
    head = sphere("Traveller head", (0, -0.01, 2.33), (0.34, 0.32, 0.39), skin)
    hood = cylinder("Traveller hood", (0, 0.04, 2.35), 0.46, 0.42, cloth, 12)
    hood.rotation_euler.x = math.pi / 2
    pack = cube("Traveller pack", (0, 0.38, 1.52), (0.39, 0.22, 0.48), leather, 0.08)
    belt = cube("Traveller belt", (0, -0.31, 1.27), (0.5, 0.05, 0.08), gold, 0.025)
    for obj in (torso, cloak, head, hood, pack, belt):
        obj.parent = actor

    legs = []
    for side in (-1, 1):
        leg = cylinder(f"Traveller leg {side}", (side * 0.22, 0, 0.68), 0.16, 0.82, cloth, 8)
        leg.parent = actor
        leg.rotation_euler.x = math.radians(16 * side)
        keyframe(leg, "rotation_euler", 1, "LINEAR")
        leg.rotation_euler.x = math.radians(-16 * side)
        keyframe(leg, "rotation_euler", 26, "LINEAR")
        leg.rotation_euler.x = 0
        keyframe(leg, "rotation_euler", 52, "LINEAR")
        legs.append(leg)
        boot = cube(f"Traveller boot {side}", (side * 0.22, -0.1, 0.18), (0.2, 0.31, 0.16), leather, 0.06)
        boot.parent = actor
        arm = cylinder(f"Traveller arm {side}", (side * 0.62, 0, 1.55), 0.13, 0.82, teal, 8)
        arm.parent = actor
        arm.rotation_euler.y = math.radians(18 * side)

    staff = cylinder("Traveller staff", (0.88, -0.04, 1.05), 0.055, 2.1, leather, 8)
    staff.parent = actor
    cylinder("Staff lamp", (0.88, -0.04, 2.11), 0.19, 0.34, gold, 10).parent = actor

    target = bpy.data.objects.new("Traveller camera target", None)
    bpy.context.collection.objects.link(target)
    target.location = (0, 0, 1.55)
    target.parent = actor

    orbit_rig = bpy.data.objects.new("Orbit rig", None)
    bpy.context.collection.objects.link(orbit_rig)
    orbit_camera_data = bpy.data.cameras.new("Orbit camera lens")
    orbit_camera = bpy.data.objects.new("Orbit camera", orbit_camera_data)
    bpy.context.collection.objects.link(orbit_camera)
    orbit_camera.parent = orbit_rig
    # Keep the camera inside the perimeter mountains throughout the full orbit.
    orbit_camera.location = (6.0, -6.0, 3.0)
    orbit_camera_data.lens = 48
    orbit_camera_data.dof.use_dof = True
    orbit_camera_data.dof.focus_object = target
    orbit_camera_data.dof.aperture_fstop = 4.0
    look_at(orbit_camera, target)
    orbit_rig.rotation_euler.z = 0
    keyframe(orbit_rig, "rotation_euler", 1, "LINEAR")
    orbit_rig.rotation_euler.z = math.tau
    keyframe(orbit_rig, "rotation_euler", 90, "LINEAR")

    dolly_data = bpy.data.cameras.new("Dolly camera lens")
    dolly = bpy.data.objects.new("Dolly camera", dolly_data)
    bpy.context.collection.objects.link(dolly)
    dolly.location = (6.8, -6.8, 3.0)
    dolly_data.lens = 52
    dolly_data.dof.use_dof = True
    dolly_data.dof.focus_object = target
    dolly_data.dof.aperture_fstop = 2.8
    look_at(dolly, target)
    keyframe(dolly, "location", 91)
    dolly.location = (3.0, -3.2, 2.15)
    keyframe(dolly, "location", 145)

    reveal_data = bpy.data.cameras.new("Reveal camera lens")
    reveal = bpy.data.objects.new("Reveal camera", reveal_data)
    bpy.context.collection.objects.link(reveal)
    reveal.location = (-9.8, -10.4, 5.6)
    reveal_data.lens = 36
    look_at(reveal, target)

    for name, frame, camera in (("01 orbit", 1, orbit_camera), ("02 dolly", 91, dolly), ("03 reveal", 146, reveal)):
        marker = scene.timeline_markers.new(name, frame=frame)
        marker.camera = camera
    scene.camera = orbit_camera

    bpy.ops.object.light_add(type="SUN", location=(1, -4, 8))
    sun = bpy.context.object
    sun.name = "Dusk key"
    sun.rotation_euler = (math.radians(32), math.radians(-18), math.radians(-35))
    sun.data.energy = 2.1
    sun.data.color = (1.0, 0.34, 0.12)
    sun.data.angle = math.radians(18)
    bpy.ops.object.light_add(type="AREA", location=(-3.5, -2.5, 5.8))
    fill = bpy.context.object
    fill.name = "Cool fill"
    fill.data.energy = 750
    fill.data.shape = "DISK"
    fill.data.size = 5.0
    fill.data.color = (0.08, 0.24, 1.0)
    fill.rotation_euler = (math.radians(18), 0, math.radians(-35))
    look_at(fill, target)
    bpy.ops.object.light_add(type="POINT", location=(0.88, -0.04, 2.2))
    lamp = bpy.context.object
    lamp.name = "Traveller practical"
    lamp.parent = actor
    lamp.data.energy = 90
    lamp.data.color = (1.0, 0.12, 0.02)
    lamp.data.shadow_soft_size = 1.0

    scene.frame_set(1)
    return scene


def main():
    args = arguments()
    output = args.output.resolve()
    (output / "frames").mkdir(parents=True, exist_ok=True)
    scene = build_scene(output)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "last-traveller-smoke.blend"))
    if args.frame is not None:
        scene.frame_set(args.frame)
        scene.render.filepath = str(output / f"frame-{args.frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
