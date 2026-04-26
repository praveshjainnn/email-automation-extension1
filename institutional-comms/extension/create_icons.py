import struct
import zlib
import os

os.makedirs("icons", exist_ok=True)

def create_png(width, height, filename):
    def pack_chunk(chunk_type, data):
        c = chunk_type + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)

    # IHDR
    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    ihdr = pack_chunk(b'IHDR', ihdr_data)

    # Build pixel data — deep blue/indigo background with white "M" letter feel
    # Background: #1a1f5e (deep blue) center circle: #4f46e5 (indigo)
    raw_rows = []
    cx, cy = width // 2, height // 2
    r_outer = int(width * 0.46)
    r_inner = int(width * 0.30)

    for y in range(height):
        row = b'\x00'  # filter type None
        for x in range(width):
            dx = x - cx
            dy = y - cy
            dist = (dx*dx + dy*dy) ** 0.5

            if dist <= r_outer:
                # Indigo circle gradient
                t = dist / r_outer
                R = int(79  + t * (30  - 79))
                G = int(70  + t * (50  - 70))
                B = int(229 + t * (100 - 229))
                row += bytes([max(0,min(255,R)), max(0,min(255,G)), max(0,min(255,B))])
            else:
                # Dark navy background
                row += bytes([15, 20, 60])

        raw_rows.append(row)

    # Draw a simple white "M" shape on the icon (only for 48+ sizes)
    if width >= 32:
        raw_rows_list = [bytearray(r) for r in raw_rows]
        # Letter pixels relative to center
        lw = max(2, width // 10)
        lh = max(2, width // 10)
        top  = cy - int(width * 0.22)
        bot  = cy + int(width * 0.22)
        lx1  = cx - int(width * 0.20)
        lx2  = cx
        lx3  = cx + int(width * 0.20)

        def draw_vert(px, py_top, py_bot):
            for py in range(py_top, py_bot+1):
                for px2 in range(px - lw//2, px + lw//2 + 1):
                    if 0 <= py < height and 0 <= px2 < width:
                        idx = 1 + px2*3  # +1 for filter byte
                        raw_rows_list[py][idx]   = 255
                        raw_rows_list[py][idx+1] = 255
                        raw_rows_list[py][idx+2] = 255

        def draw_diag(x0, y0, x1, y1):
            steps = max(abs(x1-x0), abs(y1-y0))
            if steps == 0: return
            for i in range(steps+1):
                px = int(x0 + (x1-x0)*i/steps)
                py = int(y0 + (y1-y0)*i/steps)
                for px2 in range(px - lw//2, px + lw//2 + 1):
                    if 0 <= py < height and 0 <= px2 < width:
                        idx = 1 + px2*3
                        raw_rows_list[py][idx]   = 255
                        raw_rows_list[py][idx+1] = 255
                        raw_rows_list[py][idx+2] = 255

        draw_vert(lx1, top, bot)
        draw_vert(lx3, top, bot)
        draw_diag(lx1, top, cx, cy - int(width*0.05))
        draw_diag(lx3, top, cx, cy - int(width*0.05))

        raw_rows = [bytes(r) for r in raw_rows_list]

    compressed = zlib.compress(b''.join(raw_rows), 9)
    idat = pack_chunk(b'IDAT', compressed)
    iend = pack_chunk(b'IEND', b'')

    signature = b'\x89PNG\r\n\x1a\n'
    with open(filename, 'wb') as f:
        f.write(signature + ihdr + idat + iend)

    print(f"  ✅ Created {filename} ({width}x{height})")

print("\n🎨 Generating InstituteMail extension icons...\n")
create_png(16,  16,  "icons/icon16.png")
create_png(48,  48,  "icons/icon48.png")
create_png(128, 128, "icons/icon128.png")
print("\n✅ All icons created in icons/ folder!\n")
print("👉 Now go back to chrome://extensions/ and click 'Reload' on the extension.\n")
