import struct, tempfile, unittest, zlib
from pathlib import Path
from studio.frame_integrity import complete_png

def png():
    def chunk(kind,data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\xff\0\0'))+chunk(b'IEND',b'')

class FrameIntegrityTests(unittest.TestCase):
    def test_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'frame.png';self.assertFalse(complete_png(p))
            data=png();p.write_bytes(data);self.assertTrue(complete_png(p))
            for bad in (data[:-1],data+b'x',data[:45]+bytes([data[45]^1])+data[46:],b'broken'):
                p.write_bytes(bad);self.assertFalse(complete_png(p))
