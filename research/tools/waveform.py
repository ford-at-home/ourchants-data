"""Waveform outline of a recording for the site's seek bar: peak level in N equal slices.

python3 tools/waveform.py FILE [N]  -> prints N integers 0-100
Decodes with ffmpeg to mono 8 kHz; each value is the slice's peak, scaled so the 98th-percentile slice is 100 (louder slices clip at 100).
A display aid only: not a measurement of the song, and the audio is never changed.
"""
import array, subprocess, sys


def peaks(path, n=240):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    a = array.array('h', raw)
    if not a: return [0] * n
    step = len(a) / n
    out = [max((abs(x) for x in a[int(i * step):max(int((i + 1) * step), int(i * step) + 1)]), default=0) for i in range(n)]
    top = sorted(out)[min(n - 1, int(0.98 * n))] or max(out) or 1  # one click or knock must not flatten the rest
    return [min(100, round(100 * v / top)) for v in out]


if __name__ == '__main__':
    print(peaks(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 240))
