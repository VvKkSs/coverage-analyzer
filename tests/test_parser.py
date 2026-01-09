"""
Unit tests for Coverage Parser
"""

import pytest
from src.parser import CoverageParser


SAMPLE_REPORT = """
=======================================================
Functional Coverage Report
Design: dma_controller
Date: 2025-01-02
=======================================================
Covergroup: cg_transfer_size
Coverage: 75.00% (6/8 bins)
Coverpoint: cp_size
bin small[0:255] hits: 1523 covered
bin medium[256:1023] hits: 892 covered
bin large[1024:4095] hits: 445 covered
bin max[4096] hits: 0 UNCOVERED
Coverpoint: cp_burst_type
bin single hits: 2341 covered
bin incr hits: 1822 covered
bin wrap hits: 0 UNCOVERED
bin fixed hits: 234 covered
-------------------------------------------------------
Covergroup: cg_channel_arbitration
Coverage: 60.00% (3/5 bins)
Coverpoint: cp_active_channels
bin one_channel hits: 5000 covered
bin two_channels hits: 1200 covered
bin three_channels hits: 45 covered
bin four_channels hits: 0 UNCOVERED
bin all_eight hits: 0 UNCOVERED
-------------------------------------------------------
Cross Coverage: cross_size_burst
Coverage: 50.00% (6/12 bins)
<small, single> hits: 500 covered
<small, incr> hits: 400 covered
<small, wrap> hits: 0 UNCOVERED
<medium, single> hits: 300 covered
=======================================================
Overall Coverage: 54.84%
=======================================================
"""


class TestCoverageParser:
    """Test suite for CoverageParser"""
    
    def test_parser_initialization(self):
        """Test parser initializes correctly"""
        parser = CoverageParser()
        assert parser is not None
        assert parser.design == ""
        assert parser.overall_coverage == 0.0
    
    def test_parse_basic_info(self):
        """Test parsing of basic report information"""
        parser = CoverageParser()
        result = parser.parse(SAMPLE_REPORT)
        
        assert result["design"] == "dma_controller"
        assert result["date"] == "2025-01-02"
        assert result["overall_coverage"] == 54.84
    
    def test_parse_covergroups(self):
        """Test parsing of covergroups"""
        parser = CoverageParser()
        result = parser.parse(SAMPLE_REPORT)
        
        assert len(result["covergroups"]) >= 1
        
        # Check first covergroup
        cg = result["covergroups"][0]
        assert cg["name"] == "cg_transfer_size"
        assert cg["coverage"] == 75.0
        assert len(cg["coverpoints"]) >= 1
    
    def test_parse_bins(self):
        """Test parsing of coverage bins"""
        parser = CoverageParser()
        result = parser.parse(SAMPLE_REPORT)
        
        # Find cp_size coverpoint
        cp_size = None
        for cg in result["covergroups"]:
            for cp in cg["coverpoints"]:
                if cp["name"] == "cp_size":
                    cp_size = cp
                    break
        
        assert cp_size is not None
        assert len(cp_size["bins"]) == 4
        
        # Check covered bin
        small_bin = next(b for b in cp_size["bins"] if b["name"] == "small")
        assert small_bin["covered"] is True
        assert small_bin["hits"] == 1523
        assert small_bin["range"] == "[0:255]"
        
        # Check uncovered bin
        max_bin = next(b for b in cp_size["bins"] if b["name"] == "max")
        assert max_bin["covered"] is False
        assert max_bin["hits"] == 0
    
    def test_parse_uncovered_bins(self):
        """Test extraction of uncovered bins"""
        parser = CoverageParser()
        result = parser.parse(SAMPLE_REPORT)
        
        uncovered = result["uncovered_bins"]
        assert len(uncovered) > 0
        
        # Check structure of uncovered bin
        bin_info = uncovered[0]
        assert "covergroup" in bin_info
        assert "coverpoint" in bin_info
        assert "bin" in bin_info
        
        # Check for specific uncovered bin
        wrap_bin = next(
            (b for b in uncovered 
             if b["bin"] == "wrap" and b["coverpoint"] == "cp_burst_type"),
            None
        )
        assert wrap_bin is not None
        assert wrap_bin["covergroup"] == "cg_transfer_size"
    
    def test_parse_cross_coverage(self):
        """Test parsing of cross coverage"""
        parser = CoverageParser()
        result = parser.parse(SAMPLE_REPORT)
        
        cross = result["cross_coverage"]
        assert len(cross) > 0
        
        # Check first cross coverage
        cc = cross[0]
        assert cc["name"] == "cross_size_burst"
        assert cc["coverage"] == 50.0
        assert len(cc["bins"]) > 0
        assert len(cc["uncovered"]) > 0
        
        # Check uncovered cross bins
        assert "<small, wrap>" in cc["uncovered"]
    
    def test_empty_report(self):
        """Test handling of empty report"""
        parser = CoverageParser()
        result = parser.parse("")
        
        assert result["design"] == ""
        assert result["overall_coverage"] == 0.0
        assert len(result["covergroups"]) == 0
        assert len(result["uncovered_bins"]) == 0
    
    def test_malformed_report(self):
        """Test handling of malformed report"""
        parser = CoverageParser()
        malformed = "This is not a valid coverage report"
        
        # Should not crash
        result = parser.parse(malformed)
        assert result is not None
    
    def test_get_coverage_summary(self):
        """Test coverage summary generation"""
        parser = CoverageParser()
        parser.parse(SAMPLE_REPORT)
        
        summary = parser.get_coverage_summary()
        
        assert "total_covergroups" in summary
        assert "total_bins" in summary
        assert "covered_bins" in summary
        assert "uncovered_bins" in summary
        assert summary["total_covergroups"] >= 2


