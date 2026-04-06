# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

"""
Test reload current level functionality.
Combines GetCurrentLevelName and OpenLevel to reload the current level.
WARNING: This will actually reload the level when executed!
"""
import unreal_runtime as ur

def get_player_controller():
    """Get player controller through GameMode"""
    try:
        game_mode = ur.Engine.GetGameMode()
        print(f"✅ Found GameMode: {game_mode}")

        world = ur.Engine.GetDefaultWorld()
        player_controllers = world.GetActorsOfClass(game_mode.DefaultPawnClass)

        if len(player_controllers) > 0:
            print(f"✅ Found player controller: {player_controllers[0]}")
            return player_controllers[0]
        else:
            print("❌ Player controller not found")
            return None
    except Exception as e:
        print(f"❌ Error getting player controller: {e}")
        return None

def test_reload_current_level():
    """Test reloading the current level"""
    print("=" * 60)
    print("Test: Reload Current Level")
    print("=" * 60)

    # Step 1: Get current level name
    print("\n1. Getting current level name...")
    current_level = ur.Engine.GameplayStatics.GetCurrentLevelName()
    print(f"   Current level: {current_level}")

    print(f"\n✓ Reloading level: {current_level}...")
    ur.Engine.GameplayStatics.OpenLevel(current_level, True, '')
    print("✓ Level reload command sent successfully")

def get_world_info():
    """Helper function to show world information before reload"""
    print("\n" + "=" * 60)
    print("Current World Information:")
    print("=" * 60)

    world = ur.Engine.GetDefaultWorld()
    print(f"World object: {world}")

    # Get all actors
    all_actors = world.GetActorsOfClass(ur.Engine.Actor)
    print(f"Total actors in world: {len(all_actors)}")

    print("=" * 60)

if __name__ == "__main__":
    # Show world info before reload
    get_world_info()

    # Test reload functionality
    test_reload_current_level()

    get_world_info()
