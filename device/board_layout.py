"""Pixel layout shared by the MatrixPortal firmware and the desktop preview."""

AMBER = 0xFF9900
RED = 0xFF2020
GREEN = 0x20FF40
CYAN = 0x20CFFF

LABEL_LAYOUT = {
    "route": (0, 5, RED),
    "title": (12, 5, GREEN),
    "in_next": (19, 16, AMBER),
    "in_follow": (50, 16, AMBER),
    "out_next": (19, 27, AMBER),
    "out_follow": (50, 27, AMBER),
}
ROW_LAYOUT = ((0, 12, CYAN), (0, 23, CYAN))


def follow_x(text):
    return 46 if text == "DUE" else 50


SMALL_GLYPHS = {
    "0": ("111", "101", "101", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "010", "010", "111"),
    "2": ("111", "001", "001", "111", "100", "100", "111"),
    "3": ("111", "001", "001", "111", "001", "001", "111"),
    "4": ("101", "101", "101", "111", "001", "001", "001"),
    "5": ("111", "100", "100", "111", "001", "001", "111"),
    "6": ("111", "100", "100", "111", "101", "101", "111"),
    "7": ("111", "001", "001", "010", "010", "100", "100"),
    "8": ("111", "101", "101", "111", "101", "101", "111"),
    "9": ("111", "101", "101", "111", "001", "001", "111"),
    "D": ("110", "101", "101", "101", "101", "101", "110"),
    "I": ("111", "010", "010", "010", "010", "010", "111"),
    "N": ("101", "111", "111", "111", "101", "101", "101"),
    "O": ("111", "101", "101", "101", "101", "101", "111"),
    "T": ("111", "010", "010", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "101", "101", "111"),
    "E": ("111", "100", "100", "110", "100", "100", "111"),
    "S": ("111", "100", "100", "111", "001", "001", "111"),
    "W": ("101", "101", "101", "101", "111", "111", "101"),
    "A": ("111", "101", "101", "111", "101", "101", "101"),
    "B": ("110", "101", "101", "110", "101", "101", "110"),
    "C": ("111", "100", "100", "100", "100", "100", "111"),
    "F": ("111", "100", "100", "110", "100", "100", "100"),
    "G": ("111", "100", "100", "101", "101", "101", "111"),
    "H": ("101", "101", "101", "111", "101", "101", "101"),
    "J": ("001", "001", "001", "001", "001", "101", "111"),
    "K": ("101", "101", "110", "100", "110", "101", "101"),
    "L": ("100", "100", "100", "100", "100", "100", "111"),
    "M": ("101", "111", "111", "101", "101", "101", "101"),
    "P": ("110", "101", "101", "110", "100", "100", "100"),
    "Q": ("111", "101", "101", "101", "101", "110", "001"),
    "R": ("110", "101", "101", "110", "101", "101", "101"),
    "V": ("101", "101", "101", "101", "101", "101", "010"),
    "X": ("101", "101", "101", "010", "101", "101", "101"),
    "Y": ("101", "101", "101", "010", "010", "010", "010"),
    "Z": ("111", "001", "001", "010", "100", "100", "111"),
    "+": ("000", "010", "010", "111", "010", "010", "000"),
    "-": ("000", "000", "000", "111", "000", "000", "000"),
    ":": ("0", "1", "1", "0", "1", "1", "0"),
    " ": ("0", "0", "0", "0", "0", "0", "0"),
}


def draw_small(bitmap, text, gap=1):
    bitmap.fill(0)
    cursor = 0
    for character in text:
        rows = SMALL_GLYPHS.get(character, SMALL_GLYPHS["-"])
        width = len(rows[0])
        if cursor + width > bitmap.width:
            break
        for y, row in enumerate(rows):
            for x, pixel in enumerate(row):
                if pixel == "1":
                    bitmap[cursor + x, y] = 1
        cursor += width + gap


# Each field has a top-left pixel, glyph scale and RGB color.
FIELD_NAMES = ("badge", "title", "label1", "label2", "value1", "value2", "follow1", "follow2")
PRESETS = {
    "columns": ((0, 0, 1, AMBER), (10, 0, 1, 0xE5E5DA),
                (0, 10, 1, CYAN), (32, 10, 1, CYAN),
                (0, 18, 2, 0xE5E5DA), (32, 18, 2, 0xE5E5DA),
                (0, 0, 0, AMBER), (0, 0, 0, AMBER)),
    "rows": ((0, 0, 1, AMBER), (12, 0, 1, 0xE5E5DA),
             (0, 12, 1, CYAN), (0, 24, 1, CYAN),
             (22, 12, 1, 0xE5E5DA), (22, 24, 1, 0xE5E5DA),
             (50, 12, 1, AMBER), (50, 24, 1, AMBER)),
}
SMALL_GLYPHS.update({
    "/": ("001", "001", "010", "010", "010", "100", "100"),
    "&": ("010", "101", "010", "100", "101", "101", "011"),
    ".": ("0", "0", "0", "0", "0", "1", "1"),
})


