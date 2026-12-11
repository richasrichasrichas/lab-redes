"""Velocidade de download medida com um arquivo de teste público."""
import time
import urllib.request

URL = 'https://speed.cloudflare.com/__down?bytes=25000000'


def download(url=URL, max_bytes=25_000_000, max_seconds=8.0, on_progress=None, cancel=None):
    res = dict(mbps=None, bytes=0, seconds=0.0, ttfb_ms=None, error=None, url=url)
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'lab-redes-sem-fio'})
        with urllib.request.urlopen(req, timeout=8) as r:
            res['ttfb_ms'] = (time.perf_counter() - t0) * 1000
            t1 = time.perf_counter()
            while res['bytes'] < max_bytes:
                if cancel is not None and cancel.is_set():
                    break
                chunk = r.read(65536)
                if not chunk:
                    break
                res['bytes'] += len(chunk)
                el = time.perf_counter() - t1
                if on_progress and el > 0:
                    on_progress(res['bytes'] * 8 / el / 1e6)
                if el >= max_seconds:
                    break
            res['seconds'] = time.perf_counter() - t1
        if res['seconds'] > 0 and res['bytes']:
            res['mbps'] = res['bytes'] * 8 / res['seconds'] / 1e6
    except OSError as e:
        res['error'] = (getattr(e, 'reason', None) and str(e.reason)) or str(e)
    return res
