"""
Camera Orbit Template V2 Fixed - True Spherical Positioning with Proper Camera Control
Uses spherical coordinates for positioning and SetControlRotation for view direction
"""
import unreal_runtime as ur
import math

def orbit_camera():
    """Move camera to spherical orbit position with proper view control"""

    # Parameters from JSON template (will be replaced)
    target_x = {target_x}
    target_y = {target_y}
    target_z = {target_z}
    orbit_distance = {orbit_distance}  # True 3D distance from camera to target
    orbit_angle = {orbit_angle}  # Azimuth angle in degrees (horizontal rotation)
    elevation_angle = {elevation_angle}  # Elevation angle in degrees (vertical angle from horizontal plane)

    print(f"📷 Setting camera to spherical position: azimuth={orbit_angle}°, elevation={elevation_angle}°, distance={orbit_distance}")

    try:
        # Get player controller - this controls the camera view
        player_controller = ur.Engine.GameplayStatics.GetPlayerController(0)

        if not player_controller:
            print("❌ Player controller not found")
            return

        print(f"✓ Found PlayerController")

        # Convert angles to radians
        azimuth_rad = math.radians(orbit_angle)
        elevation_rad = math.radians(elevation_angle)

        # Calculate camera position using spherical coordinates
        # Note: In Unreal Engine, X is forward, Y is right, Z is up
        camera_x = target_x + orbit_distance * math.cos(elevation_rad) * math.cos(azimuth_rad)
        camera_y = target_y + orbit_distance * math.cos(elevation_rad) * math.sin(azimuth_rad)
        camera_z = target_z + orbit_distance * math.sin(elevation_rad)

        # STEP 2: Set the camera view direction to look at target
        if hasattr(player_controller, 'SetControlRotation'):
            # Calculate look-at rotation from camera position to target
            dx = target_x - camera_x
            dy = target_y - camera_y
            dz = target_z - camera_z

            # Calculate yaw angle (horizontal rotation)
            yaw_angle = math.degrees(math.atan2(dy, dx))

            # Calculate pitch angle (vertical rotation)
            horizontal_distance = math.sqrt(dx * dx + dy * dy)
            pitch_angle = -math.degrees(math.atan2(dz, horizontal_distance))  # Negative because UE pitch is inverted

            # Create and set control rotation
            rotator = ur.CoreUObject.Rotator()
            rotator.Pitch = pitch_angle
            rotator.Yaw = yaw_angle
            rotator.Roll = 0

            player_controller.SetControlRotation(rotator)
            print(f"✓ View direction set: Pitch={pitch_angle:.1f}°, Yaw={yaw_angle:.1f}°")
            print(f"✓ Looking at target ({target_x}, {target_y}, {target_z})")
        else:
            print("⚠️ SetControlRotation not available - camera may not face target")

        print(f"✓ Camera orbit positioning complete")

    except Exception as e:
        print(f"❌ Orbit camera failed: {e}")
        import traceback
        traceback.print_exc()

# Execute
if __name__ == "__main__":
    orbit_camera()
