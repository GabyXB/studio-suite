"""guard_run.py <log> <cmd...>: run one job, stop only that job if free RAM falls under 1 GB; prints the lowest free RAM."""
import ctypes, subprocess, sys, time
class M(ctypes.Structure):
    _fields_ = [('l', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in 'tp ap tpf apf tv av ae'.split()]
def free():
    m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / 2**30
low = free(); t = time.time()
with open(sys.argv[1], 'w') as log:
    p = subprocess.Popen(sys.argv[2:], stdout=log, stderr=subprocess.STDOUT)
    while p.poll() is None:
        f = free(); low = min(low, f)
        if f < 1: p.kill(); print('STOPPED: low memory')
        time.sleep(.5)
print('exit', p.wait(), 'lowest free GB', round(low, 1), 'took', round(time.time() - t), 's')
