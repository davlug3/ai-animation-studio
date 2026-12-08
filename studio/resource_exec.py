"""Apply inherited POSIX per-process limits before exec; no threaded preexec_fn."""
import os
import sys

def main():
    import resource
    memory, file_size = map(int, sys.argv[1:3])
    for kind, value in ((resource.RLIMIT_AS,memory),(resource.RLIMIT_FSIZE,file_size)):
        if value:
            _, hard = resource.getrlimit(kind)
            ceiling = value if hard == resource.RLIM_INFINITY else min(hard,value)
            resource.setrlimit(kind,(ceiling,ceiling))
    os.execvp(sys.argv[3],sys.argv[3:])

if __name__ == "__main__":
    main()
