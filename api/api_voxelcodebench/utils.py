# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

import unreal_runtime as ur

def create_transform(location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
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