class TestCoverageParserEdgeCases:
    """Test edge cases and error handling"""
    
    def test_bins_without_range(self):
        """Test bins that don't have range specification"""
        report = """
        Covergroup: cg_test
        Coverage: 50.00% (1/2 bins)
        Coverpoint: cp_test
        bin test_bin hits: 100 covered
        bin other_bin hits: 0 UNCOVERED
        """
        
        parser = CoverageParser()
        result = parser.parse(report)
        
        # Should handle bins without ranges
        assert len(result["covergroups"]) > 0
    
    def test_multiple_covergroups(self):
        """Test parsing multiple covergroups"""
        report = """
        Covergroup: cg_first
        Coverage: 100.00% (2/2 bins)
        Coverpoint: cp_first
        bin a hits: 10 covered
        bin b hits: 20 covered
        -------------------------------------------------------
        Covergroup: cg_second
        Coverage: 50.00% (1/2 bins)
        Coverpoint: cp_second
        bin x hits: 5 covered
        bin y hits: 0 UNCOVERED
        """
        
        parser = CoverageParser()
        result = parser.parse(report)
        
        assert len(result["covergroups"]) == 2
        assert result["covergroups"][0]["name"] == "cg_first"
        assert result["covergroups"][1]["name"] == "cg_second"
    
    def test_100_percent_coverage(self):
        """Test report with 100% coverage"""
        report = """
        Design: perfect_design
        Overall Coverage: 100.00%
        
        Covergroup: cg_complete
        Coverage: 100.00% (2/2 bins)
        Coverpoint: cp_complete
        bin all1 hits: 100 covered
        bin all2 hits: 200 covered
        """
        
        parser = CoverageParser()
        result = parser.parse(report)
        
        assert result["overall_coverage"] == 100.0
        assert len(result["uncovered_bins"]) == 0
    
    def test_zero_coverage(self):
        """Test report with 0% coverage"""
        report = """
        Design: empty_design
        Overall Coverage: 0.00%
        
        Covergroup: cg_empty
        Coverage: 0.00% (0/2 bins)
        Coverpoint: cp_empty
        bin none1 hits: 0 UNCOVERED
        bin none2 hits: 0 UNCOVERED
        """
        
        parser = CoverageParser()
        result = parser.parse(report)
        
        assert result["overall_coverage"] == 0.0
        assert len(result["uncovered_bins"]) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])