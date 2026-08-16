"""Debug script for steganography encoder/decoder."""

import sys
sys.path.insert(0, '.')

from bitweave_drm.steganography.encoder import StegoEncoder
from bitweave_drm.steganography.decoder import StegoDecoder

# Read PNG chunks
enc = StegoEncoder()
data = enc._read_png_chunks('test_image.png')

print(f"Chunks found: {len(data['chunks'])}")
for i, chunk in enumerate(data['chunks']):
    if len(chunk) >= 8:
        print(f"  Chunk {i}: type={chunk[4:8]}, length={int.from_bytes(chunk[:4], 'big')}")

# Create stego image
stats = enc.encode_message('test_image.png', 'stego_output.png', 'Hello World Test')
print(f"\nEncoding stats: {stats}")

# Now decode
dec = StegoDecoder()
parsed = dec._read_png_chunks('stego_output.png')
print(f"\nDecoded chunks: {len(parsed['chunks'])}")

for i, chunk in enumerate(parsed['chunks']):
    if len(chunk) >= 8:
        print(f"  Chunk {i}: type={chunk[4:8]}, length={int.from_bytes(chunk[:4], 'big')}")

# Find sTEG chunk
stego_data = dec._find_stego_chunk(parsed['chunks'])
print(f"\nsTEG chunk data found: {stego_data is not None}")
if stego_data:
    print(f"  Length: {len(stego_data)} bytes")
    print(f"  First 20 bytes (hex): {stego_data[:20].hex()}")

# Try to decode
message = dec.decode_message('stego_output.png')
print(f"\nDecoded message: {repr(message) if message else 'None'}")
