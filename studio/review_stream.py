"""Bounded-memory single-range streaming for registered review media."""
import re
import mimetypes
import os

def byte_range(header, size):
    if not header:
        return 0, size - 1
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
    if not match or not any(match.groups()) or size <= 0:
        raise ValueError("Invalid range")
    first,last = match.groups()
    if not first:
        if int(last) <= 0:
            raise ValueError("Invalid suffix")
        return max(0,size-int(last)),size-1
    start=int(first)
    end=min(size-1,int(last)) if last else size-1
    if start >= size or end < start:
        raise ValueError("Unsatisfiable range")
    return start,end

def serve(handler, path, head=False):
    with path.open("rb") as stream:
        size=os.fstat(stream.fileno()).st_size
        header=handler.headers.get("Range")
        try:
            start,end=byte_range(header,size)
        except ValueError:
            handler.send_response(416)
            handler.send_header("Content-Range",f"bytes */{size}")
            handler.send_header("Content-Length","0")
            handler.end_headers()
            return
        handler.send_response(206 if header else 200)
        handler.send_header("Content-Type",mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        handler.send_header("X-Content-Type-Options","nosniff")
        handler.send_header("Cache-Control","no-store")
        handler.send_header("Accept-Ranges","bytes")
        handler.send_header("Content-Length",str(end-start+1))
        if header:
            handler.send_header("Content-Range",f"bytes {start}-{end}/{size}")
        handler.end_headers()
        if head:
            return
        stream.seek(start)
        remaining=end-start+1
        while remaining:
            chunk=stream.read(min(remaining,65536))
            if not chunk: break
            handler.wfile.write(chunk)
            remaining-=len(chunk)
