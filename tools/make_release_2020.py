"""Build the F1 2020 release zip: the f1_2020 folder at the top, plus the shared tools it needs.
usage: python make_release_2020.py <folder with the bundled python and bin/zstd.exe> <out.zip>
The first argument is the tools folder of an unzipped release (the binaries are not in git)."""
import os, sys, zipfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEED = ['game.py', 'overhaul.py', 'gamefolder.py', 'build_zones.py', 'install_zones.py', 'erp_patch.py', 'erp_extract.py', 'bxml.py',
        'gamedb/gamedb.py', 'gamedb/personalities.py', 'gamedb/check_overhaul.py', 'gamedb/names.txt']
def tree(base, skip=()):
    for d, ds, fs in os.walk(base):
        ds[:] = sorted(x for x in ds if x not in ('__pycache__', 'zones_balanced', 'backups', *skip))
        for f in sorted(fs):
            if f != 'mod_config.json': yield os.path.join(d, f)
def main(binaries, out):
    top = 'f1-2020-ai-overhaul/'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        home = os.path.join(root, 'f1_2020')
        for p in tree(home, ('tools',)): z.write(p, top + os.path.relpath(p, home).replace(os.sep, '/'))
        for n in NEED: z.write(os.path.join(root, 'tools', n), top + 'tools/' + n)
        for sub in ('python', 'bin'):
            for p in tree(os.path.join(binaries, sub)): z.write(p, top + 'tools/' + os.path.relpath(p, binaries).replace(os.sep, '/'))
        print(out, len(z.namelist()), 'files')
if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    main(*sys.argv[1:])
