#!/usr/bin/env python3
"""
Reusable WebSocket client utility for Unreal Engine testing
"""

import asyncio
import websockets
import websocket
import json
import threading
import time
import pprint
from datetime import datetime
from typing import Optional, Dict, Any, Callable

class AsyncWebSocketClient:
    """Async WebSocket client for modern testing"""

    def __init__(self, uri: str = "ws://localhost:9002",
                 max_size: int = 100 * 1024 * 1024,  # 100MB limit - much larger
                 timeout: Optional[float] = None):  # None means no timeout - wait indefinitely
        self.uri = uri
        self.websocket = None
        self.max_size = max_size
        self.timeout = timeout
        # Import TemplateLoader - handle both package and script execution
        try:
            from .template_loader import TemplateLoader
        except ImportError:
            from template_loader import TemplateLoader

        self._template_loader = TemplateLoader()

    async def connect(self):
        """Connect to WebSocket server"""
        try:
            # Set connection parameters to handle large messages
            self.websocket = await websockets.connect(
                self.uri,
                max_size=self.max_size,
                ping_interval=30,  # Longer ping interval for large transfers
                ping_timeout=20
            )
            print(f"✅ Connected to {self.uri}")
            print(f"📏 Max message size: {self.max_size / (1024*1024):.1f}MB")
            if self.timeout is not None:
                print(f"⏱️  Response timeout: {self.timeout}s")
            else:
                print("⏱️  Response timeout: None (wait indefinitely)")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to {self.uri}: {e}")
            return False

    async def send_command(self, command: str, params: Dict[str, Any] = None) -> Optional[Dict]:
        """Send a command using JSON-RPC 2.0 and return parsed response"""
        if not self.websocket:
            raise RuntimeError("Not connected")

        if params is None:
            params = {}

        # Build JSON-RPC payload
        request_id = int(time.time() * 1000)
        message = {
            "jsonrpc": "2.0",
            "method": command,
            "params": params,
            "id": request_id,
        }

        try:
            await self.websocket.send(json.dumps(message))

            print(f"⏳ Waiting for response to '{command}' command (id={request_id})…")
            # Wait for response with or without timeout
            if self.timeout is not None:
                response = await asyncio.wait_for(
                    self.websocket.recv(),
                    timeout=self.timeout,
                )
            else:
                # No timeout - wait indefinitely
                response = await self.websocket.recv()

            return self._parse_response(response)

        except asyncio.TimeoutError:
            print(f"⏰ Timeout waiting for response to '{command}' command")
            print(f"   Response took longer than {self.timeout}s")
            return {"status": "timeout", "error": "Response timeout"}
        except websockets.exceptions.ConnectionClosed:
            print(f"🔌 Connection closed while waiting for '{command}' response")
            return {"status": "connection_closed", "error": "Connection closed"}
        except Exception as e:
            print(f"❌ Error sending command '{command}': {e}")
            return {"status": "error", "error": str(e)}

    async def send_python_exec(self, code: str, is_save: bool = False) -> Optional[Dict]:
        """Send Python execution command"""
        return await self.send_command("python_exec", {"code": code, "is_save": is_save})

    async def send_python_exec_with_data(self, code: str, data: str = None, is_save: bool = False) -> Optional[Dict]:
        """Send Python execution command with binary data (Base64 encoded)"""
        params = {"code": code, "is_save": is_save}
        if data:
            params["data"] = data
        return await self.send_command("python_exec_with_data", params)

    async def send_template(self, template_name: str, **params) -> Optional[Dict]:
        """Send command defined by JSON template name (now JSON-RPC aware).

        Example::
            await client.send_template("voxel_exec", voxel_cmd="reset_world")
        """
        payload = self._template_loader.build_command(template_name, **params)

        # If template already contains full JSON-RPC structure, send as-is.
        if payload.get("jsonrpc") == "2.0" and "method" in payload:
            if not self.websocket:
                raise RuntimeError("Not connected")
            await self.websocket.send(json.dumps(payload))
            try:
                if self.timeout is not None:
                    response = await asyncio.wait_for(self.websocket.recv(), timeout=self.timeout)
                else:
                    response = await self.websocket.recv()
                return self._parse_response(response)
            except Exception as e:
                print(f"❌ Error sending template '{template_name}': {e}")
                return None

        # Otherwise fall back to constructing JSON-RPC from method/params pattern
        if "method" not in payload:
            raise ValueError(f"Template '{template_name}' must contain a 'method' field")

        method = payload.pop("method")
        # Anything left in payload is treated as params
        return await self.send_command(method, payload)

    async def close(self):
        """Close connection"""
        if self.websocket:
            await self.websocket.close()

    def _parse_response(self, response) -> Optional[Dict]:
        """Parse WebSocket response - accepts full responses without truncation"""
        try:
            # Handle bytes response with length prefix
            if isinstance(response, bytes) and len(response) > 4:
                json_data = response[4:].decode('utf-8')
            elif isinstance(response, str):
                json_data = response
            else:
                json_data = response.decode('utf-8') if isinstance(response, bytes) else str(response)

            # Show response size info
            response_size = len(json_data)
            if response_size > 1024 * 1024:  # > 1MB
                print(f"📦 Received large response: {response_size / (1024*1024):.2f}MB")
            elif response_size > 1024:  # > 1KB
                print(f"📦 Received response: {response_size / 1024:.1f}KB")
            else:
                print(f"📦 Received response: {response_size} bytes")

            # Parse complete JSON response
            return json.loads(json_data)

        except json.JSONDecodeError as e:
            print(f"❌ JSON decode error: {e}")
            print(f"Response length: {len(response) if hasattr(response, '__len__') else 'unknown'}")
            return {"status": "json_error", "error": str(e)}
        except Exception as e:
            print(f"❌ Error parsing response: {e}")
            print(f"Response type: {type(response)}")
            if hasattr(response, '__len__'):
                print(f"Response length: {len(response)}")
            return {"status": "parse_error", "error": str(e)}

    def set_timeout(self, timeout: Optional[float]):
        """Update response timeout"""
        self.timeout = timeout
        if timeout is not None:
            print(f"⏱️  Response timeout updated to {timeout}s")
        else:
            print("⏱️  Response timeout updated to None (wait indefinitely)")

    def set_max_size(self, max_size: int):
        """Update maximum message size"""
        self.max_size = max_size
        print(f"📏 Max message size updated to {max_size / (1024*1024):.1f}MB")

    # Texture operations
    async def create_texture(self, name: str, width: int, height: int, format: str = "BGRA8") -> bool:
        """Create a new texture in the data channel system

        Args:
            name: Name for the texture
            width: Texture width
            height: Texture height
            format: Pixel format (BGRA8, RGBA8, etc.)

        Returns:
            True if texture was created successfully
        """
        try:
            params = {
                "name": name,
                "width": width,
                "height": height,
                "format": format
            }
            response = await self.send_command("create_texture", params)

            if not response:
                print(f"❌ No response from server for texture creation")
                return False

            # Check response
            if 'result' in response:
                result = response['result']
                if result.get('status') == 'success':
                    print(f"✅ Texture created: {name} ({width}x{height}, {format})")
                    return True

            error_msg = response.get('error', {}).get('message', 'Unknown error')
            print(f"❌ Texture creation failed: {error_msg}")
            return False

        except Exception as e:
            print(f"❌ Error creating texture: {e}")
            return False

    async def update_texture(self, name: str, data: bytes = None, base64_data: str = None) -> bool:
        """Update texture data in the data channel system

        Args:
            name: Name of the texture to update
            data: Raw texture data as bytes (will be converted to base64)
            base64_data: Pre-encoded base64 texture data

        Returns:
            True if texture was updated successfully
        """
        try:
            import base64
            params = {"name": name}

            if data:
                # Encode raw data to base64
                encoded_data = base64.b64encode(data).decode('ascii')
                params["data"] = encoded_data
            elif base64_data:
                params["data"] = base64_data
            else:
                print(f"⚠️  No data provided for texture update")
                return False

            response = await self.send_command("update_texture", params)

            if not response:
                print(f"❌ No response from server for texture update")
                return False

            # Check response
            if 'result' in response:
                result = response['result']
                if result.get('status') == 'success':
                    print(f"✅ Texture updated: {name}")
                    return True

            error_msg = response.get('error', {}).get('message', 'Unknown error')
            print(f"❌ Texture update failed: {error_msg}")
            return False

        except Exception as e:
            print(f"❌ Error updating texture: {e}")
            return False

    async def get_texture_info(self, name: str) -> Optional[Dict]:
        """Get information about a texture in the data channel system

        Args:
            name: Name of the texture

        Returns:
            Dictionary with texture information or None if failed
        """
        try:
            response = await self.send_command("get_texture_info", {"name": name})

            if not response:
                print(f"❌ No response from server for texture info")
                return None

            # Check response
            if 'result' in response:
                result = response['result']
                if result.get('status') == 'success':
                    print(f"✅ Retrieved texture info for: {name}")
                    return result

            error_msg = response.get('error', {}).get('message', 'Unknown error')
            print(f"❌ Failed to get texture info: {error_msg}")
            return None

        except Exception as e:
            print(f"❌ Error getting texture info: {e}")
            return None

    async def update_texture_from_file(self, name: str, file_path: str) -> bool:
        """Update texture from an image file

        Args:
            name: Name of the texture to update
            file_path: Path to the image file (PNG, JPG, etc.)

        Returns:
            True if texture was updated successfully
        """
        try:
            from pathlib import Path
            path = Path(file_path)
            if not path.exists():
                print(f"❌ File not found: {file_path}")
                return False

            # Read file content
            with open(file_path, 'rb') as f:
                file_content = f.read()

            print(f"📄 Loading texture from: {file_path} ({len(file_content):,} bytes)")

            # Update texture with file data
            return await self.update_texture(name, data=file_content)

        except Exception as e:
            print(f"❌ Error reading texture file: {e}")
            return False

    async def list_textures(self) -> Optional[list]:
        """List all textures in the data channel system

        Returns:
            List of texture names or None if failed
        """
        try:
            response = await self.send_command("list_textures", {})

            if not response:
                print(f"❌ No response from server for texture list")
                return None

            # Check response
            if 'result' in response:
                result = response['result']
                if result.get('status') == 'success':
                    textures = result.get('textures', [])
                    print(f"✅ Found {len(textures)} textures")
                    return textures

            error_msg = response.get('error', {}).get('message', 'Unknown error')
            print(f"❌ Failed to list textures: {error_msg}")
            return None

        except Exception as e:
            print(f"❌ Error listing textures: {e}")
            return None

