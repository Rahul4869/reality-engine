def peak():
    try: import resource; return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    except ImportError: return 0
