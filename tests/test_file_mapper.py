"""Unit tests for FileMapper and analyze_file_structure."""

import os
import tempfile
import pytest
from bitweave_drm import FileMapper, map_file_quick, analyze_file_structure


def test_file_mapper_detailed_small_file():
    # Create small temporary text file
    with tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False) as tf:
        tf.write(b"Hello World! This is a BitWeave test file for FileMapper testing.\n" * 10)
        temp_path = tf.name

    try:
        mapper = FileMapper()
        result = mapper.map_file(temp_path)
        
        assert result.map_type == "DETAILED"
        assert result.confidence >= 0.90
        assert result.total_size_bytes > 0
        assert len(result.sections) >= 1
        
        d = result.to_dict()
        assert "file_name" in d
        assert "sections" in d
        assert "metadata" in d
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def test_map_file_quick():
    with tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False) as tf:
        tf.write(b"Quick mapping test data.")
        temp_path = tf.name

    try:
        res_dict = map_file_quick(temp_path)
        assert res_dict["total_size_bytes"] == len(b"Quick mapping test data.")
        assert res_dict["map_type"] == "DETAILED"
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def test_analyze_file_structure():
    with tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False) as tf:
        tf.write(b"Testing analyze_file_structure backward compatible API.")
        temp_path = tf.name

    try:
        res = analyze_file_structure(temp_path, quantize_large_files=True)
        assert "sections" in res
        assert "file_name" in res

        res_no_quant = analyze_file_structure(temp_path, quantize_large_files=False)
        assert res_no_quant["map_type"] == "DETAILED"
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def test_file_mapper_file_not_found():
    mapper = FileMapper()
    with pytest.raises(FileNotFoundError):
        mapper.map_file("nonexistent_file_xyz_123.bin")
