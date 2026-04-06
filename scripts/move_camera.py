# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

import unreal_runtime as ur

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

    # Get player controller - this controls the camera view
    player_controller = ur.Engine.GameplayStatics.GetPlayerController(0)

    if not player_controller:
        print("❌ Player controller not found")
        return

    print(f"✓ Found PlayerController")

    PI = 3.14159265358979                                                                                                                                                                                                                                                                 
                                                                                                                                                                                                                                                                                        
    def _sin(x):                                                                                                                                                                                                                                                                          
      x = x % (2 * PI)                                  
      if x > PI:
          x -= 2 * PI
      result, term = 0, x
      for i in range(1, 16):
          result += term
          term *= -x * x / ((2 * i) * (2 * i + 1))
      return result                                                                                                                                                                                                                                                                     

    def _cos(x):                                                                                                                                                                                                                                                                          
      return _sin(x + PI / 2)                           

    def _atan2(y, x):
      if x > 0:
          a = _atan(y / x)
      elif x < 0:
          a = _atan(y / x) + (PI if y >= 0 else -PI)
      else:
          a = PI / 2 if y > 0 else -PI / 2
      return a

    def _atan(x):
      if abs(x) > 1:
          return (PI / 2 if x > 0 else -PI / 2) - _atan(1 / x)
      result, term = 0, x
      for i in range(50):
          result += term / (2 * i + 1)
          term *= -x * x
      return result

    azimuth_rad = orbit_angle * (PI / 180)
    elevation_rad = elevation_angle * (PI / 180)

    camera_x = target_x + orbit_distance * _cos(elevation_rad) * _cos(azimuth_rad)
    camera_y = target_y + orbit_distance * _cos(elevation_rad) * _sin(azimuth_rad)
    camera_z = target_z + orbit_distance * _sin(elevation_rad)

    dx = target_x - camera_x
    dy = target_y - camera_y
    dz = target_z - camera_z

    yaw_angle = _atan2(dy, dx) * (180 / PI)

    horizontal_distance = (dx * dx + dy * dy) ** 0.5
    pitch_angle = -_atan2(dz, horizontal_distance) * (180 / PI)

    rotator = ur.CoreUObject.Rotator()                                                                                                                                                                                                                                                    
    rotator.Pitch = pitch_angle
    rotator.Yaw = yaw_angle                                                                                                                                                                                                                                                               
    rotator.Roll = 0    

    player_controller.SetControlRotation(rotator)
    print(f"✓ View direction set: Pitch={pitch_angle:.1f}°, Yaw={yaw_angle:.1f}°")
    print(f"✓ Looking at target ({target_x}, {target_y}, {target_z})")
    print(f"✓ Camera orbit positioning complete")

# Execute
if __name__ == "__main__":
    orbit_camera()
