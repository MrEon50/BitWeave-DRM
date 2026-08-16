"""StegoDetector — Detect hidden payloads through entropy analysis.

Analyzes files for steganographic content by examining byte distribution,
entropy patterns, and structural anomalies in free bits.

Educational security awareness demonstration.
"""

import math
from typing import Dict, List, Tuple
from bitweave_drm.core.bitword import BitWord


class StegoDetector:
    """Detects steganographic content in files using entropy analysis."""
    
    # Threshold for "anomalous" entropy (high = random-like = potential payload)
    HIGH_ENTROPY_THRESHOLD = 7.5  # bits/byte (max is 8.0 for uniform distribution)
    
    # Minimum payload size to flag as suspicious
    MIN_SUSPICIOUS_PAYLOAD = 100  # bytes
    
    def __init__(self, entropy_threshold: float = None):
        """Initialize detector with configurable thresholds."""
        if entropy_threshold is not None:
            self.HIGH_ENTROPY_THRESHOLD = entropy_threshold
    
    def scan_file(self, file_path: str) -> Dict[str, any]:
        """Scan a file for potential steganographic content.
        
        Returns detailed analysis including:
        - Overall entropy metrics
        - Risk assessment (LOW/MEDIUM/HIGH)
        - Detected anomalies
        - Recommendations
        """
        with open(file_path, 'rb') as f:
            data = bytearray(f.read())
        
        if len(data) == 0:
            return {"error": "Empty file"}
        
        # Perform comprehensive analysis
        analysis = {
            "file_path": file_path,
            "file_size": len(data),
            "overall_entropy": self._calculate_entropy(data),
            "byte_distribution_uniformity": self._check_byte_distribution_uniformity(data),
            "region_entropies": self._analyze_regions(data),
            "anomalies_detected": [],
            "risk_level": "LOW",
            "recommendation": ""
        }
        
        # Detect anomalies based on entropy patterns
        if analysis["overall_entropy"] > self.HIGH_ENTROPY_THRESHOLD:
            analysis["anomalies_detected"].append({
                "type": "HIGH_OVERALL_ENTROPY",
                "value": analysis["overall_entropy"],
                "description": f"File has unusually high overall entropy ({analysis['overall_entropy']:.2f} bits/byte). This may indicate compressed or encrypted data, which could be a hidden payload."
            })
        
        # Check for region-specific anomalies (payloads often hide in specific regions)
        for region_name, region_entropy in analysis["region_entropies"].items():
            if region_entropy > self.HIGH_ENTROPY_THRESHOLD:
                analysis["anomalies_detected"].append({
                    "type": "HIGH_REGION_ENTROPY",
                    "region": region_name,
                    "value": region_entropy,
                    "description": f"Region '{region_name}' has high entropy ({region_entropy:.2f} bits/byte). This may indicate embedded data."
                })
        
        # Check byte distribution uniformity (stego often flattens distribution)
        if analysis["byte_distribution_uniformity"] > 0.8:
            analysis["anomalies_detected"].append({
                "type": "UNIFORM_BYTE_DISTRIBUTION",
                "value": analysis["byte_distribution_uniformity"],
                "description": "Byte distribution is unusually uniform. Natural files typically have skewed distributions."
            })
        
        # Determine risk level based on anomalies count and severity
        if len(analysis["anomalies_detected"]) >= 3:
            analysis["risk_level"] = "HIGH"
            analysis["recommendation"] = "Multiple steganographic indicators detected. Recommend further forensic analysis or quarantine."
        elif len(analysis["anomalies_detected"]) >= 1:
            analysis["risk_level"] = "MEDIUM"
            analysis["recommendation"] = "Some steganographic indicators found. Monitor or investigate if source is untrusted."
        else:
            analysis["risk_level"] = "LOW"
            analysis["recommendation"] = "No significant steganographic indicators detected. File appears normal."
        
        return analysis
    
    def _calculate_entropy(self, data: bytes) -> float:
        """Calculate Shannon entropy of byte sequence."""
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
    
    def _check_byte_distribution_uniformity(self, data: bytes) -> float:
        """Check how uniform the byte distribution is (0.0 = perfect skew, 1.0 = perfect uniform)."""
        if not data:
            return 0.0
        
        byte_counts = [0] * 256
        for b in data:
            byte_counts[b] += 1
        
        # Calculate standard deviation of counts (lower = more uniform)
        mean_count = len(data) / 256
        variance = sum((count - mean_count) ** 2 for count in byte_counts) / 256
        std_dev = math.sqrt(variance)
        
        # Normalize to 0-1 range (theoretical max std_dev depends on file size)
        max_possible_std = len(data) * 0.5  # Rough estimate
        uniformity = min(1.0, std_dev / max_possible_std)
        
        return uniformity
    
    def _analyze_regions(self, data: bytes) -> Dict[str, float]:
        """Analyze entropy in different regions of the file."""
        if len(data) < 100:
            return {"header": self._calculate_entropy(data)}
        
        # Define regions based on common steganographic hiding spots
        header_size = min(500, len(data) // 20)
        middle_start = len(data) // 4
        middle_end = 3 * len(data) // 4
        tail_size = min(500, len(data) // 20)
        
        regions = {
            "header": self._calculate_entropy(data[:header_size]),
            "middle_1st_quarter": self._calculate_entropy(data[0:len(data)//4]),
            "middle_2nd_quarter": self._calculate_entropy(data[len(data)//4:2*len(data)//4]),
            "middle_3rd_quarter": self._calculate_entropy(data[2*len(data)//4:3*len(data)//4]),
            "tail": self._calculate_entropy(data[-tail_size:])
        }
        
        return regions
    
    def compare_with_baseline(self, file_path: str, baseline_path: str) -> Dict[str, any]:
        """Compare a file against a known-good baseline to detect steganography.
        
        Useful for detecting modifications to legitimate files.
        """
        with open(file_path, 'rb') as f:
            current_data = bytearray(f.read())
        
        with open(baseline_path, 'rb') as f:
            baseline_data = bytearray(f.read())
        
        if len(current_data) != len(baseline_data):
            return {
                "error": "File sizes don't match between current and baseline",
                "current_size": len(current_data),
                "baseline_size": len(baseline_data)
            }
        
        # Calculate differences
        byte_diffs = []
        for i in range(len(current_data)):
            if current_data[i] != baseline_data[i]:
                byte_diffs.append(i)
        
        # Calculate entropy of differences
        diff_entropy = self._calculate_entropy(bytes([1] * len(byte_diffs) + [0] * (len(current_data) - len(byte_diffs))))
        
        analysis = {
            "byte_diff_count": len(byte_diffs),
            "byte_diff_percentage": len(byte_diffs) / len(current_data) if current_data else 0,
            "diff_entropy": diff_entropy,
            "current_file_entropy": self._calculate_entropy(current_data),
            "baseline_file_entropy": self._calculate_entropy(baseline_data),
            "is_likely_steganography": (
                len(byte_diffs) > 10 and 
                abs(self._calculate_entropy(current_data) - self._calculate_entropy(baseline_data)) < 0.5
            )
        }
        
        if analysis["is_likely_steganography"]:
            analysis["risk_level"] = "HIGH"
            analysis["recommendation"] = f"Significant modifications detected ({len(byte_diffs)} bytes changed) with similar entropy profile. This is a strong steganographic indicator."
        else:
            analysis["risk_level"] = "LOW"
            analysis["recommendation"] = "Minimal or no significant changes detected compared to baseline."
        
        return analysis


# Demo usage
if __name__ == "__main__":
    import os
    
    detector = StegoDetector()
    
    # Scan the stego_output.png (created by encoder demo)
    test_file = "stego_output.png"
    
    if not os.path.exists(test_file):
        print(f"File {test_file} not found. Run encoder.py first to create it.")
    else:
        print(f"\n🔍 Scanning file: {test_file}")
        
        try:
            analysis = detector.scan_file(test_file)
            
            print(f"\n📊 Analysis Results:")
            print(f"   File size: {analysis['file_size']} bytes")
            print(f"   Overall entropy: {analysis['overall_entropy']:.4f} bits/byte")
            print(f"   Risk level: {analysis['risk_level']}")
            
            if analysis["anomalies_detected"]:
                print(f"\n⚠️  Anomalies detected ({len(analysis['anomalies_detected'])}):")
                for anomaly in analysis["anomalies_detected"]:
                    print(f"   - [{anomaly['type']}] {anomaly['description']}")
            
            print(f"\n💡 Recommendation: {analysis['recommendation']}")
            
        except Exception as e:
            print(f"\n❌ Scanning failed: {e}")
