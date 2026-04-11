#!/usr/bin/env python3
# @ref LLP 0098#execution-phases — bootstrap a buildable mono source skeleton so phase 0 infrastructure can produce real artifacts before full redraw work begins
# @ref LLP 0098#constraints — keep the bootstrap source clearly framed as engineering scaffolding, not the final answer to the 9x15 translation problem

from __future__ import annotations

import argparse
import math
import shutil
import sys
from pathlib import Path

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
from ufoLib2 import Font

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from bdf import parse_bdf, row_to_bits
from common import (
    SRC_DIR,
    expand_coverage_entries,
    glyph_name_for_codepoint,
    load_config,
)


def draw_rect(pen, x0: float, y0: float, x1: float, y1: float) -> None:
    pen.moveTo((x0, y0))
    pen.lineTo((x1, y0))
    pen.lineTo((x1, y1))
    pen.lineTo((x0, y1))
    pen.closePath()


def draw_polygon(pen, points: list[tuple[float, float]]) -> None:
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()


def draw_notdef(glyph, advance_width: int, ascender: int, descender: int) -> None:
    height = ascender - descender
    glyph.width = advance_width
    pen = glyph.getPen()
    inset_x = advance_width * 0.1
    inset_y = height * 0.08
    draw_rect(pen, inset_x, descender + inset_y, advance_width - inset_x, ascender - inset_y)
    diag = advance_width * 0.12
    draw_rect(
        pen,
        inset_x + diag,
        descender + inset_y + diag,
        inset_x + diag * 1.7,
        ascender - inset_y - diag,
    )
    draw_rect(
        pen,
        advance_width - inset_x - diag * 1.7,
        descender + inset_y + diag,
        advance_width - inset_x - diag,
        ascender - inset_y - diag,
    )


def draw_powerline(glyph, codepoint: int, config: dict, bold: bool = False) -> None:
    advance_width = config["advance_width"]
    ascender = config["ascender"]
    descender = config["descender"]
    height = ascender - descender
    stroke = advance_width * (0.14 if bold else 0.1)
    inset = advance_width * 0.08
    glyph.width = advance_width
    pen = glyph.getPen()

    if codepoint == 0xE0B0:
        draw_polygon(
            pen,
            [
                (0, descender),
                (advance_width * 0.62, descender),
                (advance_width, descender + height / 2),
                (advance_width * 0.62, ascender),
                (0, ascender),
            ],
        )
    elif codepoint == 0xE0B2:
        draw_polygon(
            pen,
            [
                (advance_width, descender),
                (advance_width * 0.38, descender),
                (0, descender + height / 2),
                (advance_width * 0.38, ascender),
                (advance_width, ascender),
            ],
        )
    elif codepoint == 0xE0B1:
        draw_polygon(
            pen,
            [
                (inset, descender),
                (inset + stroke, descender),
                (advance_width * 0.72, descender + height / 2),
                (inset + stroke, ascender),
                (inset, ascender),
                (advance_width * 0.58, descender + height / 2),
            ],
        )
    elif codepoint == 0xE0B3:
        draw_polygon(
            pen,
            [
                (advance_width - inset, descender),
                (advance_width - inset - stroke, descender),
                (advance_width * 0.28, descender + height / 2),
                (advance_width - inset - stroke, ascender),
                (advance_width - inset, ascender),
                (advance_width * 0.42, descender + height / 2),
            ],
        )


def coverage_category_map(config: dict) -> dict[int, str]:
    mapping: dict[int, str] = {}
    for entry in expand_coverage_entries(config):
        mapping[entry.codepoint] = entry.category
    return mapping


def cells_for_bdf_glyph(bdf_font, bdf_glyph) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    _, font_height, font_xoff, font_yoff = bdf_font.font_bbox
    font_top = font_yoff + font_height
    top_padding = font_top - (bdf_glyph.bbx_yoff + bdf_glyph.bbx_height)
    for row_index, row in enumerate(bdf_glyph.bitmap_rows):
        bits = row_to_bits(row, bdf_glyph.bbx_width)
        for col_index, bit in enumerate(bits):
            if not bit:
                continue
            global_col = bdf_glyph.bbx_xoff - font_xoff + col_index
            global_row = top_padding + row_index
            cells.add((global_col, global_row))
    return cells


