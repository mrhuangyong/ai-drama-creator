import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from build_grid import SVG_NS, render_grid


class BuildGridTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def frame(self, name, body='<circle cx="16" cy="24" r="8"/>', box='0 0 640 360'):
        path = self.root / f'{name}.svg'
        path.write_text(f'<svg xmlns="{SVG_NS}" viewBox="{box}">{body}</svg>', encoding='utf-8')
        return path

    def panels(self, root):
        return root.findall(f'{{{SVG_NS}}}svg')

    def test_grid_has_only_actual_panels_in_reading_order(self):
        frames = [self.frame(f'shot-{number}', f'<circle cx="{number}" cy="24" r="3"/>')
                  for number in range(1, 4)]
        root = ET.fromstring(render_grid(frames, columns=2))
        panels = self.panels(root)
        self.assertEqual([panel.find(f'{{{SVG_NS}}}circle').get('cx') for panel in panels],
                         ['1', '2', '3'])
        self.assertEqual(panels[0].get('y'), panels[1].get('y'))
        self.assertEqual(panels[0].get('x'), panels[2].get('x'))
        self.assertGreater(int(panels[2].get('y')), int(panels[0].get('y')))

    def test_automatic_layout_keeps_two_landscape_shots_in_a_suitable_board(self):
        root = ET.fromstring(render_grid([self.frame('shot-1'), self.frame('shot-2')]))
        first, second = self.panels(root)
        self.assertEqual(first.get('x'), second.get('x'))
        self.assertGreater(int(second.get('y')), int(first.get('y')))
        self.assertLessEqual(float(root.get('width')) / float(root.get('height')), 2.5)

    def test_background_fills_entire_board_in_raster_export(self):
        root = ET.fromstring(render_grid([self.frame('shot-1'), self.frame('shot-2')]))
        _, _, width, height = root.get('viewBox').split()
        background = root.find(f'{{{SVG_NS}}}rect')
        self.assertEqual((background.get('width'), background.get('height')), (width, height))
        self.assertEqual(background.get('fill'), '#fff')
        self.assertEqual(background.get('opacity', '1'), '1')

    def test_layout_keeps_vertical_frame_ratio_and_limits_raster_size(self):
        frames = [self.frame(f'shot-{i}', box='0 0 1080 1920') for i in range(6)]
        root = ET.fromstring(render_grid(frames, columns=3))
        self.assertEqual(max(int(root.get('width')), int(root.get('height'))), 3840)
        self.assertTrue(all(int(panel.get('width')) / int(panel.get('height')) == 9 / 16
                            for panel in self.panels(root)))

    def test_mixed_frame_shapes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'aspect ratio'):
            render_grid([self.frame('landscape'), self.frame('portrait', box='0 0 360 640')])

    def test_active_or_external_svg_is_rejected(self):
        for body in ('<script>example()</script>', '<path d="M0 0" fill="url(https://example.com/a)"/>',
                     '<g onload="example()"><path d="M0 0"/></g>'):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, 'unsupported'):
                render_grid([self.frame('unsupported', body)])


if __name__ == '__main__':
    unittest.main()
