import unittest
from pathlib import Path
import sys

SFM = Path(__file__).resolve().parents[1] / "skills/s2fm-deadlock/scripts"
sys.path.insert(0, str(SFM))
from camera_frame_audit import project
from kimodo_s2fm import route_constraints


class S2FMHelperTests(unittest.TestCase):
    def test_route_uses_forward_basis_and_canonical_origin(self):
        route = {"frame_count": 90, "forward_xy": [0, 1], "meters_per_unit": 0.01,
                 "waypoints": [{"frame": 0, "xy": [200, 900]},
                               {"frame": 40, "xy": [200, 1100]},
                               {"frame": 89, "xy": [150, 1100]}]}
        result = route_constraints(route)[0]
        self.assertEqual(result["frame_indices"], [0, 40, 89])
        self.assertEqual(result["smooth_root_2d"], [[0, 0], [0, 2], [0.5, 2]])
        with self.assertRaises(ValueError):
            route_constraints(dict(route, frame_count=89))

    def test_camera_projection_distinguishes_aspect_and_back_plane(self):
        self.assertIsNone(project([-1, 0, 0], 65, 1080, 1920))
        point = [100, 0, 65]
        self.assertLess(project(point, 65, 1080, 1920)[1], 1)
        self.assertGreater(project(point, 65, 1920, 1080)[1], 1)
