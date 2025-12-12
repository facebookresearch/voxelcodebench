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

    # print("\n1. Getting Game mode")
    # game_mode = ur.Engine.GameplayStatics.GetGameMode()
    # controller = ur.Engine.GameplayStatics.GetPlayerController(0)
    # pawn = get_player_controller()
    # controller.Possess(pawn)
    #print(f"   Current gamemode: {game_mode}")
    #print(f"   Current controller: {controller}")

    print(f"\n✓ Reloading level: {current_level}...")
    ur.Engine.GameplayStatics.OpenLevel(current_level, True, '')#, '?Game=/Game/Blueprints/GameMode/BP_PixelStream_GameMode.BP_PixelStream_GameMode_C')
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

    # Get player controller
    # game_mode = ur.Engine.GetGameMode()

    # print(f"Game Mode: {game_mode}")

    """
    pawns = world.GetActorsOfClass(game_mode.DefaultPawnClass)
    print(f"pawn length: {len(pawns)}")
    if len(pawns) > 0:
        pawn = pawns[0]
        if pawn:
            print(f"Player pawn: {pawn}")
            location = pawn.K2_GetActorLocation()
            print(f"Player location: ({location.X:.2f}, {location.Y:.2f}, {location.Z:.2f})")
    """
    print("=" * 60)

if __name__ == "__main__":
    # Show world info before reload
    get_world_info()

    # Test reload functionality
    test_reload_current_level()

    get_world_info()
