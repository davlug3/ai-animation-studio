"""Verify PNG chunks and checksums before reusing a rendered frame."""
import struct
import zlib

def complete_png(path):
    try:
        with open(path,"rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n":return False
            header=False; image=False
            while True:
                raw=f.read(8)
                if len(raw)!=8:return False
                size,kind=struct.unpack(">I4s",raw)
                if not header and (kind!=b"IHDR" or size!=13):return False
                if kind==b"IHDR":
                    if header:return False
                    header=True
                crc=zlib.crc32(kind)
                remaining=size
                while remaining:
                    block=f.read(min(remaining,65536))
                    if not block:return False
                    crc=zlib.crc32(block,crc);remaining-=len(block)
                check=f.read(4)
                if len(check)!=4 or struct.unpack(">I",check)[0]!=crc:return False
                if kind==b"IDAT":image=True
                if kind==b"IEND":return size==0 and header and image and f.read(1)==b""
    except OSError:return False
