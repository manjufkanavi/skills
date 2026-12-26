#!/usr/bin/env python3
"""Pure-stdlib PNG render stats for headless-emulator verification.

Usage: python3 png-stats.py <shot.png> [more.png ...]
Prints per file: WxH lum_mean lum_std coarse_colors.

Signatures (see SKILL.md signal hierarchy):
  lum~0, colors<=3        -> black/frozen screen (engine dead)
  high lum, low std       -> blank placeholder window (white-screen WOF)
  high std, many colors   -> real UI rendered
  identical before/after tap -> UI not responding
No PIL required — decodes IHDR/IDAT with zlib and un-filters rows manually.
"""
import struct, sys, zlib

def png_stats(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a png'
    pos = 8
    width = height = bitdepth = colortype = None
    idat = b''
    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos+4])[0]
        ctype = data[pos+4:pos+8]
        chunk = data[pos+8:pos+8+length]
        if ctype == b'IHDR':
            width, height, bitdepth, colortype = struct.unpack('>IIBB', chunk[:10])
        elif ctype == b'IDAT':
            idat += chunk
        elif ctype == b'IEND':
            break
        pos += 12 + length
    assert bitdepth == 8, f'bitdepth {bitdepth} unsupported'
    channels = {0: 1, 2: 3, 4: 2, 6: 4}[colortype]
    raw = zlib.decompress(idat)
    stride = width * channels
    out = bytearray()
    prev = bytearray(stride)
    i = 0
    for y in range(height):
        f = raw[i]; i += 1
        line = bytearray(raw[i:i+stride]); i += stride
        if f == 1:
            for x in range(channels, stride):
                line[x] = (line[x] + line[x-channels]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x-channels] if x >= channels else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x-channels] if x >= channels else 0
                b = prev[x]
                c = prev[x-channels] if x >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        out += line
        prev = line
    lum_sum = lum_sq = 0
    n = 0
    colors = set()
    step_x = max(1, width // 60)
    step_y = max(1, height // 60)
    for y in range(0, height, step_y):
        row_off = y * stride
        for x in range(0, width, step_x):
            o = row_off + x * channels
            r, g, b = out[o], out[o+1], out[o+2]
            lum = 0.299*r + 0.587*g + 0.114*b
            lum_sum += lum
            lum_sq += lum*lum
            n += 1
            colors.add((r//24, g//24, b//24))  # coarse 24-level buckets
    mean = lum_sum / n
    std = (lum_sq/n - mean*mean) ** 0.5
    return width, height, mean, std, len(colors)

for p in sys.argv[1:]:
    w, h, m, s, c = png_stats(p)
    print(f'{p}: {w}x{h} lum_mean={m:.1f} lum_std={s:.1f} coarse_colors={c}')
