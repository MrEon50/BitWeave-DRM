"""Unit tests for Steganography encoder, decoder, and detector."""

import os
import struct
import tempfile
import binascii
import pytest

from bitweave_drm.steganography.encoder import StegoEncoder
from bitweave_drm.steganography.decoder import StegoDecoder
from bitweave_drm.steganography.detector import StegoDetector


def create_sample_png(path: str) -> str:
    """Generates a minimal valid 10x10 PNG image."""
    width, height = 10, 10
    ihdr_data = struct.pack('>II', width, height) + bytes([8, 2, 0, 0, 0])
    ihdr_crc = binascii.crc32(b'IHDR' + ihdr_data) & 0xFFFFFFFF
    
    # Simple IDAT chunk
    idat_data = b'\x78\x9c\x63\x00\x00\x00\x01\x00\x01'
    idat_crc = binascii.crc32(b'IDAT' + idat_data) & 0xFFFFFFFF
    
    # IEND chunk
    iend_crc = binascii.crc32(b'IEND') & 0xFFFFFFFF
    
    png_bytes = (
        b'\x89PNG\r\n\x1a\n'
        + struct.pack('>I', len(ihdr_data)) + b'IHDR' + ihdr_data + struct.pack('>I', ihdr_crc)
        + struct.pack('>I', len(idat_data)) + b'IDAT' + idat_data + struct.pack('>I', idat_crc)
        + struct.pack('>I', 0) + b'IEND' + struct.pack('>I', iend_crc)
    )
    
    with open(path, 'wb') as f:
        f.write(png_bytes)
    return path


def test_steganography_encode_decode_roundtrip():
    with tempfile.NamedTemporaryFile('wb', suffix='.png', delete=False) as tf_in:
        src_png = tf_in.name
    with tempfile.NamedTemporaryFile('wb', suffix='.png', delete=False) as tf_out:
        stego_png = tf_out.name

    try:
        create_sample_png(src_png)
        secret_message = "Secret BitWeave Payload: 0xDEADBEEF 12345!"

        # 1. Encode
        encoder = StegoEncoder()
        stats = encoder.encode_message(src_png, stego_png, secret_message)
        assert stats["payload_size"] > 0
        assert stats["message_length"] == len(secret_message.encode('utf-8'))

        # 2. Decode
        decoder = StegoDecoder()
        recovered = decoder.decode_message(stego_png)
        assert recovered == secret_message

        # 3. Non-stego decode returns None
        clean_recovered = decoder.decode_message(src_png)
        assert clean_recovered is None
    finally:
        if os.path.exists(src_png):
            os.remove(src_png)
        if os.path.exists(stego_png):
            os.remove(stego_png)


def test_steganography_detector():
    with tempfile.NamedTemporaryFile('wb', suffix='.bin', delete=False) as tf:
        tf.write(b"Low entropy structured text file for detector baseline testing.\n" * 20)
        temp_path = tf.name

    try:
        detector = StegoDetector()
        analysis = detector.scan_file(temp_path)
        assert "overall_entropy" in analysis
        assert "risk_level" in analysis
        assert analysis["risk_level"] in ("LOW", "MEDIUM", "HIGH")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
