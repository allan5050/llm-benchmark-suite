"""
Unit tests for image naming utility functions.
"""

import pytest
from pathlib import Path
from src.utils.image_naming import (
    generate_friendly_image_name,
    get_image_display_name,
    create_image_name_mapping,
    truncate_filename
)


class TestImageNaming:
    """Test suite for image naming utility functions."""

    def test_generate_friendly_image_name_receipt(self):
        """Test that receipt content generates correct friendly name."""
        content = """
        S-MARKET TULLINPUOMI
        HOK-Elanto Liiketoiminta Oy, 1837957-3
        CARD TRANSACTION
        MASTERCARD
        """
        result = generate_friendly_image_name("test_receipt.jpg", content)
        assert result == "Receipt"

    def test_generate_friendly_image_name_menu(self):
        """Test that menu content generates correct friendly name."""
        content = """
        TODAY'S MENU
        Seared Rosemary Chicken Breast Filet
        Pasta Duet of Fire Roasted Vegetable Ravioli
        Thai Chicken Salad with Sesame Ginger Dressing
        """
        result = generate_friendly_image_name("test_menu.jpg", content)
        assert result == "Menu"

    def test_generate_friendly_image_name_shopping_list(self):
        """Test that shopping list content generates correct friendly name."""
        content = """
        Kulta, ikävöin sinua
        puuttuu 1 kg omenoita, 1 pkt pastaa,
        etikka, kaurahiutaleet, wc-paperi
        """
        result = generate_friendly_image_name("test_shopping.jpg", content)
        assert result == "Shopping"

    def test_generate_friendly_image_name_product_comparison(self):
        """Test that product comparison content generates correct friendly name."""
        content = """
        Recommendation Table
        Headset                Country of Origin    Mac Integration
        Apple Vision Pro       USA                  Native, best
        Meta Quest 3/Pro 2     USA                  Good (Virtual Desktop)
        """
        result = generate_friendly_image_name("test_comparison.jpg", content)
        assert result == "Product Comp"

    def test_generate_friendly_image_name_travel_info(self):
        """Test that travel/service content generates correct friendly name."""
        content = """
        SETTLING IN                                 1ST SERVICE
        • Pillow / Kussen                             • Hot Towel / Warme handdoek
        • Blanket / Deken                             • Meal and Beverage / Maaltijd en drankje
        • Earbuds / Oordopjes                         • Water Bottle / Fles water
        • Sleep Kits / Slaapkit
        • In-Flight Entertainment / Entertainment
        • Wi-Fi / Wifi
        """
        result = generate_friendly_image_name("test_travel.jpg", content)
        assert result == "Travel"

    def test_generate_friendly_image_name_short_document(self):
        """Test that short content generates appropriate friendly name."""
        content = "Just a short note"
        result = generate_friendly_image_name("test_short.jpg", content)
        assert result == "Note"

    def test_generate_friendly_image_name_medium_document(self):
        """Test that medium content generates appropriate friendly name."""
        content = """
        Line 1
        Line 2
        Line 3
        Line 4
        Line 5
        Line 6
        Line 7
        """
        result = generate_friendly_image_name("test_medium.jpg", content)
        assert result == "Medium"

    def test_generate_friendly_image_name_long_document(self):
        """Test that long content generates appropriate friendly name."""
        content = """
        Line 1
        Line 2
        Line 3
        Line 4
        Line 5
        Line 6
        Line 7
        Line 8
        Line 9
        Line 10
        """
        result = generate_friendly_image_name("test_long.jpg", content)
        assert result == "Long"

    def test_generate_friendly_image_name_unknown_content(self):
        """Test that unknown content generates fallback friendly name."""
        content = "Some random text that doesn't match any patterns"
        result = generate_friendly_image_name("test_unknown.jpg", content)
        assert result == "Note"

    def test_get_image_display_name_with_filename(self):
        """Test that display name includes filename when requested."""
        content = "Receipt content with card transaction"
        result = get_image_display_name("receipt_123.jpg", content, include_filename=True)
        assert "Receipt" in result
        assert "receipt_123.jpg" in result

    def test_get_image_display_name_without_filename(self):
        """Test that display name excludes filename when not requested."""
        content = "Receipt content with card transaction"
        result = get_image_display_name("receipt_123.jpg", content, include_filename=False)
        assert result == "Receipt"
        assert "receipt_123.jpg" not in result

    def test_get_image_display_name_path_handling(self):
        """Test that display name handles full paths correctly."""
        content = "Receipt content"
        result = get_image_display_name("/path/to/receipt_123.jpg", content, include_filename=True)
        assert "receipt_123.jpg" in result
        assert "/path/to/" not in result

    def test_create_image_name_mapping(self):
        """Test that image name mapping is created correctly."""
        # Mock benchmark results
        class MockResult:
            def __init__(self, image_name, ground_truth):
                self.image_name = image_name
                self.ground_truth = ground_truth

        mock_results = [
            MockResult("receipt.jpg", "S-MARKET TULLINPUOMI CARD TRANSACTION"),
            MockResult("menu.jpg", "TODAY'S MENU Seared Chicken"),
            MockResult("unknown.jpg", "Random content")
        ]

        mapping = create_image_name_mapping(mock_results)
        
        assert "receipt.jpg" in mapping
        assert "menu.jpg" in mapping
        assert "unknown.jpg" in mapping
        assert "Receipt" in mapping["receipt.jpg"]
        assert "Menu" in mapping["menu.jpg"]
        assert "Note" in mapping["unknown.jpg"]

    def test_create_image_name_mapping_missing_ground_truth(self):
        """Test that mapping handles missing ground truth gracefully."""
        class MockResult:
            def __init__(self, image_name, ground_truth=None):
                self.image_name = image_name
                self.ground_truth = ground_truth

        mock_results = [
            MockResult("receipt.jpg", "S-MARKET CARD TRANSACTION"),
            MockResult("no_ground_truth.jpg"),  # Missing ground truth
        ]

        mapping = create_image_name_mapping(mock_results)
        
        # Should only include results with ground truth
        assert "receipt.jpg" in mapping
        assert "no_ground_truth.jpg" not in mapping

    def test_case_insensitive_pattern_matching(self):
        """Test that pattern matching is case insensitive."""
        content = "CARD TRANSACTION MASTERCARD"  # All caps
        result = generate_friendly_image_name("test.jpg", content)
        assert result == "Receipt"

        content = "card transaction mastercard"  # All lowercase
        result = generate_friendly_image_name("test.jpg", content)
        assert result == "Receipt"

        content = "Card Transaction MasterCard"  # Mixed case
        result = generate_friendly_image_name("test.jpg", content)
        assert result == "Receipt"

    def test_truncate_filename_short(self):
        """Test that short filenames are not truncated."""
        result = truncate_filename("short.txt", max_length=20)
        assert result == "short.txt"

    def test_truncate_filename_long(self):
        """Test that long filenames are properly truncated."""
        result = truncate_filename("very_long_filename_that_needs_truncation.txt", max_length=20)
        assert len(result) <= 20
        assert result.endswith(".txt")
        assert "..." in result

    def test_truncate_filename_no_extension(self):
        """Test truncation of filenames without extensions."""
        result = truncate_filename("very_long_filename_without_extension", max_length=15)
        assert len(result) <= 15
        assert "..." in result

    def test_truncate_filename_very_short_max(self):
        """Test truncation with very short max length."""
        result = truncate_filename("long_filename.txt", max_length=8)
        assert len(result) <= 8
        assert "..." in result

    def test_get_image_display_name_with_truncation(self):
        """Test that display name uses truncated filename when requested."""
        content = "Receipt content"
        result = get_image_display_name("very_long_filename_that_needs_truncation.txt", content, max_filename_length=15)
        assert "Receipt" in result
        assert len(result) <= 25  # Receipt + space + parentheses + truncated filename
        assert "..." in result
