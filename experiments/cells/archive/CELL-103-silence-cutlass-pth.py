# Cell 103 - SILENCE the nvidia_cutlass_dsl .pth error. Run once, after Cell 44.
#
# THE CAUSE, not the symptom.
#
# pkg nvidia_cutlass_dsl 4.8.0 ships ONE file into site-packages:
#
#     nvidia_cutlass_dsl_packages.pth
#     import sys, os, nvidia_cutlass_dsl; sys.path.insert(0, os.path.join(
#         nvidia_cutlass_dsl.__path__[0], 'dsl_packages'))
#
# .pth files run at EVERY interpreter startup. That line imports the package, so if the
# package is absent Python prints:
#
#     Error processing line 1 of .../nvidia_cutlass_dsl_packages.pth:
#       ModuleNotFoundError: No module named 'nvidia_cutlass_dsl'
#
# The package is absent because it comes from a DIFFERENT wheel:
#     nvidia_cutlass_dsl_libs_base-4.8.0-cp313-*.whl  <- has the module (117 entries)
#     nvidia_cutlass_dsl_libs_cu12-4.8.0-cp313-*.whl   <- has the compiled libs
# torch-2.10.0+cu128 requires nvidia-cutlass-dsl, so pip brings the 10 KB shim alone.
#
# WHAT THIS CELL DOES, in order of preference:
#   1. if the module is importable, leave everything alone (the hook works)
#   2. if it is not, try to install the companion wheel from the attached input
#   3. if that fails, move the .pth aside: a dead import hook is only a liability,
#      torch's CUTLASS DSL is not used by vLLM inference
# either way it proves the result by starting a fresh interpreter
import glob
import pathlib
import subprocess
import sys

MARK = 'nvidia_cutlass_dsl_packages.pth'
PYVER = 'python%d.%d' % sys.version_info[:2]
SITE = pathlib.Path(sys.prefix) / 'lib' / PYVER / 'site-packages'
if not SITE.is_dir():
    for candidate in pathlib.Path('/usr/local/lib').glob('python3.*/dist-packages'):
        SITE = candidate
        break
print('site-packages :', SITE)

pth = SITE / MARK
print('.pth present  :', pth.is_file())

PROBE = 'import nvidia_cutlass_dsl; print("importable")'
probe = subprocess.run([sys.executable, '-c', PROBE], capture_output=True, text=True)
works = 'importable' in probe.stdout
print('module works  :', works)

if works:
    print()
    print('RESULT: nothing to do - the companion wheel is installed.')
elif pth.is_file():
    # try the companion first
    finds = []
    for pat in ('nvidia_cutlass_dsl_libs_base-*.whl',
                'nvidia_cutlass_dsl_libs_cu12-*.whl'):
        finds += sorted(glob.glob('/kaggle/input/**/' + pat, recursive=True))
    print('companion wheels found:', len(finds))
    installed = False
    for wheel in finds[:2]:
        print('  installing', pathlib.Path(wheel).name)
        done = subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index',
                               '--no-deps', '--quiet', wheel],
                              capture_output=True, text=True)
        print('   rc=%d %s' % (done.returncode, (done.stderr or '').strip()[-200:]))
    probe = subprocess.run([sys.executable, '-c', PROBE],
                           capture_output=True, text=True)
    installed = 'importable' in probe.stdout
    print('module works now:', installed)
    if not installed:
        aside = pth.with_suffix('.pth.disabled')
        pth.rename(aside)
        print()
        print('moved', pth.name, '->', aside.name)
        print('  the hook is gone. torch still imports; only its CUTLASS DSL is lost,')
        print('  and vLLM inference does not use it.')

print()
print('=' * 74)
check = subprocess.run([sys.executable, '-c', 'print("clean")'],
                       capture_output=True, text=True)
noise = 'Error processing line' in (check.stderr or '')
print('  a fresh interpreter starts with the error:', noise)
if noise:
    print('  still noisy. If this is a read-only image, the change will not persist;')
    print('  filter the string where it is read instead (Cells 79 and 85 already do).')
else:
    print('  clean. Every task stderr loses a 350-character traceback, which matters')
    print('  most in verify - that stage reads test output through a 5,000-char cap.')
print('=' * 74)
