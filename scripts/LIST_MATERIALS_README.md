# Material Listing Script

This script queries the Unreal Engine environment to get a list of all available materials (surface types) that can be used for voxel objects.

## Usage

### Option 1: Run with the runner (Recommended)

```bash
cd /storage/home/fbordes/VoxelCodeBench2
python scripts/runner.py scripts/list_materials.py
```

This will connect to the Unreal Engine WebSocket server and execute the script.

### Option 2: Run directly (requires Unreal Engine connection)

```bash
cd /storage/home/fbordes/VoxelCodeBench2
python scripts/list_materials.py
```

Note: This requires the `unreal_runtime` module to be available, which only works when connected to Unreal Engine.

## Example Output

```
======================================================================
VOXELCODEBENCH AVAILABLE MATERIALS
======================================================================

✓ Connected to Unreal Engine world

✓ Found 1 VoxelWorld actor(s)
✓ Using VoxelWorld: VoxelWorld_0

✓ MegaMaterial: test_mega_material

✓ Found 34 available materials

----------------------------------------------------------------------
MATERIAL LIST
----------------------------------------------------------------------

  [ 0] VST_MI_Gravel
  [ 1] VST_MI_MuddyLeaves
  [ 2] VST_MI_Wooden_Floor_2
  [ 3] VST_Gravel
  [ 4] VST_bark_19-2K
  [ 5] VST_gold-2K
  ...
  [33] VST_Glass

----------------------------------------------------------------------
PYTHON DICTIONARY FORMAT
----------------------------------------------------------------------

materials = {
    0: '<VST_MI_Gravel>',
    1: '<VST_MI_MuddyLeaves>',
    2: '<VST_MI_Wooden_Floor_2>',
    ...
    33: '<VST_Glass>'
}

----------------------------------------------------------------------
USAGE EXAMPLE
----------------------------------------------------------------------

# In your VoxelCodeBench script:
from utils import get_world_setup

world, surface_type_array, default_layer = get_world_setup()

# Access materials by index:
gravel_material = surface_type_array[0]  # <VST_MI_Gravel>
grass_material = surface_type_array[8]   # <VST_Grass_1>
glass_material = surface_type_array[33]  # <VST_Glass>

======================================================================
✅ Successfully listed 34 materials!
======================================================================
```

## What It Does

The script:
1. Connects to the Unreal Engine world
2. Finds the VoxelWorld actor in the scene
3. Retrieves the MegaMaterial from the VoxelWorld
4. Extracts all surface types (materials) from the MegaMaterial
5. Displays them in multiple formats:
   - Indexed list
   - Python dictionary (for copy-paste)
   - Usage examples

## Requirements

- Unreal Engine must be running with VoxelCodeBench scene loaded
- The scene must have a VoxelWorld actor
- The VoxelWorld must have a MegaMaterial assigned
- WebSocket connection to Unreal Engine (port 9002 by default)

## Troubleshooting

### Error: "No VoxelWorld actors found"

**Solution**: Make sure the Unreal Engine scene has a VoxelWorld actor. Load the VoxelCodeBench scene properly.

### Error: "VoxelWorld has no MegaMaterial assigned"

**Solution**: The VoxelWorld needs a MegaMaterial that defines the surface types. Check the VoxelWorld properties in Unreal Engine.

### Connection errors

**Solution**: Make sure:
1. Unreal Engine is running
2. The Pixel Streaming plugin is active
3. The WebSocket server is running on port 9002
4. No firewall is blocking the connection

## Using Materials in Your Code

Once you know the material indices, you can use them in your VoxelCodeBench scripts:

```python
from utils import get_world_setup

# Get the materials
world, surface_type_array, default_layer = get_world_setup()

# Use specific materials
gravel = surface_type_array[0]    # Gravel texture
gold = surface_type_array[5]      # Gold metallic
grass = surface_type_array[8]     # Grass texture
glass = surface_type_array[33]    # Transparent glass

# Apply to a voxel shape
sphere_node = ur.Voxel.VoxelBooleanTreeShape_K2.MakeSphereNode(
    500.0,  # radius
    create_transform((0, 0, 800))
)

stamp = ur.Voxel.VoxelShapeStampRef()
ur.Voxel.VoxelBooleanTreeShape_K2.MakeBooleanTreeStamp(
    stamp,
    [sphere_node],
    ur.Voxel.EVoxelBooleanOperation.Union,
    10.0,
    gold,  # Use gold material
    default_layer,
    # ... other parameters
)
```

## Related Files

- `api/api_voxelcodebench/utils.py` - Helper functions including `get_world_setup()`
- `api/api_voxelcodebench/all.py` - Complete examples showing material usage
- `scripts/runner.py` - Runner script for executing code in Unreal Engine
