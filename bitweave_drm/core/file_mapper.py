"""FileMapper — Adaptive file structure mapping with quantized accuracy.

Maps files from detailed byte-level analysis (small files) to 
approximate sampled analysis (large/gigantic files). Uses BitWeave DRM's
EntropyMonitor and Phi balance for structural assessment.

Educational tool for file structure analysis, documentation, and research.
"""

import math
import os
import sys
from typing import Dict, List, Any, Optional, Tuple
from collections import deque


class FileSection:
    """Represents a section/region within a file."""
    
    def __init__(self, name: str, offset: int, size: int):
        self.name = name
        self.offset = offset
        self.size = size
    
    @property
    def end_offset(self) -> int:
        return self.offset + self.size
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "offset": self.offset,
            "size": self.size,
            "end_offset": self.end_offset,
            "entropy": 0.0,
            "phi_estimate": 0.0,
            "byte_distribution_summary": ""
        }


class FileMapResult:
    """Result of file mapping with quantized accuracy."""
    
    def __init__(self):
        self.file_name = ""
        self.file_path = ""
        self.total_size_bytes = 0
        self.map_type: str = "UNKNOWN"  # DETAILED | APPROXIMATE
        self.confidence: float = 0.0
        self.sections: List[FileSection] = []
        self.metadata: Dict[str, Any] = {}
        self.quantization_notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        sections_out = []
        for s in self.sections:
            if isinstance(s, dict):
                sections_out.append(s)
            elif hasattr(s, 'to_dict'):
                sections_out.append(s.to_dict())
            else:
                sections_out.append(dict(s))
        
        return {
            "file_name": self.file_name,
            "file_path": self.file_path,
            "total_size_bytes": self.total_size_bytes,
            "map_type": self.map_type,
            "confidence": self.confidence,
            "section_count": len(self.sections),
            "sections": sections_out,
            "metadata": self.metadata,
            "quantization_notes": self.quantization_notes
        }


class ByteDistributionSummary:
    """Compact summary of byte distribution in a region."""
    
    def __init__(self):
        self.byte_counts = [0] * 256
    
    def add_bytes(self, data: bytes):
        for b in data:
            self.byte_counts[b] += 1
    
    @property
    def printable_ascii_ratio(self) -> float:
        printable = sum(
            count for i, count in enumerate(self.byte_counts) 
            if (32 <= i <= 126) or i in (9, 10, 13)  # tab, lf, cr
        )
        total = sum(self.byte_counts)
        return printable / total if total > 0 else 0.0
    
    @property
    def control_char_ratio(self) -> float:
        control = sum(
            count for i, count in enumerate(self.byte_counts) 
            if i < 32 and i not in (9, 10, 13)
        )
        total = sum(self.byte_counts)
        return control / total if total > 0 else 0.0
    
    @property
    def high_byte_ratio(self) -> float:
        high = sum(
            count for i, count in enumerate(self.byte_counts) 
            if i >= 128
        )
        total = sum(self.byte_counts)
        return high / total if total > 0 else 0.0
    
    def to_summary_string(self) -> str:
        printable = self.printable_ascii_ratio * 100
        control = self.control_char_ratio * 100
        high_byte = self.high_byte_ratio * 100
        return f"ASCII:{printable:.0f}% Ctrl:{control:.0f}% HighByte:{high_byte:.0f}%"


