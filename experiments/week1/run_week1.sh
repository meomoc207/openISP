#!/usr/bin/env bash
# TU VIET (Claude, 2026-12-18). Tai lap ket qua tuan 1.
# Can: Python 3.12 + requirements.txt; mot ban checkout upstream 231add9 o $UPSTREAM;
#      file CR2 mau cua rawpy o $CR2 (https://github.com/letmaik/rawpy/tree/728a5aa/test).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); FORK=$(cd "$HERE/../.." && pwd); OUT=${OUT:-$HERE/results}
UPSTREAM=${UPSTREAM:?dat UPSTREAM=duong dan toi openISP @231add9}; CR2=${CR2:?dat CR2=duong dan toi RAW_CANON_5DMARK2_PREPROD.CR2}
python "$HERE/openisp_runner.py" --root "$UPSTREAM" --raw "$FORK/raw/test.RAW" --out "$OUT" --upstream
python "$HERE/openisp_runner.py" --root "$FORK" --raw "$FORK/raw/test.RAW" --out "$OUT"
python "$HERE/openisp_runner.py" --root "$FORK" --raw "$FORK/raw/test.RAW" --out "$OUT" --fcs-gain 256 --tag fork_fcs256
python "$HERE/openisp_runner.py" --root "$UPSTREAM" --raw "$CR2" --out "$OUT" --crop 512 768 --upstream
python "$HERE/openisp_runner.py" --root "$FORK" --raw "$CR2" --out "$OUT" --crop 512 768
python "$HERE/openisp_runner.py" --root "$FORK" --raw "$CR2" --out "$OUT" --crop 512 768 --fcs-gain 256 --tag fork_fcs256
python "$HERE/compare_ref.py" "$CR2" 512 768 "$OUT"/RAW_CANON_5DMARK2_PREPROD_512x768_{upstream,fork,fork_fcs256}.png > "$OUT/cr2_psnr_vs_libraw.json"
python "$HERE/plot_results.py" timing "$OUT/timing_test_1080p.png" "$OUT"/test_1080x1920_upstream.json "$OUT"/test_1080x1920_fork.json
python "$HERE/plot_results.py" grid "$OUT/test_1080p_compare.png" "$OUT"/test_1080x1920_{upstream,fork,fork_fcs256}.png
python "$HERE/plot_results.py" grid "$OUT/cr2_compare.png" "$OUT"/RAW_CANON_5DMARK2_PREPROD_512x768_{upstream,fork,fork_fcs256,libraw_ref}.png
