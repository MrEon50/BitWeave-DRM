#!/usr/bin/env python3
"""BitWeave Steganography Demo — Attack vs Defense Visualization.

This demo shows how steganography works using BitWeave DRM:
1. ATTACK: Hide a message in an image (stego encoder)
2. DEFENSE: Detect hidden payloads through entropy analysis (stego detector)

Educational security awareness demonstration.
"""

import os
import sys
import struct
from typing import Dict, Any

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from bitweave_drm.steganography.encoder import StegoEncoder
from bitweave_drm.steganography.decoder import StegoDecoder
from bitweave_drm.steganography.detector import StegoDetector


def create_test_png(output_path: str = "test_image.png"):
    """Create a test PNG image with enough space for steganography demo."""
    if os.path.exists(output_path):
        return output_path
    
    # Create a larger PNG (100x100 white pixels) with tEXt metadata chunk
    width, height = 100, 100
    
    # IHDR chunk data: Width(4), Height(4), BitDepth(1), ColorType(1), Compression(1), Filter(1), Interlace(1)
    ihdr_data = struct.pack('>II', width, height) + bytes([8, 2, 0, 0, 0])
    ihdr_crc = _calculate_chunk_crc(b'IHDR' + ihdr_data)
    
    # tEXt chunk data: "Comment\0This is a test image for steganography demo"
    text_key = b"Comment"
    text_value = b"This is a test image for BitWeave Steganography Demo - Educational Purpose Only"
    text_data = text_key + b'\x00' + text_value
    text_crc = _calculate_chunk_crc(b'tEXt' + text_data)
    
    # IDAT chunk (image data) — minimal compressed data for white image
    idat_data = b'\x78\x9c\x63\x00\x00\x00\x01\x00\x01'  # Minimal zlib compressed data
    idat_crc = _calculate_chunk_crc(b'IDAT' + idat_data)
    
    # IEND chunk (end of image)
    iend_crc = _calculate_chunk_crc(b'IEND')
    
    png_data = (
        b'\x89PNG\r\n\x1a\n'  # PNG Signature
        + struct.pack('>I', len(ihdr_data)) + b'IHDR' + ihdr_data + struct.pack('>I', ihdr_crc)  # IHDR chunk
        + struct.pack('>I', len(text_data)) + b'tEXt' + text_data + struct.pack('>I', text_crc)  # tEXt chunk (free space!)
        + struct.pack('>I', len(idat_data)) + b'IDAT' + idat_data + struct.pack('>I', idat_crc)  # IDAT chunk
        + struct.pack('>I', 0) + b'IEND' + struct.pack('>I', iend_crc)  # IEND chunk (zero-length data)
    )
    
    with open(output_path, 'wb') as f:
        f.write(png_data)
    
    return output_path

def _calculate_chunk_crc(chunk_type: bytes, chunk_data: bytes = b'') -> int:
    """Calculate CRC32 for a PNG chunk (simplified)."""
    import binascii
    data = chunk_type + chunk_data
    crc = binascii.crc32(data) & 0xFFFFFFFF
    return crc


def run_attack_phase(
    input_image: str, 
    message: str, 
    encoder: StegoEncoder
) -> Dict[str, Any]:
    """Phase 1: ATTACK — Hide a message in the image."""
    print("\n" + "="*70)
    print("🎯 PHASE 1: ATTACK — Hiding Message in Image")
    print("="*70)
    
    output_path = "stego_output.png"
    
    try:
        stats = encoder.encode_message(
            input_path=input_image,
            output_path=output_path,
            message=message
        )
        
        print(f"\n✅ Message successfully hidden!")
        print(f"   Original image: {input_image} ({os.path.getsize(input_image)} bytes)")
        print(f"   Steganographed: {output_path} ({os.path.getsize(output_path)} bytes)")
        print(f"   Hidden payload size: {stats['payload_size']} bytes")
        print(f"   Message length: {len(message)} characters")
        
        return {
            "success": True,
            "stats": stats,
            "output_file": output_path
        }
    
    except Exception as e:
        print(f"\n❌ Attack failed: {e}")
        return {"success": False, "error": str(e)}


