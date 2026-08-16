"""StegoDecoder — Recover hidden messages from steganographed images.

Parses PNG chunks to find and decode the sTEG (steganography) chunk.
Educational security awareness demonstration.
"""

import struct
from typing import Dict, Optional, List


class StegoDecoder:
    """Decodes hidden messages from steganographed images."""
    
    PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
    STEGO_CHUNK_TYPE = b'sTEG'
    
    def __init__(self):
        self.schema_id = "stego_v1"
    
    def decode_message(self, input_path: str) -> Optional[str]:
        """Decode hidden message from a steganographed image.
        
        Args:
            input_path: Path to steganographed PNG file
            
        Returns:
            Decoded message string, or None if no valid payload found
        """
        # Read and parse PNG chunks (raw bytes)
        parsed = self._read_png_chunks(input_path)
        
        if not parsed["success"]:
            print(f"⚠️  Failed to read PNG: {parsed['error']}")
            return None
        
        chunks = parsed["chunks"]
        
        # Find sTEG chunk by scanning for chunk type at bytes 4-7
        stego_chunk_data = self._find_stego_chunk(chunks)
        
        if not stego_chunk_data:
            print("❌ No steganographed payload detected in this file (no sTEG chunk found)")
            return None
        
        # Decode the payload from the chunk data
        return self._decode_payload(stego_chunk_data)
    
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
                
                try:
                    chunk_length = struct.unpack('>I', data[offset:offset+4])[0]
                    
                    if offset + 12 + chunk_length > len(data):
                        break
                    
                    # Extract raw chunk (length + type + data + CRC)
                    raw_chunk = bytes(data[offset:offset+12+chunk_length])
                    chunks.append(raw_chunk)
                    
                    offset += 12 + chunk_length
                    
                except struct.error:
                    break
            
            return {"success": True, "chunks": [bytes(self.PNG_SIGNATURE)] + chunks}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _find_stego_chunk(self, chunks: List[bytes]) -> Optional[bytes]:
        """Find the sTEG chunk data (everything after type field)."""
        for i, raw_chunk in enumerate(chunks):
            if len(raw_chunk) < 8:
                continue
            
            # Check chunk type at bytes 4-7
            chunk_type = raw_chunk[4:8]
            
            if chunk_type == self.STEGO_CHUNK_TYPE or chunk_type == b'sTEG':
                # Return the payload part: skip length(4) + type(4), keep data+crc
                return raw_chunk[8:]
        
        return None
    
    def _decode_payload(self, chunk_data: bytes) -> Optional[str]:
        """Decode message from sTEG chunk data (payload + CRC)."""
        if len(chunk_data) < 6:  # Minimum: 1 byte payload + 4 byte CRC
            print("⚠️  Chunk data too short")
            return None
        
        try:
            import binascii
            
            # Extract message bytes and CRC
            crc_offset = len(chunk_data) - 4
            payload_with_hash = chunk_data[:crc_offset]
            stored_crc = struct.unpack('>I', chunk_data[crc_offset:crc_offset+4])[0]
            
            # Verify CRC (type + data)
            crc_data = self.STEGO_CHUNK_TYPE + payload_with_hash
            computed_crc = binascii.crc32(crc_data) & 0xFFFFFFFF
            
            if stored_crc != computed_crc:
                print(f"⚠️  CRC mismatch! File may be corrupted or tampered.")
                return None
            
            # Extract message (skip last byte which is hash)
            if len(payload_with_hash) < 2:
                print("⚠️  Empty payload")
                return None
            
            actual_message = payload_with_hash[:-1]  # Remove hash byte
            stored_hash = payload_with_hash[-1]
            computed_hash = self._calculate_payload_hash(actual_message)

            if stored_hash != computed_hash:
                print("⚠️  Payload hash mismatch! Data may be corrupted.")
                return None
            
            try:
                decoded = actual_message.decode('utf-8')
                if '\x00' in decoded or (not decoded.isprintable() and len(decoded) > 20):
                    print("⚠️  Payload contains non-printable characters (possible corruption)")
                    return None
                return decoded
            except UnicodeDecodeError as e:
                print(f"⚠️  Invalid UTF-8 data in payload: {e}")
                return None
        
        except Exception as e:
            print(f"❌ Failed to decode payload: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _calculate_payload_hash(self, payload: bytes) -> int:
        """Calculate a simple hash for the payload."""
        h = 0x5A
        for i, b in enumerate(payload):
            h ^= (b ^ ((i * 7) & 0xFF)) & 0xFF
        return h
    
    def analyze_entropy(self, input_path: str) -> Dict[str, float]:
        """Analyze entropy of the image to detect potential steganography."""
        with open(input_path, 'rb') as f:
            data = bytearray(f.read())
        
        if not self._is_png(data):
            return {"error": "Not a valid PNG"}
        
        import math
        byte_counts = [0] * 256
        for b in data:
            byte_counts[b] += 1
        
        total = len(data)
        overall_entropy = 0.0
        
        for count in byte_counts:
            if count > 0:
                p = count / total
                overall_entropy -= p * math.log2(p)
        
        # Calculate entropy of specific regions
        header_size = min(100, len(data) // 10)
        mid_start = len(data) // 3
        mid_end = 2 * len(data) // 3
        tail_size = min(100, len(data) // 10)
        
        regions = {
            "header": self._calculate_region_entropy(data[:header_size]),
            "middle": self._calculate_region_entropy(data[mid_start:mid_end]),
            "tail": self._calculate_region_entropy(data[-tail_size:])
        }
        
        return {
            "overall_entropy": overall_entropy,
            "regions": regions,
            "file_size": len(data)
        }
    
    def _is_png(self, data: bytes) -> bool:
        """Check if data starts with PNG signature."""
        return len(data) >= 8 and data[:8] == self.PNG_SIGNATURE
    
    def _calculate_region_entropy(self, data: bytes) -> float:
        """Calculate Shannon entropy for a byte sequence."""
        if not data:
            return 0.0
        
        import math
        byte_counts = [0] * 256
        for b in data:
            byte_counts[b] += 1
        
        total = len(data)
        entropy = 0.0
        
        for count in byte_counts:
            if count > 0:
                p = count / total
                entropy -= p * math.log2(p)
        
        return entropy


# Demo usage
if __name__ == "__main__":
    decoder = StegoDecoder()
    
    input_file = "stego_output.png"
    
    try:
        message = decoder.decode_message(input_file)
        
        if message:
            print(f"\n✅ Successfully decoded hidden message:")
            print(f"   Message: {message}")
            
            # Analyze entropy to show detection capability
            entropy_analysis = decoder.analyze_entropy(input_file)
            print(f"\n📊 Entropy Analysis:")
            print(f"   Overall entropy: {entropy_analysis['overall_entropy']:.4f} bits/byte")
            print(f"   File size: {entropy_analysis['file_size']} bytes")
        else:
            print("\n❌ No hidden message found (or file not steganographed)")
            
    except Exception as e:
        print(f"\n❌ Decoding failed: {e}")
        import traceback
        traceback.print_exc()