class FileMapper:
    """Adaptive file structure mapper with quantized accuracy.
    
    For small files (< threshold): detailed byte-level analysis
    For large files (> threshold): sampled/quantized approximation
    
    Uses BitWeave DRM's entropy and phi concepts for structural assessment.
    """
    
    # Default thresholds (in bytes)
    DETAILED_THRESHOLD = 10 * 1024 * 1024   # 10 MB
    APPROXIMATE_MIN_SIZE = 50 * 1024 * 1024  # 50 MB for sampling
    
    def __init__(
        self, 
        detailed_threshold: int = DETAILED_THRESHOLD,
        sample_chunk_size: int = 64 * 1024,   # 64 KB per sample
        max_sections_to_report: int = 50
    ):
        self.detailed_threshold = detailed_threshold
        self.sample_chunk_size = sample_chunk_size
        self.max_sections_to_report = max_sections_to_report
    
    def map_file(self, file_path: str) -> FileMapResult:
        """Map a file with adaptive accuracy based on size."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        result = FileMapResult()
        result.file_name = os.path.basename(file_path)
        result.file_path = os.path.abspath(file_path)
        result.total_size_bytes = os.path.getsize(file_path)
        
        if result.total_size_bytes <= self.detailed_threshold:
            return self._detailed_map(result)
        else:
            return self._approximate_map(result)
    
    def _detailed_map(self, result: FileMapResult) -> FileMapResult:
        """Detailed byte-level analysis for small files."""
        
        with open(result.file_path, 'rb') as f:
            data = f.read()
        
        # Full entropy analysis using BitWeave concept
        sections = self._analyze_sections_detail(data)
        
        result.sections = sections
        result.map_type = "DETAILED"
        result.confidence = 0.95
        
        # File metadata
        stat = os.stat(result.file_path)
        result.metadata = {
            "created": _format_timestamp(stat.st_ctime),
            "modified": _format_timestamp(stat.st_mtime),
            "accessed": _format_timestamp(stat.st_atime),
            "mode": oct(stat.st_mode)[-3:]
        }
        
        return result
    
    def _approximate_map(self, result: FileMapResult) -> FileMapResult:
        """Approximate sampled analysis for large files (quantized mapping)."""
        
        total_size = result.total_size_bytes
        
        # Adaptive sampling strategy based on file size
        sample_offsets = self._select_sample_offsets(total_size)
        
        sections = []
        
        with open(result.file_path, 'rb') as f:
            for i, offset in enumerate(sample_offsets):
                f.seek(offset)
                chunk_data = f.read(self.sample_chunk_size)
                
                if not chunk_data:
                    break
                
                # Calculate entropy for this region
                entropy = _compute_byte_entropy(chunk_data)
                
                # Compute byte distribution summary
                dist = ByteDistributionSummary()
                dist.add_bytes(chunk_data)
                
                # Estimate Phi balance (structural harmony analog)
                phi_estimate = self._estimate_phi(entropy, dist)
                
                # Create section representation
                section_size = min(self.sample_chunk_size, total_size - offset)
                name = self._estimate_section_name(offset, total_size, i, len(sample_offsets))
                
                section = FileSection(name=name, offset=offset, size=section_size)
                section_dict = section.to_dict()
                section_dict["entropy"] = round(entropy, 4)
                section_dict["phi_estimate"] = round(phi_estimate, 3)
                section_dict["byte_distribution_summary"] = dist.to_summary_string()
                
                sections.append(section_dict)
                
                # Stop if we've exceeded max sections to report
                if len(sections) >= self.max_sections_to_report:
                    break
        
        result.sections = sections
        result.map_type = "APPROXIMATE (quantized)"
        
        # Confidence decreases with file size but increases with sample count
        n_samples = len(sample_offsets)
        base_confidence = 0.7 + 0.2 * min(1.0, n_samples / 100)
        result.confidence = min(base_confidence, 0.95)
        
        result.quantization_notes = (
            f"Analyzed {n_samples} sampled regions of "
            f"{self.sample_chunk_size} bytes each. "
            f"Total data inspected: ~{result.total_size_bytes * n_samples / len(sample_offsets):,.0f} bytes."
        )
        
        return result
    
    def _select_sample_offsets(self, total_size: int) -> List[int]:
        """Select offsets for sampling based on file size (quantization strategy)."""
        
        if total_size <= 100 * 1024 * 1024:   # < 100 MB
            step = 512 * 1024  # 512 KB
        elif total_size <= 1024 * 1024 * 1024:  # < 1 GB
            step = 2 * 1024 * 1024   # 2 MB
        elif total_size <= 10 * 1024 * 1024 * 1024:  # < 10 GB
            step = 5 * 1024 * 1024   # 5 MB
        else:  # >= 10 GB
            step = 10 * 1024 * 1024  # 10 MB
        
        offsets = []
        current = 0
        while current < total_size:
            offsets.append(current)
            current += step
        
        return offsets
    
    def _estimate_section_name(
        self, 
        offset: int, 
        total_size: int, 
        idx: int, 
        n_sections: int
    ) -> str:
        """Estimate section name based on position in file."""
        
        if idx == 0:
            return "Header / Beginning"
        elif idx == n_sections - 1:
            return "Footer / End"
        else:
            progress = offset / total_size * 100
            if progress < 25:
                return f"Early region ({progress:.0f}%)"
            elif progress < 50:
                return f"Middle-early region ({progress:.0f}%)"
            elif progress < 75:
                return f"Middle-late region ({progress:.0f}%)"
            else:
                return f"Late region ({progress:.0f}%)"
    
    def _analyze_sections_detail(self, data: bytes) -> List[FileSection]:
        """Analyze file sections in detail for small files."""
        
        sections = []
        
        # Detect file type from magic bytes / signatures
        file_type = self._detect_file_type(data)
        
        if file_type == "python":
            sections.extend(self._analyze_python_detail(data))
        elif file_type == "png":
            sections.extend(self._analyze_png_detail(data))
        else:
            # Generic sectioning for unknown formats
            full_dist = ByteDistributionSummary()
            full_dist.add_bytes(data)
            full_dict = {
                "name": "Full File",
                "offset": 0,
                "size": len(data),
                "end_offset": len(data),
                "entropy": round(_compute_byte_entropy(data), 4),
                "phi_estimate": 0.0,
                "byte_distribution_summary": full_dist.to_summary_string()
            }
            sections.append(full_dict)
        
        return sections
    
    def _detect_file_type(self, data: bytes) -> str:
        """Detect file type from magic bytes."""
        
        if len(data) >= 8 and data[:8] == b'\x89PNG\r\n\x1a\n':
            return "png"
        elif len(data) >= 4 and data[:4] == b'PK\x03\x04':
            return "zip"
        elif len(data) >= 2 and data[:2] in (b'MZ', b'BM'):
            return "exe_or_bmp"
        else:
            # Check if it looks like Python source
            try:
                text = data.decode('utf-8', errors='strict')
                has_python_keywords = any(
                    kw in text for kw in ('import ', 'def ', 'class ', '# ')
                )
                if has_python_keywords and len(text) > 10:
                    return "python"
            except (UnicodeDecodeError, ValueError):
                pass
        
        return "generic"
    
    def _analyze_python_detail(self, data: bytes) -> List[FileSection]:
        """Analyze Python file structure in detail."""
        
        text = data.decode('utf-8', errors='replace')
        lines = text.split('\n')
        
        sections = []
        
        # Split into logical sections based on indentation and comments
        current_section_name = "Module Header"
        current_offset = 0
        section_lines = []
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            if not stripped:
                continue
            
            # Detect new major section (top-level def/class)
            if (stripped.startswith('def ') or stripped.startswith('class ')) and \
               not line.startswith('    ') and not line.startswith('\t'):
                
                if section_lines:
                    section_size = sum(len(l) + 1 for l in section_lines)  # +1 for newline
                    section = FileSection(current_section_name, current_offset, section_size)
                    
                    # Compute entropy for this section
                    section_data = '\n'.join(section_lines).encode('utf-8')
                    section_dict = section.to_dict()
                    section_dict["entropy"] = round(_compute_byte_entropy(section_data), 4)
                    sections.append(section_dict)
                
                current_section_name = stripped[:50]  # Truncate long names
                current_offset += sum(len(l) + 1 for l in section_lines)
                section_lines = [line]
            else:
                section_lines.append(line)
        
        # Final section
        if section_lines:
            section_size = sum(len(l) + 1 for l in section_lines)
            section = FileSection(current_section_name, current_offset, section_size)
            section_data = '\n'.join(section_lines).encode('utf-8')
            section_dict = section.to_dict()
            section_dict["entropy"] = round(_compute_byte_entropy(section_data), 4)
            sections.append(section_dict)
        
        # If only one section (small file), use full file as single section
        if len(sections) <= 1:
            full_dist = ByteDistributionSummary()
            full_dist.add_bytes(data)
            full_dict = {
                "name": "Full Module",
                "offset": 0,
                "size": len(data),
                "end_offset": len(data),
                "entropy": round(_compute_byte_entropy(data), 4),
                "phi_estimate": 0.0,
                "byte_distribution_summary": full_dist.to_summary_string()
            }
            return [full_dict]
        
        return sections
    
    def _analyze_png_detail(self, data: bytes) -> List[FileSection]:
        """Analyze PNG file structure in detail (chunks)."""
        
        import struct
        
        if not data.startswith(b'\x89PNG\r\n\x1a\n'):
            return [FileSection("Full File", 0, len(data))]
        
        sections = []
        offset = 8  # Skip signature
        
        while offset < len(data):
            if offset + 4 > len(data):
                break
            
            try:
                chunk_length = struct.unpack('>I', data[offset:offset+4])[0]
                
                if offset + 12 + chunk_length > len(data):
                    break
                
                chunk_type = data[offset+4:offset+8].decode('ascii', errors='replace')
                section_size = 12 + chunk_length
                
                section = FileSection(f"Chunk {chunk_type}", offset, section_size)
                
                # Compute entropy for this chunk
                chunk_data = data[offset:offset+section_size]
                section_dict = section.to_dict()
                section_dict["entropy"] = round(_compute_byte_entropy(chunk_data), 4)
                sections.append(section_dict)
                
                offset += section_size
                
            except (struct.error, UnicodeDecodeError):
                break
        
        if not sections:
            full_dist = ByteDistributionSummary()
            full_dist.add_bytes(data)
            full_dict = {
                "name": "Full File",
                "offset": 0,
                "size": len(data),
                "end_offset": len(data),
                "entropy": round(_compute_byte_entropy(data), 4),
                "phi_estimate": 0.0,
                "byte_distribution_summary": full_dist.to_summary_string()
            }
            return [full_dict]
        return sections
    
    def _estimate_phi(self, entropy: float, distribution: ByteDistributionSummary) -> float:
        """Estimate Phi balance for a file region.
        
        Phi analog: measures structural harmony based on entropy and byte distribution.
        Higher entropy + balanced distribution → higher phi (more harmonious structure).
        """
        
        # Ideal entropy for structured data is around 6-7 bits/byte
        ideal_entropy = 7.0
        entropy_deviation = abs(entropy - ideal_entropy) / ideal_entropy
        
        # Balanced byte distribution contributes to harmony
        balanced_ratio = (1.0 - distribution.high_byte_ratio) * 0.5 + \
                        distribution.printable_ascii_ratio * 0.3 + \
                        (1.0 - distribution.control_char_ratio) * 0.2
        
        # Combined phi estimate (analog of BitGovernor's compute_phi)
        phi = balanced_ratio * (1.0 - entropy_deviation)
        
        return max(0.0, min(1.0, phi))


def _compute_byte_entropy(data: bytes) -> float:
    """Compute Shannon entropy for byte data."""
    
    if not data:
        return 0.0
    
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


def _format_timestamp(ts: float) -> str:
    """Format Unix timestamp to human-readable string."""
    import datetime
    try:
        dt = datetime.datetime.fromtimestamp(ts)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (OSError, ValueError):
        return "unknown"


# Convenience function for quick mapping
def map_file_quick(file_path: str, threshold_mb: float = 10.0) -> Dict[str, Any]:
    """Quick file mapping with default settings."""
    
    mapper = FileMapper(detailed_threshold=int(threshold_mb * 1024 * 1024))
    result = mapper.map_file(file_path)
    return result.to_dict()


# Module-level API for backward compatibility
def analyze_file_structure(file_path: str, quantize_large_files: bool = True) -> Dict[str, Any]:
    """Analyze file structure with optional quantization for large files.
    
    Args:
        file_path: Path to the file to analyze
        quantize_large_files: If True, use sampling for files > 10MB
        
    Returns:
        Dictionary containing file map result
    """
    if not quantize_large_files:
        mapper = FileMapper(detailed_threshold=sys.maxsize)
    else:
        mapper = FileMapper()
    
    return mapper.map_file(file_path).to_dict()
