"""Decode PSP GIM images (indexed 4/8 bit and 16/32 bit, swizzled or linear).  decode(bytes) -> PIL RGBA image"""
import struct
import numpy as np
from PIL import Image
def blocks(g, p=0x10, e=None, out=None):
    out = [] if out is None else out; e = len(g) if e is None else e
    while p + 16 <= e:
        t, _, size, nxt, dat = struct.unpack_from("<HHIII", g, p)
        if t in (2, 3): blocks(g, p + dat, p + size, out)
        elif t in (4, 5): out.append((t, p + dat))
        if t not in (2, 3, 4, 5, 0xFF) or not size: break
        p += size
    return out
def raw(g, p):
    h = struct.unpack_from("<8H", g, p); fmt, sw, w, hh, bpp = h[2], h[3], h[4], h[5], h[6]; off = struct.unpack_from("<I", g, p + 0x1C)[0]
    st = (w * bpp + 7) // 8; st = -(-st // 16) * 16; H = -(-hh // 8) * 8 if sw else hh
    a = np.frombuffer(g, np.uint8, min(st * H, len(g) - p - off), p + off)
    if len(a) < st * H: a = np.concatenate([a, np.zeros(st * H - len(a), np.uint8)])
    if sw: a = a.reshape(H // 8, st // 16, 8, 16).transpose(0, 2, 1, 3)
    return fmt, w, hh, a.reshape(H, st)[:hh]
def color(fmt, a):
    if fmt == 3: return a.reshape(-1, 4)
    v = a.reshape(-1, 2).view("<u2").ravel().astype(np.uint32); o = np.zeros((len(v), 4), np.uint8)
    if fmt == 0: r, gg, b, al = (v & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v >> 11) * 255 // 31, 255
    elif fmt == 1: r, gg, b, al = (v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31, (v >> 15) * 255
    else: r, gg, b, al = (v & 15) * 17, (v >> 4 & 15) * 17, (v >> 8 & 15) * 17, (v >> 12) * 17
    o[:, 0], o[:, 1], o[:, 2], o[:, 3] = r, gg, b, al; return o
def decode(g):
    B = blocks(g); img = next(p for t, p in B if t == 4); pal = next((p for t, p in B if t == 5), None); fmt, w, h, a = raw(g, img)
    if fmt < 4:
        px = color(fmt, a.copy().ravel()).reshape(h, -1, 4)[:, :w]
    else:
        if fmt == 4: i = np.zeros((h, a.shape[1] * 2), np.uint8); i[:, 0::2] = a & 15; i[:, 1::2] = a >> 4
        else: i = a
        pf, pw, ph, pa = raw(g, pal); P = np.zeros((256, 4), np.uint8); c = color(pf, pa.copy().ravel())[:256]; P[:len(c)] = c; px = P[i[:, :w]]
    return Image.fromarray(px.astype(np.uint8), "RGBA")
def _put(g, p, a):
    """write index/pixel rows a (uint8, h x stride) back into image block p of bytearray g"""
    h = struct.unpack_from("<8H", g, p); sw, w, hh, bpp = h[3], h[4], h[5], h[6]; off = struct.unpack_from("<I", g, p + 0x1C)[0]
    st = -(-((w * bpp + 7) // 8) // 16) * 16; H = -(-hh // 8) * 8 if sw else hh; b = np.zeros((H, st), np.uint8); b[:a.shape[0], :a.shape[1]] = a
    if sw: b = b.reshape(H // 8, 8, st // 16, 16).transpose(0, 2, 1, 3)
    g[p + off:p + off + st * H] = b.tobytes()
def encode(g, im):
    """same-size, same-format GIM with the picture im (RGBA).  Indexed images get a new palette (k-means on premultiplied colour)."""
    import cv2
    B = blocks(g); img = next(p for t, p in B if t == 4); pal = next(p for t, p in B if t == 5); fmt, w, h, _ = raw(g, img); pf, pw, ph, pa = raw(g, pal)
    assert fmt in (4, 5) and pf == 3 and im.size == (w, h), (fmt, pf, im.size, w, h); K = min(16 if fmt == 4 else 256, pw * ph)
    px = np.asarray(im.convert("RGBA")).reshape(-1, 4); u, inv, cnt = np.unique(px, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    if len(u) <= K: P = u; idx = inv
    else:
        a = u[:, 3:4] / 255.; f = np.concatenate([u[:, :3] * np.maximum(a, .06), u[:, 3:4] * 1.], 1).astype(np.float32)
        s = np.repeat(f, np.clip(np.sqrt(cnt).astype(int), 1, 40), 0); cv2.setRNGSeed(1)
        _, _, C = cv2.kmeans(s, K, None, (cv2.TERM_CRITERIA_MAX_ITER + cv2.TERM_CRITERIA_EPS, 14, .2), 1, cv2.KMEANS_PP_CENTERS)
        l = np.concatenate([((f[i:i + 4096, None] - C[None]) ** 2).sum(2).argmin(1) for i in range(0, len(f), 4096)]); P = np.zeros((K, 4), np.uint8)
        for k in range(K):
            m = l == k
            if m.any(): wt = cnt[m] * np.maximum(u[m, 3], 8.); P[k, :3] = np.round((u[m, :3] * wt[:, None]).sum(0) / wt.sum()); P[k, 3] = round(float((u[m, 3] * cnt[m]).sum() / cnt[m].sum()))
        idx = l[inv]
    out = bytearray(g); i = idx.reshape(h, w).astype(np.uint8)
    if fmt == 4: i = np.pad(i, ((0, 0), (0, w % 2))); i = i[:, 0::2] | i[:, 1::2] << 4
    q = np.zeros((pw * ph, 4), np.uint8); q[:len(P)] = P; _put(out, img, i); _put(out, pal, q.reshape(ph, pw * 4)); return bytes(out)