# Uppercase display subset of CircuitPython tools/fonts/ter-u12n.bdf.
# Each byte is one five-pixel row, most significant pixel first.
# Copyright (C) 2018 Dimitar Toshkov Zhekov
# SIL OPEN FONT LICENSE
#
# Version 1.1 - 26 February 2007
#
# PREAMBLE
#
# The goals of the Open Font License (OFL) are to stimulate worldwide development of collaborative font projects, to support the font creation efforts of academic and linguistic communities, and to provide a free and open framework in which fonts may be shared and improved in partnership with others.
#
# The OFL allows the licensed fonts to be used, studied, modified and redistributed freely as long as they are not sold by themselves. The fonts, including any derivative works, can be bundled, embedded, redistributed and/or sold with any software provided that any reserved names are not used by derivative works. The fonts and derivatives, however, cannot be released under any other type of license. The requirement for fonts to remain under this license does not apply to any document created using the fonts or their derivatives.
#
# DEFINITIONS
#
# "Font Software" refers to the set of files released by the Copyright Holder(s) under this license and clearly marked as such. This may include source files, build scripts and documentation.
#
# "Reserved Font Name" refers to any names specified as such after the copyright statement(s).
#
# "Original Version" refers to the collection of Font Software components as distributed by the Copyright Holder(s).
#
# "Modified Version" refers to any derivative made by adding to, deleting, or substituting — in part or in whole — any of the components of the Original Version, by changing formats or by porting the Font Software to a new environment.
#
# "Author" refers to any designer, engineer, programmer, technical writer or other person who contributed to the Font Software.
#
# PERMISSION & CONDITIONS
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of the Font Software, to use, study, copy, merge, embed, modify, redistribute, and sell modified and unmodified copies of the Font Software, subject to the following conditions:
#
# 1) Neither the Font Software nor any of its individual components, in Original or Modified Versions, may be sold by itself.
#
# 2) Original or Modified Versions of the Font Software may be bundled, redistributed and/or sold with any software, provided that each copy contains the above copyright notice and this license. These can be included either as stand-alone text files, human-readable headers or in the appropriate machine-readable metadata fields within text or binary files as long as those fields can be easily viewed by the user.
#
# 3) No Modified Version of the Font Software may use the Reserved Font Name(s) unless explicit written permission is granted by the corresponding Copyright Holder. This restriction only applies to the primary font name as presented to the users.
#
# 4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font Software shall not be used to promote, endorse or advertise any Modified Version, except to acknowledge the contribution(s) of the Copyright Holder(s) and the Author(s) or with their explicit written permission.
#
# 5) The Font Software, modified or unmodified, in part or in whole, must be distributed entirely under this license, and must not be distributed under any other license. The requirement for fonts to remain under this license does not apply to any document created using the Font Software.
#
# TERMINATION
#
# This license becomes null and void if any of the above conditions are not met.
#
# DISCLAIMER
#
# THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM OTHER DEALINGS IN THE FONT SOFTWARE.
TERMINAL_ROWS = {
    'A': b'\x0e\x11\x11\x11\x1f\x11\x11\x11',
    'B': b'\x1e\x11\x11\x1e\x11\x11\x11\x1e',
    'C': b'\x0e\x11\x10\x10\x10\x10\x11\x0e',
    'D': b'\x1c\x12\x11\x11\x11\x11\x12\x1c',
    'E': b'\x1f\x10\x10\x1e\x10\x10\x10\x1f',
    'F': b'\x1f\x10\x10\x1e\x10\x10\x10\x10',
    'G': b'\x0e\x11\x10\x10\x17\x11\x11\x0e',
    'H': b'\x11\x11\x11\x1f\x11\x11\x11\x11',
    'I': b'\x0e\x04\x04\x04\x04\x04\x04\x0e',
    'J': b'\x07\x02\x02\x02\x02\x12\x12\x0c',
    'K': b'\x11\x12\x14\x18\x18\x14\x12\x11',
    'L': b'\x10\x10\x10\x10\x10\x10\x10\x1f',
    'M': b'\x11\x1b\x15\x15\x11\x11\x11\x11',
    'N': b'\x11\x11\x19\x15\x13\x11\x11\x11',
    'O': b'\x0e\x11\x11\x11\x11\x11\x11\x0e',
    'P': b'\x1e\x11\x11\x11\x1e\x10\x10\x10',
    'Q': b'\x0e\x11\x11\x11\x11\x11\x15\x0e',
    'R': b'\x1e\x11\x11\x11\x1e\x14\x12\x11',
    'S': b'\x0e\x11\x10\x0e\x01\x01\x11\x0e',
    'T': b'\x1f\x04\x04\x04\x04\x04\x04\x04',
    'U': b'\x11\x11\x11\x11\x11\x11\x11\x0e',
    'V': b'\x11\x11\x11\n\n\n\x04\x04',
    'W': b'\x11\x11\x11\x11\x15\x15\x1b\x11',
    'X': b'\x11\x11\n\x04\x04\n\x11\x11',
    'Y': b'\x11\x11\n\n\x04\x04\x04\x04',
    'Z': b'\x1f\x01\x02\x04\x08\x10\x10\x1f',
    '0': b'\x0e\x11\x13\x15\x19\x11\x11\x0e',
    '1': b'\x04\x0c\x04\x04\x04\x04\x04\x0e',
    '2': b'\x0e\x11\x11\x01\x02\x04\x08\x1f',
    '3': b'\x0e\x11\x01\x06\x01\x01\x11\x0e',
    '4': b'\x01\x03\x05\t\x11\x1f\x01\x01',
    '5': b'\x1f\x10\x10\x1e\x01\x01\x11\x0e',
    '6': b'\x0e\x10\x10\x1e\x11\x11\x11\x0e',
    '7': b'\x1f\x01\x01\x02\x02\x04\x04\x04',
    '8': b'\x0e\x11\x11\x0e\x11\x11\x11\x0e',
    '9': b'\x0e\x11\x11\x11\x0f\x01\x01\x0e',
    ' ': b'\x00\x00\x00\x00\x00\x00\x00\x00',
    '-': b'\x00\x00\x00\x00\x1f\x00\x00\x00',
    '/': b'\x01\x01\x02\x02\x04\x04\x08\x08',
    '&': b'\x04\n\n\x04\r\x12\x12\r',
    '.': b'\x00\x00\x00\x00\x00\x00\x04\x04',
    '+': b'\x00\x00\x04\x04\x1f\x04\x04\x00',
    ':': b'\x00\x00\x04\x04\x00\x00\x04\x04',
    '!': b'\x04\x04\x04\x04\x04\x00\x04\x04',
}