def trace_cell_contours(cells: set[tuple[int, int]]) -> list[list[tuple[int, int]]]:
    edges: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for x, y in cells:
        if (x, y - 1) not in cells:
            edges.setdefault((x, y), []).append((x + 1, y))
        if (x + 1, y) not in cells:
            edges.setdefault((x + 1, y), []).append((x + 1, y + 1))
        if (x, y + 1) not in cells:
            edges.setdefault((x + 1, y + 1), []).append((x, y + 1))
        if (x - 1, y) not in cells:
            edges.setdefault((x, y + 1), []).append((x, y))

    contours: list[list[tuple[int, int]]] = []
    while edges:
        start = next(iter(edges))
        current = start
        nxt = edges[current].pop(0)
        if not edges[current]:
            del edges[current]
        contour = [start]
        previous = start
        while True:
            if nxt == start:
                break
            contour.append(nxt)
            incoming = (nxt[0] - current[0], nxt[1] - current[1])
            previous = current
            current = nxt
            candidates = [candidate for candidate in edges.get(current, []) if candidate != previous]
            if not candidates:
                break

            def turn_priority(candidate: tuple[int, int]) -> tuple[int, int, int]:
                outgoing = (candidate[0] - current[0], candidate[1] - current[1])
                cross = incoming[0] * outgoing[1] - incoming[1] * outgoing[0]
                dot = incoming[0] * outgoing[0] + incoming[1] * outgoing[1]
                if cross > 0:
                    rank = 3
                elif cross == 0 and dot > 0:
                    rank = 2
                else:
                    rank = 1
                return (rank, -candidate[1], candidate[0])

            nxt = max(candidates, key=turn_priority)
            edges[current].remove(nxt)
            if not edges[current]:
                del edges[current]
        contours.append(contour)
    return contours


