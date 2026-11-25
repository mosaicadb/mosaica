# integrity check of the work files after the container restart: every npz member readable
import glob, sys, zipfile
bad = []
for f in sorted(glob.glob(sys.argv[1] + "/*/*.npz")):
    try:
        if zipfile.ZipFile(f).testzip() is not None:
            bad.append(f)
    except Exception as e:
        bad.append(f + " " + str(e)[:50])
print("bad:", bad)
