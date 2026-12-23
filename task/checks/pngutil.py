# -*- coding: utf-8 -*-
"""极简 PNG 解码与像素比对（只用标准库），用于视觉基线核对。"""
import struct
import zlib


def read_png(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a png: %s" % path
    pos = 8
    idat = []
    w = h = bit = ctype = None
    while pos < len(data):
        ln, typ = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, bit, ctype, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
            assert bit == 8 and interlace == 0, "unsupported png (bit=%s interlace=%s)" % (bit, interlace)
        elif typ == b"IDAT":
            idat.append(chunk)
        elif typ == b"IEND":
            break
    channels = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(b"".join(idat))
    stride = w * channels
    rows = []
    prev = bytearray(stride)
    p = 0
    for _ in range(h):
        ft = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 255
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        rows.append(line)
        prev = line
    return w, h, channels, rows


def diff_ratio(path_a, path_b, tolerance=8, ignore_top=0):
    """返回 (不一致像素占比, 不一致像素数, 总像素数, 尺寸是否一致)。任一道差异 > tolerance 记不一致。"""
    wa, ha, ca, ra = read_png(path_a)
    wb, hb, cb, rb = read_png(path_b)
    if (wa, ha) != (wb, hb):
        return 1.0, wa * ha, wa * ha, False
    bad = 0
    step_a = ca
    step_b = cb
    for y in range(ignore_top, ha):
        a = ra[y]
        b = rb[y]
        if a == b:
            continue
        for x in range(wa):
            ia = x * step_a
            ib = x * step_b
            d = max(abs(a[ia] - b[ib]), abs(a[ia + 1] - b[ib + 1]), abs(a[ia + 2] - b[ib + 2]))
            if d > tolerance:
                bad += 1
    total = (ha - ignore_top) * wa
    return bad / float(total), bad, total, True
