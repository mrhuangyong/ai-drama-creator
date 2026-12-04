"""Assemble static storyboard SVG panels in reading order."""

import argparse
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG_NS)
SHAPES = {'g', 'path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon'}
PAINT = {
    'fill', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin',
    'stroke-dasharray', 'opacity', 'fill-opacity', 'stroke-opacity',
}
SHAPE_ATTRIBUTES = PAINT | {
    'd', 'points', 'transform', 'x', 'y', 'width', 'height', 'rx', 'ry',
    'cx', 'cy', 'r', 'x1', 'x2', 'y1', 'y2',
}


def svg(name):
    return f'{{{SVG_NS}}}{name}'


def read_frame(path):
    root = ET.parse(path).getroot()
    if root.tag != svg('svg') or set(root.attrib) - ({'viewBox', 'width', 'height'} | PAINT):
        raise ValueError(f'{path}: unsupported SVG root or attributes')
    box = re.fullmatch(r'0\s+0\s+([1-9]\d*)\s+([1-9]\d*)', root.get('viewBox', '').strip())
    if not box:
        raise ValueError(f'{path}: expected viewBox="0 0 WIDTH HEIGHT" with positive integers')
    for node in root.iter():
        if node is not root and node.tag not in {svg(shape) for shape in SHAPES}:
            raise ValueError(f'{path}: unsupported SVG element {node.tag}')
        if node is not root and set(node.attrib) - SHAPE_ATTRIBUTES:
            raise ValueError(f'{path}: unsupported SVG attributes on {node.tag}')
        if any(
            not re.fullmatch(r'#[\da-fA-F]{3,8}|[a-zA-Z]+', node.attrib[color])
            for color in ('stroke', 'fill') if color in node.attrib
        ):
            raise ValueError(f'{path}: unsupported paint; use a solid color or none')
    if len(root) == 0:
        raise ValueError(f'{path}: empty storyboard frame')
    return root, int(box[1]), int(box[2])


def board_size(count, columns, width, height, gutter):
    rows = math.ceil(count / columns)
    return columns * (width + gutter) + gutter, rows * (height + gutter) + gutter


def choose_columns(count, width, height, gutter):
    def score(columns):
        board_width, board_height = board_size(count, columns, width, height, gutter)
        ratio = board_width / board_height
        empty = math.ceil(count / columns) * columns - count
        return not 0.4 <= ratio <= 2.5, abs(math.log(ratio)) + 0.25 * empty

    return min(range(2 if count >= 3 else 1, min(count, 4) + 1), key=score)


def render_grid(paths, columns=None):
    if not paths:
        raise ValueError('At least one SVG frame is required')
    frames = [read_frame(path) for path in paths]
    _, width, height = frames[0]
    if any(frame_width * height != frame_height * width for _, frame_width, frame_height in frames):
        raise ValueError('All frames must use the same aspect ratio')

    count = len(frames)
    gutter = max(2, round(min(width, height) * 0.04))
    if columns is None:
        columns = choose_columns(count, width, height, gutter)
    if not 1 <= columns <= count:
        raise ValueError('Column count must be between 1 and the number of frames')
    board_width, board_height = board_size(count, columns, width, height, gutter)
    scale = min(1, 3840 / max(board_width, board_height))
    board = ET.Element(svg('svg'), {
        'viewBox': f'0 0 {board_width} {board_height}',
        'width': str(max(1, round(board_width * scale))),
        'height': str(max(1, round(board_height * scale))),
    })
    ET.SubElement(board, svg('rect'), width=str(board_width), height=str(board_height), fill='#fff')

    for index, (frame, frame_width, frame_height) in enumerate(frames):
        row, column = divmod(index, columns)
        panel = ET.SubElement(board, svg('svg'), {
            **{key: frame.attrib[key] for key in frame.attrib.keys() & PAINT},
            'x': str(gutter + column * (width + gutter)),
            'y': str(gutter + row * (height + gutter)),
            'width': str(width), 'height': str(height),
            'viewBox': frame.attrib['viewBox'], 'overflow': 'hidden',
        })
        panel.extend(frame)
        ET.SubElement(panel, svg('rect'), {
            'x': '0.5', 'y': '0.5', 'width': str(frame_width - 1), 'height': str(frame_height - 1),
            'fill': 'none', 'stroke': '#333', 'stroke-width': '1',
        })
    return ET.tostring(board, encoding='unicode')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-o', '--output', required=True, type=Path, help='Path to the new SVG grid')
    parser.add_argument('--columns', type=int, help='Override the automatic column count')
    parser.add_argument('frames', type=Path, nargs='+', help='Frame SVGs in storyboard reading order')
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != '.svg':
            raise ValueError('Output must have an .svg extension')
        board = render_grid(args.frames, args.columns)
        with args.output.open('x', encoding='utf-8') as output:
            output.write(board + '\n')
    except (OSError, ET.ParseError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