def compress_contour(contour: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if len(contour) <= 2:
        return contour
    compressed: list[tuple[float, float]] = []
    count = len(contour)
    for index in range(count):
        prev = contour[index - 1]
        curr = contour[index]
        nxt = contour[(index + 1) % count]
        vx1 = curr[0] - prev[0]
        vy1 = curr[1] - prev[1]
        vx2 = nxt[0] - curr[0]
        vy2 = nxt[1] - curr[1]
        cross = vx1 * vy2 - vy1 * vx2
        dot = vx1 * vx2 + vy1 * vy2
        if abs(cross) < 1e-6 and dot >= 0:
            continue
        compressed.append(curr)
    return compressed


def contour_to_font_space(
    contour: list[tuple[int, int]], module_w: float, module_h: float, ascender: int
) -> list[tuple[float, float]]:
    return [(x * module_w, ascender - y * module_h) for x, y in contour]


def polygon_area(points: list[tuple[float, float]]) -> float:
    total = 0.0
    count = len(points)
    for index in range(count):
        x1, y1 = points[index]
        x2, y2 = points[(index + 1) % count]
        total += x1 * y2 - x2 * y1
    return total / 2.0


def offset_contour(points: list[tuple[float, float]], distance: float) -> list[tuple[float, float]]:
    if distance <= 0:
        return points
    orientation = 1 if polygon_area(points) >= 0 else -1
    offset_points: list[tuple[float, float]] = []
    count = len(points)
    for index in range(count):
        prev = points[index - 1]
        curr = points[index]
        nxt = points[(index + 1) % count]
        vin = (curr[0] - prev[0], curr[1] - prev[1])
        vout = (nxt[0] - curr[0], nxt[1] - curr[1])
        len_in = math.hypot(*vin)
        len_out = math.hypot(*vout)
        if len_in == 0 or len_out == 0:
            offset_points.append(curr)
            continue
        if orientation > 0:
            n1 = (vin[1] / len_in, -vin[0] / len_in)
            n2 = (vout[1] / len_out, -vout[0] / len_out)
        else:
            n1 = (-vin[1] / len_in, vin[0] / len_in)
            n2 = (-vout[1] / len_out, vout[0] / len_out)
        shift = (n1[0] + n2[0], n1[1] + n2[1])
        if abs(shift[0]) < 1e-6 and abs(shift[1]) < 1e-6:
            shift = n2
        offset_points.append((curr[0] + distance * shift[0], curr[1] + distance * shift[1]))
    return offset_points


def draw_rounded_contour(pen, contour: list[tuple[float, float]], radius: float) -> None:
    contour = compress_contour(contour)
    if len(contour) < 3:
        return

    entries: list[tuple[float, float]] = []
    exits: list[tuple[float, float]] = []
    corners: list[tuple[float, float]] = []
    count = len(contour)

    for index in range(count):
        prev = contour[index - 1]
        curr = contour[index]
        nxt = contour[(index + 1) % count]
        vin = (curr[0] - prev[0], curr[1] - prev[1])
        vout = (nxt[0] - curr[0], nxt[1] - curr[1])
        len_in = math.hypot(*vin)
        len_out = math.hypot(*vout)
        if len_in == 0 or len_out == 0:
            entries.append(curr)
            exits.append(curr)
            corners.append(curr)
            continue
        nin = (vin[0] / len_in, vin[1] / len_in)
        nout = (vout[0] / len_out, vout[1] / len_out)
        max_radius = min(len_in, len_out) * 0.45
        local_radius = min(radius, max_radius)
        entries.append((curr[0] - nin[0] * local_radius, curr[1] - nin[1] * local_radius))
        exits.append((curr[0] + nout[0] * local_radius, curr[1] + nout[1] * local_radius))
        corners.append(curr)

    pen.moveTo(exits[-1])
    for index in range(count):
        pen.lineTo(entries[index])
        pen.qCurveTo(corners[index], exits[index])
    pen.closePath()


def draw_smoothed_bdf_glyph(glyph, bdf_font, bdf_glyph, config: dict, bold: bool = False) -> None:
    columns = config["analysis_grid"]["columns"]
    rows = config["analysis_grid"]["rows"]
    advance_width = config["advance_width"]
    ascender = config["ascender"]
    descender = config["descender"]
    module_w = advance_width / columns
    module_h = (ascender - descender) / rows
    generation = config["outline_generation"]
    corner_ratio = generation["bold_corner_radius_ratio"] if bold else generation["corner_radius_ratio"]
    corner_radius = min(module_w, module_h) * corner_ratio
    expand = min(module_w, module_h) * generation["bold_expand_ratio"] if bold else 0.0

    glyph.width = advance_width
    pen = glyph.getPen()
    cells = cells_for_bdf_glyph(bdf_font, bdf_glyph)
    contours = trace_cell_contours(cells)
    for contour in contours:
        font_contour = contour_to_font_space(contour, module_w, module_h, ascender)
        if expand:
            font_contour = offset_contour(font_contour, expand)
        draw_rounded_contour(pen, font_contour, corner_radius)


def draw_bdf_bitmap(glyph, bdf_font, bdf_glyph, config: dict, bold: bool = False) -> None:
    columns = config["analysis_grid"]["columns"]
    rows = config["analysis_grid"]["rows"]
    advance_width = config["advance_width"]
    ascender = config["ascender"]
    descender = config["descender"]
    module_w = advance_width / columns
    module_h = (ascender - descender) / rows
    font_width, font_height, font_xoff, font_yoff = bdf_font.font_bbox
    font_top = font_yoff + font_height
    top_padding = font_top - (bdf_glyph.bbx_yoff + bdf_glyph.bbx_height)
    bleed = min(module_w, module_h) * (0.08 if bold else 0.0)

    glyph.width = advance_width
    pen = glyph.getPen()

    for row_index, row in enumerate(bdf_glyph.bitmap_rows):
        bits = row_to_bits(row, bdf_glyph.bbx_width)
        for col_index, bit in enumerate(bits):
            if not bit:
                continue
            global_col = bdf_glyph.bbx_xoff - font_xoff + col_index
            global_row = top_padding + row_index
            x0 = max(0.0, global_col * module_w - bleed)
            x1 = min(float(advance_width), (global_col + 1) * module_w + bleed)
            y1 = ascender - global_row * module_h + bleed
            y0 = ascender - (global_row + 1) * module_h - bleed
            y0 = max(float(descender), y0)
            y1 = min(float(ascender), y1)
            draw_rect(pen, x0, y0, x1, y1)


def configured_codepoints(config: dict) -> list[int]:
    return sorted({entry.codepoint for entry in expand_coverage_entries(config)})


def make_font(style: dict, config: dict, bdf_font, destination: Path) -> None:
    font = Font()
    font.info.familyName = config["family_name"]
    font.info.styleName = style["name"]
    font.info.unitsPerEm = config["upm"]
    font.info.ascender = config["ascender"]
    font.info.descender = config["descender"]
    font.info.xHeight = config["x_height"]
    font.info.capHeight = config["cap_height"]
    font.info.openTypeHheaAscender = config["ascender"]
    font.info.openTypeHheaDescender = config["descender"]
    font.info.openTypeHheaLineGap = config["line_gap"]
    font.info.openTypeOS2TypoAscender = config["ascender"]
    font.info.openTypeOS2TypoDescender = config["descender"]
    font.info.openTypeOS2TypoLineGap = config["line_gap"]
    font.info.openTypeOS2WinAscent = config["ascender"]
    font.info.openTypeOS2WinDescent = abs(config["descender"])
    font.info.openTypeOS2WeightClass = style["weight_class"]
    font.info.openTypeOS2WidthClass = 5
    font.info.openTypeOS2Panose = [2, 0, 6 if style["weight_class"] < 700 else 8, 9, 0, 0, 0, 0, 0, 0]
    font.info.postscriptFontName = f"ExposureMono-{style['name']}"
    font.info.postscriptIsFixedPitch = True
    font.info.italicAngle = style["italic_angle"]
    font.info.versionMajor = 0
    font.info.versionMinor = 1
    font.info.openTypeOS2VendorID = "EXPO"
    font.info.note = "Autogenerated bootstrap source from the vendored 9x15 bitmap for engineering and QA scaffolding."

    glyph_order = [".notdef"]
    notdef = font.newGlyph(".notdef")
    draw_notdef(notdef, config["advance_width"], config["ascender"], config["descender"])

    space = font.newGlyph("space")
    space.width = config["advance_width"]
    space.unicodes = [0x20]
    glyph_order.append("space")

    bold = style["weight_class"] >= 700
    category_map = coverage_category_map(config)
    pixel_categories = set(config["outline_generation"]["pixel_categories"])
    for codepoint in configured_codepoints(config):
        if codepoint == 0x20:
            continue
        name = glyph_name_for_codepoint(codepoint)
        glyph = font.newGlyph(name)
        glyph.unicodes = [codepoint]
        bdf_glyph = bdf_font.get(codepoint)
        if bdf_glyph is not None:
            category = category_map.get(codepoint, "")
            if category in pixel_categories:
                draw_bdf_bitmap(glyph, bdf_font, bdf_glyph, config, bold=bold)
            else:
                draw_smoothed_bdf_glyph(glyph, bdf_font, bdf_glyph, config, bold=bold)
        elif 0xE0B0 <= codepoint <= 0xE0B3:
            draw_powerline(glyph, codepoint, config, bold=bold)
        else:
            del font[name]
            continue
        glyph_order.append(name)

    font.lib["public.glyphOrder"] = glyph_order
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        shutil.rmtree(destination)
    font.save(destination, overwrite=True)


def write_designspace(config: dict) -> None:
    designspace = DesignSpaceDocument()
    axis = AxisDescriptor()
    axis.name = "Weight"
    axis.tag = "wght"
    axis.minimum = 400
    axis.maximum = 700
    axis.default = 400
    designspace.addAxis(axis)

    for style in config["styles"]:
        source = SourceDescriptor()
        source.familyName = config["family_name"]
        source.styleName = style["name"]
        source.filename = f"../ufo/ExposureMono-{style['name']}.ufo"
        source.name = style["name"]
        source.location = {"Weight": style["weight_class"]}
        source.copyInfo = True
        source.copyLib = True
        source.copyGroups = True
        source.copyFeatures = True
        if style["name"] == "Regular":
            source.copyKerning = True
        designspace.addSource(source)

        instance = InstanceDescriptor()
        instance.familyName = config["family_name"]
        instance.styleName = style["name"]
        instance.filename = f"../instances/ExposureMono-{style['name']}.ufo"
        instance.name = f"{config['family_name']} {style['name']}"
        instance.location = {"Weight": style["weight_class"]}
        designspace.addInstance(instance)

    destination = SRC_DIR / "designspace" / "ExposureMono.designspace"
    destination.parent.mkdir(parents=True, exist_ok=True)
    designspace.write(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap Exposure Mono UFO sources from the vendored 9x15 bitmap.")
    parser.add_argument(
        "--bdf",
        type=Path,
        default=Path("fonts/exposure-mono/refs/9x15/9x15.bdf"),
        help="Path to the vendored 9x15 BDF.",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing UFO sources and designspace.")
    args = parser.parse_args()

    config = load_config()
    bdf_font = parse_bdf(args.bdf)

    for style in config["styles"]:
        destination = SRC_DIR / "ufo" / f"ExposureMono-{style['name']}.ufo"
        if destination.exists() and not args.force:
            continue
        make_font(style, config, bdf_font, destination)

    designspace_path = SRC_DIR / "designspace" / "ExposureMono.designspace"
    if args.force or not designspace_path.exists():
        write_designspace(config)

    print("Bootstrapped sources in", SRC_DIR)


if __name__ == "__main__":
    main()