BIKE_FIELDS = ("bikeLabel1", "bikeCount1", "bikeLabel2", "bikeCount2")


def validate_layout(fields, extra=(), expected=None):
    required = expected or FIELD_NAMES + extra
    if not isinstance(fields, dict) or set(fields) != set(required):
        raise ValueError("layout.json has unknown or missing fields")
    for name in required:
        field = fields[name]
        if not isinstance(field, (list, tuple)) or len(field) not in (4, 5) or any(type(n) is not int for n in field):
            raise ValueError("Invalid layout field " + name)
        if len(field) == 5 and field[4] != 1:
            raise ValueError("Invalid terminal font flag")
        x, y, scale, color = field[:4]
        if not (0 <= x < 64 and 0 <= y < 32 and 0 <= scale <= 2 and 0 <= color <= 0xffffff):
            raise ValueError("Invalid layout field " + name)
    return fields


def paint_field(bitmap, text, field, ink, name=""):
    x, y, scale, _ = field[:4]
    if not scale:
        return
    if len(field) == 5:
        if name.startswith("follow") and text == "DUE":
            x -= 4 * scale
        for char in text:
            rows = TERMINAL_ROWS.get(char, TERMINAL_ROWS["-"])
            narrow = char == ":" and name.startswith("value")
            left = x - (2 * scale if narrow else 0)
            for dy, mask in enumerate(rows):
                for dx in range(5):
                    if mask & (16 >> dx):
                        for iy in range(y + dy * scale, min(32, y + (dy + 1) * scale)):
                            for ix in range(max(0, left + dx * scale), min(64, left + (dx + 1) * scale)):
                                bitmap[ix, iy] = ink
            x += (2 if narrow else 6) * scale
        return
    for char in text:
        glyph = SMALL_GLYPHS.get(char, SMALL_GLYPHS["-"])
        for dy, line in enumerate(glyph):
            for dx, bit in enumerate(line):
                if bit == "1":
                    for iy in range(y + dy * scale, min(32, y + (dy + 1) * scale)):
                        for ix in range(x + dx * scale, min(64, x + (dx + 1) * scale)):
                            bitmap[ix, iy] = ink
        x += (len(glyph[0]) + 1) * scale
