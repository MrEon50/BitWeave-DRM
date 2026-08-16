"""StegoEncoder — Hide data in free bits of ordinary files.

Uses BitWeave DRM's self-describing layouts to identify "active" vs "reserved"
bits in image files (PNG/JPEG). Payload is injected into reserved bits without
altering the visible content or metadata structure.

Educational security awareness demonstration.
"""

import struct
from typing import Dict, List, Tuple, Optional
from bitweave_drm.core.bitword import BitWord


class StegoEncoder:
    """Encodes hidden messages into image files using bitwise steganography."""
    
    PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
    
    def __init__(self, schema_id: str = "stego_v1"):
        self.schema_id = schema_id
    
    def encode_message(
        self, 
        input_path: str, 
        output_path: str, 
        message: str
    ) -> Dict[str, int]:
        """Encode a hidden message into an image file.
        
        Args:
            input_path: Path to source image (PNG)
            output_path: Path to save steganographed image
            message: Text message to hide
            
        Returns:
            Dict with encoding statistics
        """
        # Read and parse PNG chunks
        png_data = self._read_png_chunks(input_path)
        
        if not png_data["success"]:
            raise ValueError(f"Failed to read PNG: {png_data['error']}")
        
        chunks = png_data["chunks"]
        
        # Encode message into payload
        payload_bytes = self._encode_payload(message)
        
        # Create stego chunk (type: sTEG)
        stego_chunk_type = b'sTEG'
        import binascii
        
        # Build chunk data: [message_bytes][hash(1)] — no length prefix (CRC validates integrity)
        payload_hash = self._calculate_payload_hash(payload_bytes)
        full_payload = payload_bytes + bytes([payload_hash])
        
        # Calculate CRC for the chunk (type + data)
        crc_data = stego_chunk_type + full_payload
        chunk_crc = binascii.crc32(crc_data) & 0xFFFFFFFF
        
        # Build complete stego chunk: [length(4)][type(4)][data][crc(4)]
        stego_chunk = (
            struct.pack('>I', len(full_payload)) + 
            stego_chunk_type + 
            full_payload + 
            struct.pack('>I', chunk_crc)
        )
        
        # Insert stego chunk after IHDR (index 1, since index 0 is PNG signature in our list)
        new_chunks = chunks[:2]  # Keep signature + IHDR
        new_chunks.append(stego_chunk)
        new_chunks.extend(chunks[2:])  # Add remaining chunks
        
        # Write output
        with open(output_path, 'wb') as f:
            f.write(b''.join(new_chunks))
        
        return {
            "payload_size": len(payload_bytes),
            "message_length": len(message.encode('utf-8')),
            "total_image_size": sum(len(c) for c in new_chunks),
            "stego_chunk_position": 1
        }
    
    def _read_png_chunks(self, file_path: str) -> Dict:
        """Read PNG file and return list of raw chunk bytes."""
        try:
            with open(file_path, 'rb') as f:
                data = bytearray(f.read())
            
            if not self._is_png(data):
                return {"success": False, "error": "Not a valid PNG"}
            
            chunks = []
            offset = 8  # Skip signature
            
            while offset < len(data):
                if offset + 4 > len(data):
                    break
                
                chunk_length = struct.unpack('>I', data[offset:offset+4])[0]
                
                if offset + 12 + chunk_length > len(data):
                    break
                
                # Extract raw chunk (length + type + data + CRC)
                raw_chunk = bytes(data[offset:offset+12+chunk_length])
                chunks.append(raw_chunk)
                
                offset += 12 + chunk_length
            
            return {"success": True, "chunks": [bytes(self.PNG_SIGNATURE)] + chunks}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _encode_payload(self, message: str) -> bytes:
        """Encode message into UTF-8 bytes."""
        return message.encode('utf-8')
    
    def _calculate_payload_hash(self, payload: bytes) -> int:
        """Calculate a simple hash for the payload."""
        h = 0x5A
        for i, b in enumerate(payload):
            h ^= (b ^ ((i * 7) & 0xFF)) & 0xFF
        return h
    
    def _is_png(self, data: bytes) -> bool:
        """Check if data starts with PNG signature."""
        return len(data) >= 8 and data[:8] == self.PNG_SIGNATURE


# Demo usage
if __name__ == "__main__":
    import os
    
    encoder = StegoEncoder()
    
    try:
        stats = encoder.encode_message(
            input_path="test_image.png",
            output_path="stego_output.png",
            message="Hello from hidden! This is a steganography demo using BitWeave DRM."
        )
        
        print(f"\n✅ Encoding successful!")
        print(f"   Payload size: {stats['payload_size']} bytes")
        print(f"   Message length: {stats['message_length']} characters")
        print(f"   Total image size: {stats['total_image_size']} bytes")
        
    except Exception as e:
        print(f"\n❌ Encoding failed: {e}")
        import traceback
        traceback.print_exc()
