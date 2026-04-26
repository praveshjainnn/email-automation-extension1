@echo off
echo Creating extension icons...
python -c "
import struct, zlib, os
os.makedirs('icons', exist_ok=True)

def png(w, h, path):
    def chunk(t, d):
        c = t+d
        return struct.pack('>I',len(d))+c+struct.pack('>I',zlib.crc32(c)&0xffffffff)
    ihdr = chunk(b'IHDR', struct.pack('>IIBBBBB',w,h,8,2,0,0,0))
    rows = []
    cx,cy = w//2, h//2
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            dx,dy = x-cx, y-cy
            d = (dx*dx+dy*dy)**0.5
            ro = w*0.46
            if d <= ro:
                t = d/ro
                row += bytearray([int(79+t*(-49)), int(70+t*(-20)), int(229+t*(-129))])
            else:
                row += bytearray([15,20,60])
        rows.append(bytes(row))
    idat = chunk(b'IDAT', zlib.compress(b''.join(rows),9))
    iend = chunk(b'IEND', b'')
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+ihdr+idat+iend)
    print('Created '+path)

png(16,16,'icons/icon16.png')
png(48,48,'icons/icon48.png')
png(128,128,'icons/icon128.png')
print('Done! Now reload the extension in chrome://extensions/')
"
pause
