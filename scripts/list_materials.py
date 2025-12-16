#!/usr/bin/env python3
"""
List Available Materials from Unreal Engine Environment

This script queries the VoxelWorld in Unreal Engine to get the list of
all available materials (surface types) that can be used for voxel objects.

Usage:
    python scripts/list_materials.py

    # Or run directly with the runner:
    python scripts/runner.py scripts/list_materials.py
"""

import unreal_runtime as ur


def main():
    """Query and display all available materials from Unreal Engine"""

    print("=" * 70)
    print("VOXELCODEBENCH AVAILABLE MATERIALS")
    print("=" * 70)
    print()

    try:
        # Get the world
        world = ur.Engine.GetDefaultWorld()
        if not world:
            print("❌ Error: Could not get world")
            return

        print("✓ Connected to Unreal Engine world")
        print()

        # Get VoxelWorld actors
        actors = world.GetActorsOfClass(ur.Voxel.VoxelWorld)

        if len(actors) == 0:
            print("❌ Error: No VoxelWorld actors found in the scene")
            print("   Make sure the Unreal Engine scene has a VoxelWorld actor")
            return

        print(f"✓ Found {len(actors)} VoxelWorld actor(s)")

        # Get the first VoxelWorld actor
        voxel_world = actors[0]
        #print(f"✓ Using VoxelWorld: {voxel_world.GetName()}")
        print()

        # Get the MegaMaterial
        mega_mat = voxel_world.MegaMaterial

        if not mega_mat:
            print("❌ Error: VoxelWorld has no MegaMaterial assigned")
            print("   The MegaMaterial contains the surface type definitions")
            return

        #print(f"✓ MegaMaterial: {mega_mat.GetName()}")
        print()

        # Get surface types from MegaMaterial
        surface_types = ur.Voxel.VoxelSurfaceTypeBlueprintLibrary.GetSurfaceTypesFromMegaMaterial(mega_mat)
        print(surface_types)

        if not surface_types or len(surface_types) == 0:
            print("⚠️  Warning: No surface types found in MegaMaterial")
            return

        print(f"✓ Found {len(surface_types)} available materials")
        print()
        print("-" * 70)
        print("MATERIAL LIST")
        print("-" * 70)
        print()

        # Display materials in a nice format
        materials_dict = {}
        for index, surface_type in enumerate(surface_types):
            if surface_type:
                # Get the name of the surface type
                name = surface_type.GetName()
                materials_dict[index] = f"<{name}>"
                print(f"  [{index:2d}] {name}")

        print()
        print("-" * 70)
        print("PYTHON DICTIONARY FORMAT")
        print("-" * 70)
        print()
        print("materials = {")

        # Print in dictionary format for easy copy-paste
        for idx, name in materials_dict.items():
            comma = "," if idx < len(materials_dict) - 1 else ""
            print(f"    {idx}: '{name}'{comma}")

        print("}")
        print()

        print("-" * 70)
        print("USAGE EXAMPLE")
        print("-" * 70)
        print()
        print("# In your VoxelCodeBench script:")
        print("from utils import get_world_setup")
        print()
        print("world, surface_type_array, default_layer = get_world_setup()")
        print()
        print("# Access materials by index:")
        print(f"gravel_material = surface_type_array[0]  # {materials_dict.get(0, 'N/A')}")
        print(f"grass_material = surface_type_array[8]   # {materials_dict.get(8, 'N/A')}")
        print(f"glass_material = surface_type_array[33]  # {materials_dict.get(33, 'N/A')}")
        print()

        print("=" * 70)
        print(f"✅ Successfully listed {len(materials_dict)} materials!")
        print("=" * 70)

    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERROR")
        print("=" * 70)
        print(f"An error occurred: {str(e)}")
        print()
        print("Make sure:")
        print("  1. Unreal Engine is running with VoxelCodeBench scene loaded")
        print("  2. The scene has a VoxelWorld actor")
        print("  3. The VoxelWorld has a MegaMaterial assigned")
        print()
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