class SyncWebSocketClient:
    """Synchronous WebSocket client for interactive testing"""

    def __init__(self, uri: str = "ws://127.0.0.1:9002"):
        self.uri = uri
        self.ws = None
        self.connected = False
        self.message_count = 0
        self.last_response = None

    def on_message(self, ws, message):
        """Handle incoming message"""
        self.message_count += 1
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        try:
            parsed = json.loads(message)
            self.last_response = parsed
            print(f"[{timestamp}] ✅ Received #{self.message_count}:")
            self._print_response(parsed)
        except Exception:
            print(f"[{timestamp}] 📝 Raw Message #{self.message_count}: {message}")
            self.last_response = message

    def on_error(self, ws, error):
        print(f"❌ WebSocket Error: {error}")

    def on_close(self, ws, close_status_code, close_msg):
        print(f"🔌 Connection Closed (Code: {close_status_code}, Message: {close_msg})")
        self.connected = False

    def on_open(self, ws):
        print(f"🔗 Connected to {self.uri}!")
        self.connected = True

    def connect(self, timeout: int = 3) -> bool:
        """Connect to WebSocket server"""
        self.ws = websocket.WebSocketApp(
            self.uri,
            on_open=self.on_open,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )

        # Run in background thread
        thread = threading.Thread(target=self.ws.run_forever, daemon=True)
        thread.start()

        # Wait for connection
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.connected:
                return True
            time.sleep(0.1)

        return False

    def send_command(self, command: str, params: Dict = None, is_save: bool = False, wait_time: float = 0.5) -> bool:
        """Send command to server using JSON-RPC 2.0"""
        if not self.connected:
            print("❌ Not connected to server")
            return False

        if params is None:
            params = {}

        if is_save:
            params["is_save"] = is_save

        request_id = int(time.time() * 1000)
        payload = {
            "jsonrpc": "2.0",
            "method": command,
            "params": params,
            "id": request_id,
        }

        try:
            message = json.dumps(payload)
            self.ws.send(message)

            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📤 Sent: {command} (id={request_id})")

            if wait_time > 0:
                time.sleep(wait_time)

            return True
        except Exception as e:
            print(f"❌ Failed to send command '{command}': {e}")
            return False

    def _print_response(self, response: Dict):
        """Print formatted response"""
        # Attempt to unwrap JSON-RPC for common operations
        payload = response
        if 'result' in response and isinstance(response['result'], dict):
            payload = response['result']

        if payload.get("command") == "screenshot" and payload.get("status") == "ok":
            filename = payload.get("filename", "Unknown")
            path = payload.get("path", "Unknown")
            print(f"📸 Screenshot saved as: {filename}")
            print(f"📁 Full path: {path}")
        else:
            pprint.pprint(response, width=100, depth=4)

def pretty_print_response(title: str, response_data: Dict):
    """Unified response printing function"""
    print(f"\n{title}")

    # If response is JSON-RPC wrapped, drill down to result section for analysis
    if 'result' in response_data and isinstance(response_data['result'], dict):
        inner = response_data['result']
    else:
        inner = response_data

    if inner.get('command') == 'python_exec':
        print("Response Summary:")
        print(f"  Status: {inner.get('status', 'unknown')}")
        print(f"  Execution Time: {inner.get('execution_time', 'unknown')}")
        print(f"  Python Initialized: {inner.get('python_initialized', 'unknown')}")

        result = inner.get('result', '')
        if result:
            print("\nPython Execution Result:")
            print("=" * 60)
            print(result)
            print("=" * 60)
        else:
            print("\nNo result output from Python execution.")

        if inner.get('status') != 'success':
            print(f"\nError occurred. Executed code was:")
            print(inner.get('code', 'No code available'))
    else:
        pprint.pprint(response_data, width=100, depth=4)
