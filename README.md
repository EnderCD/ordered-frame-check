# Ordered Frame Check

Check a rendered image sequence before encoding or delivery. This dependency-free
Python 3.10+ CLI scans names only, so large image files do not need to be opened.

```sh
python ordered_frame_check.py renders --prefix shot_ --ext png --start 1 --end 120
python -m unittest -v
```

A name must be the literal, case-sensitive prefix, then 1–18 ASCII decimal
digits, a dot, and the case-insensitive extension. For example, `shot_001.png`
and `shot_1.PNG` both represent index 1 and are reported as duplicates if both
exist. Files with other prefixes, extensions or suffixes are ignored. Only
direct, regular files are scanned; directories and symlinks are ignored.
Image contents are not checked.

With explicit bounds, frames outside the inclusive interval are flagged. If
bounds are omitted, the interval is inferred from the smallest and largest
matching indices; use explicit bounds to detect missing first or last frames.
Large gaps are printed as a single inclusive range rather than a list of all
missing indices. An empty explicit interval of files is reported as a missing
range; without bounds an empty match set is reported as such.

Exit codes: **0** complete sequence, **1** missing/duplicate/out-of-range frames
or no matching frames, **2** bad command-line usage or directory scan error.

MIT licensed.