def run_defense_phase(
    stego_image: str, 
    detector: StegoDetector,
    decoder: StegoDecoder
) -> Dict[str, Any]:
    """Phase 2: DEFENSE — Detect and recover hidden message."""
    print("\n" + "="*70)
    print("🛡️ PHASE 2: DEFENSE — Detecting Hidden Payload")
    print("="*70)
    
    # Run detector analysis
    detection_result = detector.scan_file(stego_image)
    
    print(f"\n📊 Detection Analysis:")
    print(f"   File size: {detection_result['file_size']} bytes")
    print(f"   Overall entropy: {detection_result['overall_entropy']:.4f} bits/byte")
    print(f"   Risk level: {detection_result['risk_level']}")
    
    if detection_result["anomalies_detected"]:
        print(f"\n⚠️  Anomalies detected ({len(detection_result['anomalies_detected'])}):")
        for i, anomaly in enumerate(detection_result["anomalies_detected"], 1):
            print(f"   {i}. [{anomaly['type']}]")
            print(f"      {anomaly['description']}")
    
    print(f"\n💡 Recommendation: {detection_result['recommendation']}")
    
    # Try to decode the hidden message (simulating successful detection)
    print("\n🔍 Attempting to recover hidden message...")
    try:
        message = decoder.decode_message(stego_image)
        
        if message:
            print(f"\n✅ Successfully recovered hidden message:")
            print(f"   '{message}'")
            
            return {
                "detection": detection_result,
                "decoded_message": message,
                "success": True
            }
        else:
            print("\n❌ No valid hidden message found (or file not steganographed)")
            return {
                "detection": detection_result,
                "decoded_message": None,
                "success": False
            }
    
    except Exception as e:
        print(f"\n❌ Decoding failed: {e}")
        return {"detection": detection_result, "decoded_message": None, "success": False}


def show_bitwise_visualization():
    """Show how data is encoded in free bits of the image."""
    print("\n" + "="*70)
    print("🔬 BITWISE VISUALIZATION — How Steganography Works")
    print("="*70)
    
    # Create a sample binary representation (simplified for demo)
    sample_bytes = bytes([0x89, 0x50, 0x4E, 0x47])  # PNG signature
    
    print("\n📦 File Structure (simplified):")
    print("-" * 60)
    
    print("Byte positions 0-3: PNG Signature (visible)")
    print(f"   Hex: {[hex(b) for b in sample_bytes]}")
    print(f"   Binary: {' '.join(format(b, '08b') for b in sample_bytes)}")
    
    print("\nByte positions 4+: IHDR chunk + payload area (mix of visible/hidden)")
    print("-" * 60)
    
    # Simulate a "free bit" injection
    hidden_bit_example = bin(0xA5)[2:].zfill(8)  # Example byte with some bits set
    
    print(f"\n📝 Hidden payload example (simplified):")
    print(f"   Original message: 'Hello World'")
    print(f"   Encoded as bytes: {[hex(ord(c)) for c in 'Hello World']}")
    
    print("\n💡 Key Insight:")
    print("   Steganography hides data in 'free bits' — positions that don't affect")
    print("   the visible content but can carry hidden information.")
    print("   BitWeave DRM uses self-describing layouts to identify these free bits.")


def main():
    """Run the full steganography demo."""
    print("\n" + "="*70)
    print("🧵 BitWeave Steganography Demo — Attack vs Defense")
    print("="*70)
    
    # Initialize components
    encoder = StegoEncoder()
    decoder = StegoDecoder()
    detector = StegoDetector(entropy_threshold=7.5)  # Lower threshold for demo
    
    # Create test image if it doesn't exist
    test_image = create_test_png("test_image.png")
    
    # Define message to hide (educational demo)
    demo_message = "This is a SECRET MESSAGE hidden using BitWeave Steganography! 🎯"
    
    # Show bitwise visualization first
    show_bitwise_visualization()
    
    # Phase 1: ATTACK — Hide the message
    attack_result = run_attack_phase(
        input_image=test_image,
        message=demo_message,
        encoder=encoder
    )
    
    if not attack_result["success"]:
        print("\n❌ Attack phase failed. Exiting demo.")
        return
    
    # Phase 2: DEFENSE — Detect and recover the message
    defense_result = run_defense_phase(
        stego_image="stego_output.png",
        detector=detector,
        decoder=decoder
    )
    
    # Summary
    print("\n" + "="*70)
    print("📊 DEMO SUMMARY")
    print("="*70)
    
    if defense_result["success"]:
        print(f"\n✅ Demo completed successfully!")
        print(f"\n   ATTACK: Message hidden in image ({attack_result['stats']['payload_size']} bytes)")
        print(f"   DEFENSE: Payload detected and recovered")
        print(f"\n   This demonstrates how steganography works:")
        print(f"   1. Data is encoded into 'free bits' of the file")
        print(f"   2. The visible content remains unchanged")
        print(f"   3. Entropy analysis can detect the hidden payload")
        print(f"   4. Decoding recovers the original message")
    else:
        print("\n⚠️ Demo completed with some issues.")


if __name__ == "__main__":
    main()
