# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

#!/usr/bin/env python3

import os
import sys

SEARCH_LINE = "from utils import create_transform, create_vector, get_world_setup"
SEARCH_LINE2 = "from utils import create_transform, get_world_setup"

REPLACEMENT = '''def create_transform(location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    """Create a transform with location, rotation and scale"""
    transform = ur.CoreUObject.Transform()
    # Set location
    vector = ur.CoreUObject.Vector()
    vector.X, vector.Y, vector.Z = location
    transform.Translation = vector
    # Set rotation using rotator -> quaternion conversion
    rotator = ur.CoreUObject.Rotator()
    rotator.Pitch, rotator.Yaw, rotator.Roll = rotation
    math_lib = ur.Engine.KismetMathLibrary
    quaternion = math_lib.Conv_RotatorToQuaternion(rotator)
    transform.Rotation = quaternion
    # Set scale
    scale_vector = ur.CoreUObject.Vector()
    scale_vector.X, scale_vector.Y, scale_vector.Z = scale
    transform.Scale3D = scale_vector
    return transform

def get_world_setup():
    """Get world, surface type, and default layer"""
    world = ur.Engine.GetDefaultWorld()
    try:
        default_layer = ur.StaticLoadObject(
            ur.Voxel.VoxelVolumeLayer,
            None,
            "/Voxel/Default/DefaultVolumeLayer.DefaultVolumeLayer"
        )
    except:
        default_layer = None
    surface_type_array = None
    try:
        actors = world.GetActorsOfClass(ur.Voxel.VoxelWorld)
        if len(actors) > 0:
            mega_mat = actors[0].MegaMaterial
            if mega_mat:
                surface_type_array = ur.Voxel.VoxelSurfaceTypeBlueprintLibrary.GetSurfaceTypesFromMegaMaterial(mega_mat)
                #if len(types) > 0:
                #    surface_type = types[10]
    except:
        pass
    return world, surface_type_array, default_layer

def create_vector(x, y, z):
    v = ur.CoreUObject.Vector()
    v.X = x
    v.Y = y
    v.Z = z
    return v

def get_surface_types_from_world(world):
    """Get surface types from VoxelWorld's MegaMaterial"""
    try:
        actors = world.GetActorsOfClass(ur.Voxel.VoxelWorld)
        if len(actors) == 0:
            return []

        vw = actors[0]
        mega_mat = vw.MegaMaterial

        if mega_mat is None:
            try:
                mega_mat = ur.StaticLoadObject(
                    ur.Voxel.VoxelMegaMaterial,
                    None,
                    "/Game/VoxelExamples/NaniteMaterials/Materials/test_mega_material.test_mega_material"
                )
                vw.MegaMaterial = mega_mat
            except:
                return []

        types = ur.Voxel.VoxelSurfaceTypeBlueprintLibrary.GetSurfaceTypesFromMegaMaterial(mega_mat)
        return types

    except Exception as e:
        return []

def orbit_camera(target_x, target_y, target_z, orbit_distance, orbit_angle, elevation_angle):
    """Move camera to spherical orbit position with working position and rotation"""

    # Parameters from JSON template (will be replaced)
    try:
        # Convert angles to radians
        azimuth_rad = math.radians(orbit_angle)
        elevation_rad = math.radians(elevation_angle)

        # Calculate camera position using spherical coordinates
        # Note: In Unreal Engine, X is forward, Y is right, Z is up
        camera_x = target_x + orbit_distance * math.cos(elevation_rad) * math.cos(azimuth_rad)
        camera_y = target_y + orbit_distance * math.cos(elevation_rad) * math.sin(azimuth_rad)
        camera_z = target_z + orbit_distance * math.sin(elevation_rad)

        # STEP 1: Set position using the PAWN (this works from original template)
        position_set = False

        # Get pawn directly like the original template does
        game_mode = ur.Engine.GetGameMode()
        world = ur.Engine.GetDefaultWorld()
        pawns = world.GetActorsOfClass(game_mode.DefaultPawnClass)

        if len(pawns) > 0:
            pawn = pawns[0]
            print(f"✓ Found pawn: {pawn}")

            # Create Transform for position
            Transform = ur.CoreUObject.Transform
            spawn_transform = Transform()

            # Set location
            vector = ur.CoreUObject.Vector()
            vector.X = camera_x
            vector.Y = camera_y
            vector.Z = camera_z
            spawn_transform.Translation = vector

            # Pawn rotation doesn't matter since we control view separately
            math_lib = ur.Engine.KismetMathLibrary
            rotation = math_lib.MakeRotator(0, 0, 0)
            quaternion = math_lib.Conv_RotatorToQuaternion(rotation)
            spawn_transform.Rotation = quaternion

            # Set scale
            scale = ur.CoreUObject.Vector()
            scale.X = 1
            scale.Y = 1
            scale.Z = 1
            spawn_transform.Scale3D = scale

            # Apply transform to pawn
            hit_result = ur.Engine.HitResult()
            pawn.K2_SetActorTransform(spawn_transform, False, hit_result, True)
            print(f"✅ Camera positioned at ({camera_x:.1f}, {camera_y:.1f}, {camera_z:.1f})")
            position_set = True
        else:
            print("❌ No pawn found")

        # STEP 2: Set rotation using the CONTROLLER (this works from V2 template)
        rotation_set = False

        # Get player controller for rotation control
        player_controller = ur.Engine.GameplayStatics.GetPlayerController(0)

        if player_controller and hasattr(player_controller, 'SetControlRotation'):
            # Calculate rotation to look at target from camera position
            dx = target_x - camera_x
            dy = target_y - camera_y
            dz = target_z - camera_z

            # Calculate yaw angle (horizontal rotation)
            yaw_angle = math.degrees(math.atan2(dy, dx))

            # Calculate pitch angle (vertical rotation)
            horizontal_distance = math.sqrt(dx * dx + dy * dy)
            pitch_angle = math.degrees(math.atan2(dz, horizontal_distance))  # UE pitch: positive looks down, negative looks up

            # Create and apply control rotation
            rotator = ur.CoreUObject.Rotator()
            rotator.Pitch = pitch_angle
            rotator.Yaw = yaw_angle
            rotator.Roll = 0

            # Apply the rotation to control the camera view
            player_controller.SetControlRotation(rotator)
            print(f"✅ Camera view set: Pitch={pitch_angle:.1f}°, Yaw={yaw_angle:.1f}°")
            print(f"✅ Looking at target ({target_x}, {target_y}, {target_z})")
            rotation_set = True
        else:
            print("⚠️ SetControlRotation not available")

        # Summary
        if position_set and rotation_set:
            print(f"✅ Camera fully configured at spherical position")
        elif position_set:
            print(f"⚠️ Position set but rotation may be incorrect")
        elif rotation_set:
            print(f"⚠️ Rotation set but position may be incorrect")
        else:
            print(f"❌ Failed to set camera position and rotation")

        print(f"✅ Spherical coords: distance={orbit_distance}, azimuth={orbit_angle}°, elevation={elevation_angle}°")

    except Exception as e:
        print(f"❌ Orbit camera failed: {e}")
        import traceback
        traceback.print_exc()'''

def in_place_replace(code):
    return code.replace(SEARCH_LINE, REPLACEMENT)

def process_file(filepath):
    """Process a single Python file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        if SEARCH_LINE in content:
            # Create backup
            backup_path = filepath + '.bak'
            with open(backup_path, 'w', encoding='utf-8') as f:
                f.write(content)

            # Replace the line
            new_content = content.replace(SEARCH_LINE, REPLACEMENT)

            # Write back
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)

            print(f"  ✓ Replaced in {filepath} (backup: {backup_path})")
            return True
    except Exception as e:
        print(f"  ✗ Error processing {filepath}: {e}")
        return False

    return False

def main():
    """Main function to process all Python files"""
    if len(sys.argv) < 2:
        print("Usage: python3 replace_imports.py <folder_path>")
        sys.exit(1)

    folder = sys.argv[1]

    if not os.path.isdir(folder):
        print(f"Error: Folder '{folder}' does not exist")
        sys.exit(1)

    count = 0
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                print(f"Processing: {filepath}")
                if process_file(filepath):
                    count += 1

    print(f"\nDone! Processed {count} file(s).")
    print("Original files backed up with .bak extension")

if __name__ == '__main__':
    main()
