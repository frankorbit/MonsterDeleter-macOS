import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from location import physical_to_logical, icon_rect


class LocationTests(unittest.TestCase):
    def test_scaled_secondary_monitor_with_negative_origin(self):
        self.assertEqual(physical_to_logical((-1800, 300, -1740, 360),
                         (-1920, 0, 0, 1080), (-1280, 0, 1280, 720)), (-1200, 200, 40, 40))

    def test_details_row_uses_icon_not_entire_row(self):
        x,y,r,b = icon_rect((100,200,1100,224))
        self.assertLessEqual(r-x,24)
        self.assertEqual(b-y,24)

    def test_icon_view_removes_filename(self):
        self.assertEqual(icon_rect((100,200,180,300)), (108,200,172,264))

    def test_checkbox_is_excluded_using_name_column(self):
        self.assertEqual(icon_rect((794,656,1392,680),(831,659,1052,678)), (813,660,829,676))
