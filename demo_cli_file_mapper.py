"""Demo CLI for FileMapper — Adaptive file structure mapping with quantized accuracy.

Shows how BitWeave DRM maps files from detailed (small) to approximate (large).
Educational tool for understanding file structures and entropy-based analysis.
"""

import os
import sys
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from bitweave_drm.core.file_mapper import FileMapper


def format_size(size_bytes: int) -> str:
    """Format bytes to human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def print_header(title: str):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")


def print_section_map(result, indent: int = 2):
    """Print a nicely formatted section map."""
    
    prefix = " " * indent
    
    print(f"{prefix}📄 File: {result['file_name']}")
    print(f"{prefix}📏 Size: {format_size(result['total_size_bytes'])}")
    print(f"{prefix}🔍 Map Type: {result['map_type']}")
    print(f"{prefix}✅ Confidence: {result['confidence']:.0%}")
    
    if result.get('quantization_notes'):
        print(f"{prefix}💡 Notes: {result['quantization_notes']}")
    
    if result.get('metadata'):
        print(f"\n{prefix}📋 Metadata:")
        for key, value in result['metadata'].items():
            print(f"{prefix}   {key}: {value}")
    
    sections = result.get('sections', [])
    if sections:
        n_sections = len(sections)
        max_show = min(n_sections, 10)
        
        print(f"\n{prefix}📊 Sections ({n_sections} total):")
        
        for i, section in enumerate(sections[:max_show]):
            entropy_bar = "█" * int(section.get('entropy', 0) / 7.0 * 20) if 'entropy' in section else ""
            phi_bar = "▓" * int(section.get('phi_estimate', 0) * 20) if 'phi_estimate' in section else ""
            
            print(f"{prefix}   [{i+1}] {section['name']}")
            print(f"{prefix}       Offset: {section['offset']:,} bytes | Size: {format_size(section['size'])}")
            
            if 'entropy' in section:
                print(f"{prefix}       Entropy: {section['entropy']:.4f} bits/byte  {entropy_bar}")
            if 'phi_estimate' in section:
                print(f"{prefix}       Phi est: {section['phi_estimate']:.3f}        {phi_bar}")
            
            if 'byte_distribution_summary' in section and section['byte_distribution_summary']:
                print(f"{prefix}       Distribution: {section['byte_distribution_summary']}")
        
        if n_sections > max_show:
            print(f"{prefix}   ... and {n_sections - max_show} more sections (use --verbose for full list)")


def main():
    print_header("🗺️ BitWeave FileMapper — Adaptive Structure Mapping with Quantization")
    
    print("This demo shows how BitWeave DRM maps files:")
    print("  • Small files → Detailed byte-level analysis")
    print("  • Large files → Approximate sampled (quantized) analysis")
    print("  • Uses entropy and phi balance concepts for structural assessment\n")
    
    # Define test files with different sizes
    project_root = Path(__file__).parent
    
    test_files = [
        ("__init__.py", str(project_root / "bitweave_drm" / "__init__.py"), "Small Python file (detailed)"),
        ("engine.py", str(project_root / "bitweave_drm" / "core" / "engine.py"), "Medium Python file (detailed)"),
        ("file_mapper.py", str(project_root / "bitweave_drm" / "core" / "file_mapper.py"), "This demo's own code"),
    ]
    
    # Create a synthetic large file for quantized demo
    print("Creating synthetic large file for quantization demo...")
    large_file = project_root / "_large_demo.bin"
    
    # Always regenerate for demo purposes (deterministic data)
    import random

    chunk_size = 512 * 1024  # 512 KB per section (matches sampling step)

    with open(large_file, 'wb') as f:
        # Header section (low entropy - repetitive pattern)
        header_pattern = b'BITWEAVE_LARGE_DEMO_FILE\x00'
        for _ in range(1562):  # ~512 KB of header
            f.write(header_pattern)

        random.seed(42)  # Deterministic for reproducibility

        sections_written = 0
        target_sections = 96  # 50MB / 512KB ≈ 96 sections

        while sections_written < target_sections:
            section_type = sections_written % 4

            if section_type == 0:
                chunk = bytes([0x41 + (i % 5) for i in range(chunk_size)])
            elif section_type == 1:
                text_chunk = b"Hello World! Sample data for testing purposes. "
                full_text = text_chunk * ((chunk_size // len(text_chunk)) + 1)
                chunk = full_text[:chunk_size]
            elif section_type == 2:
                chunk = bytes(random.getrandbits(8) for _ in range(chunk_size))
            else:
                chunk = bytes([(i + sections_written * 7) % 128 for i in range(chunk_size)])

            f.write(chunk)
            sections_written += 1

    print(f"   Regenerated: {large_file} ({format_size(large_file.stat().st_size)})")

    test_files.append(("Large Demo File", str(large_file), "Synthetic large file (quantized)"))
    
    # Create mapper with 10MB threshold
    mapper = FileMapper(detailed_threshold=10 * 1024 * 1024)
    
    for name, path, description in test_files:
        if not os.path.exists(path):
            continue
        
        print_header(f"🗺️ Mapping: {name}")
        print(f"Description: {description}\n")
        
        try:
            result = mapper.map_file(path)
            result_dict = result.to_dict()
            
            # Pretty print as JSON for the full structure
            print(json.dumps(result_dict, indent=2))
            
        except Exception as e:
            print(f"❌ Error mapping {name}: {e}")
            import traceback
            traceback.print_exc()

    # Clean up synthetic file after demo
    if large_file.exists():
        large_file.unlink()
        print(f"\n🧹 Cleaned up temporary demo file: {large_file.name}")
    
    print_header("📊 DEMO SUMMARY")
    print("""
The FileMapper demonstrates how BitWeave DRM adapts its analysis accuracy:

  DETAILED mode (< 10 MB):
    • Full byte-level entropy calculation for each section
    • Python file structure parsing (def, class detection)
    • PNG chunk-by-chunk analysis with CRC verification
    
  APPROXIMATE mode (> 10 MB - quantized):
    • Adaptive sampling based on file size
      - < 100 MB:   samples every 512 KB
      - < 1 GB:     samples every 2 MB  
      - < 10 GB:    samples every 5 MB
      - >= 10 GB:   samples every 10 MB
    • Per-sample entropy and byte distribution analysis
    • Phi balance estimation for structural harmony
    
This is analogous to quantization in ML models — 
you trade precision for efficiency when dealing with large data.

The mapping reveals file structure without full decompression/decoding,
making it useful for:
  • Quick inventory of large datasets
  • Identifying anomalous regions in binary files
  • Documentation generation for custom formats
  • Security scanning (steganography/backdoor detection)
""")


if __name__ == "__main__":
    main()
