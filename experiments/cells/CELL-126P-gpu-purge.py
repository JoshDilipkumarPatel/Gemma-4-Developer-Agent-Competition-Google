# Cell 126P - GPU PURGE. Run after a failed train, before Cell 126.
# A CUDA error or OOM poisons the kernel. If this print shows < 2 GiB free
# on any GPU, restart the kernel. Do not run Cell 126 on a dead context.
import gc
import sys

print("=" * 78)
print("GPU PURGE")
print("=" * 78)
for name in ("model", "tok", "opt", "out", "loss", "ids", "lab", "packed"):
    if name in globals():
        del globals()[name]
gc.collect()
try:
    import torch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()
        n = torch.cuda.device_count()
        print("  devices", n)
        low = False
        for i in range(n):
            free, total = torch.cuda.mem_get_info(i)
            print("  gpu %d  free %.2f GiB / %.2f GiB" % (i, free / 2**30, total / 2**30))
            if free < 2 * 2**30:
                low = True
        if low:
            print("NO-GO: a GPU has < 2 GiB free. Restart the kernel, then this cell, then 126.")
        else:
            print("GO: memory is free. Run Cell 126.")
    else:
        print("NO-GO: no CUDA")
except Exception as exc:
    print("NO-GO:", type(exc).__name__, exc)
print("  python", sys.executable)
print("=" * 78)
