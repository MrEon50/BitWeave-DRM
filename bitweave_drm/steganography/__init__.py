"""BitWeave Steganography — Hide and Detect Data in Plain Sight.

This module demonstrates how steganography works using BitWeave DRM's
self-describing layouts and bitwise operations. It shows both:
1. How to hide data in "free bits" of ordinary files (stego encoder)
2. How to detect hidden payloads through entropy analysis (stego detector)

Educational security awareness demonstration — not for malicious use.
"""

from bitweave_drm.steganography.encoder import StegoEncoder
from bitweave_drm.steganography.decoder import StegoDecoder
from bitweave_drm.steganography.detector import StegoDetector

__all__ = [
    "StegoEncoder",
    "StegoDecoder", 
    "StegoDetector",
]
