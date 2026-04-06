# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

"""
Minimal example: Spawn a Sphere with Gravel Material
List of materials:
    {0: '<VST_MI_Gravel>', 1: '<VST_MI_MuddyLeaves>', 2: '<VST_MI_Wooden_Floor_2>', 3: '<VST_Gravel>', 4: '<VST_bark_19-2K>', 5: '<VST_gold-2K>', 6: '<VST_black_metal_3-2K>', 7: '<VST_metallic_blue-2K>', 8: '<VST_Grass_1>', 9: '<VST_Grass_2>', 10: '<VST_Grass_3>', 11: '<VST_ice_0002_2k_AuS5d3>', 12: '<VST_pavement_34-2K>', 13: '<VST_Stone_1>', 14: '<VST_Stone_2>', 15: '<VST_Stone_3>', 16: '<VST_Tile_Grey>', 17: '<VST_Tile_Red>', 18: '<VST_Tile_Green>', 19: '<VST_Wall_1>', 20: '<VST_Brick>', 21: '<VST_Wall_3>', 22: '<VST_Wooden_Floor_1>', 23: '<VST_Copper>', 24: '<VST_Blue>', 25: '<VST_White>', 26: '<VST_Sand>', 27: '<VST_Red>', 28: '<VST_Chartreuse>', 29: '<VST_Orange>', 30: '<VST_rose>', 31: '<VST_teal>', 32: '<VST_Black>', 33: '<VST_Glass>', 34: '<VST_Yellow>', 35: '<VST_AluminiumFoil>', 36: '<VST_BrickRed>', 37: '<VST_Violet>', 38: '<VST_Wood>', 39: '<VST_Concrete>', 40: '<VST_Green>'}
Center: (0, 0, 800)
Bbox: x:[-800, 800], y:[-800, 800], z:[0, 1600]
"""

import unreal_runtime as ur
from utils import create_transform, create_vector, get_world_setup

def main():
    print("=" * 60)
    print("Spawning Sphere with Gravel Material at (0, 0, 800)")
    print("=" * 60)

    # Get world setup with materials
    world, surface_type_array, default_layer = get_world_setup()

    # Get the gravel material (first element of the list)
    surface_type = surface_type_array[0]

    if not default_layer:
        print("❌ Failed to load default volume layer")
        return

    if surface_type:
        print(f"✓ Loaded gravel material")
    else:
        print("⚠ No surface type loaded, using default material")

    # Create sphere node with radius 500
    sphere_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakeSphereNode(
        500.0,  # radius
        create_transform((0, 0, 0))  # local transform
    )

    # Create cube node
    size = ur.CoreUObject.Vector()
    size.X = 1000.0
    size.Y = 1000.0
    size.Z = 1000.0
    cube_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakeCubeNode(
        size,
        0.0,  # roundness
        create_transform((0, 0, 0)) # local transform
    )

    # Create cylinder node
    cylinder_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakeCylinderNode(
        400.0,  # radius
        500.0,  # half height
        create_transform((0, 0, 0)) # local transform
    )

    # Create ellipsoid node
    ellipsoid_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakeEllipsoidNode(
        600.0,
        400.0,
        500.0,
        create_transform((0, 0, 0)) # local transform
    )

    # Create torus node
    torus_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakeTorusNode(
        500.0,
        150.0,
        create_transform((0, 0, 0)) # local transform
    )

    # Create pyramid node
    pyramid_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakePyramidNode(
        1000.0,
        800.0,
        0.0,
        True,
        create_transform((0, 0, 0)) # local transform
    )

    # Create plane node
    size = ur.CoreUObject.Vector()
    size.X = 1000.0
    size.Y = 1000.0
    size.Z = 1000.0
    plane_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakePlaneNode(
        size,
        100.0,
        create_transform((0, 0, 0)) # local transform
    )

    # Create hollow cylinder node
    hollow_cylinder_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakeHollowCylinderNode(
        500.0,
        100.0,
        500.0,
        create_transform((0, 0, 0)) # local transform
    )
    list_nodes = [cube_node, cylinder_node, ellipsoid_node, torus_node, pyramid_node, plane_node, hollow_cylinder_node]

    for index, node in enumerate(list_nodes):
        # Create stamp
        stamp = ur.Voxel.VoxelShapeStampRef()

        ur.Voxel.VoxelBooleanTreeShape_K2.MakeBooleanTreeStamp(
            stamp,
            [node],
            ur.Voxel.EVoxelBooleanOperation.Union,
            10.0,  # operation_smoothness
            surface_type,  # gravel material
            default_layer,
            ur.Voxel.EVoxelVolumeBlendMode.Additive,
            [],  # additional_layers
            create_transform((0, 0, 0)),  # stamp transform
            ur.Voxel.EVoxelStampBehavior.AffectAll,
            0,  # priority
            100.0,  # smoothness
            ur.Voxel.VoxelMetadataOverrides(),
            ur.CoreUObject.Int32Interval(0, 32),
            False,  # disable_stamp_selection
            True,  # apply_on_void
            1.0  # bounds_extension
        )

        print(f"✓ Created stamp")

        # Spawn actor at (index, 0, 800)
        actor = world.SpawnActorEx(
            ur.Voxel.VoxelStampActor,
            create_transform((index*500, 0, 800))
        )

        if actor:
            actor.SetStamp(stamp)
            actor.UpdateStamp()
            print(f"✓ Spawned sphere at (0, 0, 800)")
        else:
            print(f"❌ Failed to spawn actor")

    print("=" * 60)
    print("Done!")
    print("=" * 60)


if __name__ == "__main__":
    main()
