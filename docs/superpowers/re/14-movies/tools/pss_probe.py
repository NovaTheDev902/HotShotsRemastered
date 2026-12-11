#!/usr/bin/env python3
"""Read-only MPEG-PS/PSS metadata probe for the three Hot Shots movies.

No payload is copied. Reports pack/PES counts, PTS span, sequence headers,
resolution/frame-rate, and picture-start count so the movie inventory can
state durations and formats with evidence.
"""
import json
import os
import sys
from collections import Counter

FPS = {1: 24000 / 1001, 2: 24, 3: 25, 4: 30000 / 1001, 5: 30, 6: 50, 7: 60000 / 1001, 8: 60}


def pts_of(buf):
    if len(buf) < 5 or not (buf[0] & 1):
        return None
    return (((buf[0] >> 1) & 7) << 30) | (buf[1] << 22) | (((buf[2] >> 1) & 0x7F) << 15) | (buf[3] << 7) | ((buf[4] >> 1) & 0x7F)


def seq_info(payload):
    out = []
    start = 0
    while True:
        p = payload.find(b"\x00\x00\x01\xb3", start)
        if p < 0 or p + 8 > len(payload):
            break
        b = payload[p + 4:p + 8]
        if len(b) == 4:
            w = (b[0] << 4) | (b[1] >> 4)
            h = ((b[1] & 0x0F) << 8) | b[2]
            code = b[3] & 0x0F
            out.append({"width": w, "height": h, "fps_code": code, "fps": FPS.get(code)})
        start = p + 4
    return out


def probe(path):
    data = open(path, "rb").read()
    packs = 0
    video_pes = 0
    audio_pes = 0
    pictures = 0
    video_pts = []
    audio_pts = []
    seqs = []
    stream_ids = Counter()
    i = 0
    n = len(data)
    while i + 4 <= n:
        if data[i:i + 4] == b"\x00\x00\x01\xba":
            packs += 1
            i += 14
            continue
        if data[i:i + 3] != b"\x00\x00\x01":
            i += 1
            continue
        sid = data[i + 3]
        stream_ids[sid] += 1
        if i + 6 > n:
            break
        plen = int.from_bytes(data[i + 4:i + 6], "big")
        if plen == 0:
            i += 6
            continue
        end = min(i + 6 + plen, n)
        payload = data[i + 6:end]
        if sid in range(0xE0, 0xF0):
            video_pes += 1
            if len(payload) >= 4 and (payload[2] & 0x80):
                pts = pts_of(payload[3:8])
                if pts is not None:
                    video_pts.append(pts)
            pictures += payload.count(b"\x00\x00\x01\x00")
            seqs.extend(seq_info(payload))
        elif sid in range(0xC0, 0xE0):
            audio_pes += 1
            if len(payload) >= 4 and (payload[2] & 0x80):
                pts = pts_of(payload[3:8])
                if pts is not None:
                    audio_pts.append(pts)
        i = end
    all_pts = video_pts or audio_pts
    duration = (max(all_pts) - min(all_pts)) / 90000.0 if all_pts else None
    seq_counts = Counter(json.dumps(s, sort_keys=True) for s in seqs)
    return {
        "file": os.path.basename(path),
        "bytes": len(data),
        "packs": packs,
        "video_pes": video_pes,
        "audio_pes": audio_pes,
        "pictures": pictures,
        "stream_ids": {hex(k): v for k, v in sorted(stream_ids.items())},
        "video_pts_min": min(video_pts) if video_pts else None,
        "video_pts_max": max(video_pts) if video_pts else None,
        "audio_pts_min": min(audio_pts) if audio_pts else None,
        "audio_pts_max": max(audio_pts) if audio_pts else None,
        "duration_seconds_from_pts": round(duration, 3) if duration is not None else None,
        "sequence_headers": [json.loads(k) for k, _ in seq_counts.most_common()],
    }


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "Full Disassembly/01-iso-extraction/A"
    rows = [probe(os.path.join(root, f)) for f in sorted(os.listdir(root)) if f.upper().endswith(".PSS")]
    print(json.dumps(rows, indent=2))
