"""Best-effort aggregate watchdog; hard aggregate isolation requires OS quotas/cgroups."""
import os
from pathlib import Path

def directory_bytes(root):
    total=0
    for folder, dirs, files in os.walk(root, followlinks=False):
        for name in files:
            p=Path(folder)/name
            try:
                if not p.is_symlink(): total+=p.stat().st_size
            except FileNotFoundError:
                continue
    return total

def group_rss(group):
    """Linux process group resident bytes, including shared pages conservatively."""
    total=0
    for path in Path("/proc").glob("[0-9]*/stat"):
        try:
            tail=path.read_text().rsplit(")",1)[1].split()
            if int(tail[2])==group:
                total+=max(0,int(tail[21]))*os.sysconf("SC_PAGE_SIZE")
        except (OSError,ValueError,IndexError):
            continue
    return total
