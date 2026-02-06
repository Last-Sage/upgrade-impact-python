"""Security tests for APIDiffer Zip Slip protection."""

import io
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


class TestZipSlipProtection:
    """Tests to verify Zip Slip attack prevention."""

    def test_safe_extract_zip_blocks_path_traversal(self, tmp_path: Path):
        """Ensure malicious zip members with path traversal are skipped."""
        from upgrade_analyzer.intelligence.api_differ import APIDiffer

        differ = APIDiffer(offline=True)
        target_dir = tmp_path / "extracted"
        target_dir.mkdir()

        # Create a malicious zip in memory
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            # Normal file
            zf.writestr("normal.txt", "normal content")
            # Malicious path traversal attempt
            zf.writestr("../../../evil.txt", "evil content")
            zf.writestr("subdir/../../../also_evil.txt", "also evil")

        zip_buffer.seek(0)
        with zipfile.ZipFile(zip_buffer, "r") as zf:
            differ._safe_extract_zip(zf, target_dir)

        # Normal file should exist
        assert (target_dir / "normal.txt").exists()
        assert (target_dir / "normal.txt").read_text() == "normal content"

        # Malicious files should NOT exist anywhere
        assert not (tmp_path / "evil.txt").exists()
        assert not (tmp_path.parent / "evil.txt").exists()
        assert not (target_dir / "evil.txt").exists()
        assert not (target_dir / "also_evil.txt").exists()

    def test_safe_extract_zip_handles_directories(self, tmp_path: Path):
        """Ensure directories are created correctly."""
        from upgrade_analyzer.intelligence.api_differ import APIDiffer

        differ = APIDiffer(offline=True)
        target_dir = tmp_path / "extracted"
        target_dir.mkdir()

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            zf.writestr("subdir/", "")  # Directory entry
            zf.writestr("subdir/file.txt", "content")

        zip_buffer.seek(0)
        with zipfile.ZipFile(zip_buffer, "r") as zf:
            differ._safe_extract_zip(zf, target_dir)

        assert (target_dir / "subdir").is_dir()
        assert (target_dir / "subdir" / "file.txt").exists()

    def test_safe_extract_tar_blocks_path_traversal(self, tmp_path: Path):
        """Ensure malicious tar members with path traversal are skipped."""
        import tarfile
        from upgrade_analyzer.intelligence.api_differ import APIDiffer

        differ = APIDiffer(offline=True)
        target_dir = tmp_path / "extracted"
        target_dir.mkdir()

        # Create a malicious tarball in memory
        tar_buffer = io.BytesIO()
        with tarfile.open(fileobj=tar_buffer, mode="w:gz") as tf:
            # Normal file
            normal_data = b"normal content"
            info = tarfile.TarInfo(name="normal.txt")
            info.size = len(normal_data)
            tf.addfile(info, io.BytesIO(normal_data))

            # Malicious path traversal
            evil_data = b"evil content"
            evil_info = tarfile.TarInfo(name="../../../evil.txt")
            evil_info.size = len(evil_data)
            tf.addfile(evil_info, io.BytesIO(evil_data))

        tar_buffer.seek(0)
        with tarfile.open(fileobj=tar_buffer, mode="r:gz") as tf:
            differ._safe_extract_tar(tf, target_dir)

        # Normal file should exist
        assert (target_dir / "normal.txt").exists()

        # Malicious file should NOT exist
        assert not (tmp_path / "evil.txt").exists()
        assert not (tmp_path.parent / "evil.txt").exists()
