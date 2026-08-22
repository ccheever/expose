#!/usr/bin/env python3
"""Discovery-only analysis of an N-CLEAR stock full-body QMI oracle capture.

Reads the `qmi-trace.log` produced by scripts/run-n-clear-stock-fullbody-oracle.sh
and prints, in time order, everything needed to reproduce the modem->AP IMS DCM
(service 770) contract natively: AP-hosted service map, DCM requests/responses/
indications with full bodies, IMSA state transitions, and a diag-over-QRTR
summary. IPv6 addresses inside printed bodies are left intact on the bench
host; redact before copying any line into repository documents.

@ref LLP 0157#17b-phone-call — stock bytes are discovery evidence only.
"""
import collections
import re
import sys

LINE = re.compile(r'^\s*([0-9.]+)\s+\d+\s+\d+\s+\S\s+:\s+(EXPOSE_\S+)\s+(.*)$')
KV = re.compile(r'(\w+)=(\S+)')


def parse(path):
    rows = []
    for raw in open(path, errors='replace'):
        m = LINE.match(raw)
        if not m:
            continue
        rows.append((float(m.group(1)), m.group(2), dict(KV.findall(m.group(3))), m.group(3)))
    return rows


def tlvs(hexbody):
    """Split a QMI SDU (hex) into header + TLV list."""
    b = bytes.fromhex(hexbody)
    if len(b) < 7:
        return None, []
    hdr = {'type': b[0], 'txn': int.from_bytes(b[1:3], 'little'),
           'msg': int.from_bytes(b[3:5], 'little'), 'len': int.from_bytes(b[5:7], 'little')}
    out = []
    i = 7
    while i + 3 <= len(b):
        t = b[i]
        ln = int.from_bytes(b[i + 1:i + 3], 'little')
        v = b[i + 3:i + 3 + ln]
        out.append((t, ln, v.hex()))
        i += 3 + ln
    return hdr, out


def main():
    path = sys.argv[1]
    focus = int(sys.argv[2]) if len(sys.argv) > 2 else 770
    rows = parse(path)

    print('== AP-hosted service announcements (node != 0)')
    for t, tag, d, rest in rows:
        if tag == 'EXPOSE_QMI_MAP' and d.get('node') != '0':
            print('  %8.3f %s' % (t, rest))

    print('== IMS / voice state lines')
    for t, tag, d, rest in rows:
        if tag in ('EXPOSE_QMI_IMS_STATE', 'EXPOSE_QMI_VOICE_STATE'):
            print('  %8.3f %s %s' % (t, tag, rest))

    # Reassemble bodies: consecutive BODY chunks for one packet share
    # (dir, node, port, lport, message, bytes) and ascend in offset.
    bodies = []
    cur = None
    for t, tag, d, rest in rows:
        if tag != 'EXPOSE_QMI_BODY':
            continue
        key = (d['dir'], d['node'], d['port'], d['lport'], d['message'], d['bytes'], d['pid'])
        if cur and cur['key'] == key and int(d['offset']) == len(cur['hex']) // 2:
            cur['hex'] += d['hex']
            continue
        cur = {'key': key, 't': t, 'd': d, 'hex': d['hex']}
        bodies.append(cur)

    print('== service %d traffic (lservice match, or unresolved on the matching local port)' % focus)
    focus_ports = set()
    for b in bodies:
        d = b['d']
        if d.get('lservice') == str(focus):
            focus_ports.add(d['lport'])
    for b in bodies:
        d = b['d']
        if d.get('lservice') != str(focus) and d['lport'] not in focus_ports:
            continue
        hdr, tl = tlvs(b['hex'])
        kind = {0: 'REQ', 2: 'RESP', 4: 'IND'}.get(hdr['type'], '?') if hdr else '?'
        print('  %8.3f %s %s msg=%s txn=%s peer=%s:%s lport=%s comm=%s bytes=%s' % (
            b['t'], d['dir'], kind, d['message'], hdr['txn'] if hdr else '?', d['node'], d['port'],
            d['lport'], d['comm'], d['bytes']))
        for t_, ln, v in tl:
            print('           tlv 0x%02x len=%-3d %s' % (t_, ln, v))

    print('== other AP-hosted (unresolved peer service) bodies by comm/lport')
    cnt = collections.Counter()
    for b in bodies:
        d = b['d']
        if d['service'] == '4294967295' and d['lport'] not in focus_ports:
            cnt[(d['comm'], d['lport'], d['lservice'], d['dir'], d['message'])] += 1
    for k, c in sorted(cnt.items()):
        print('  comm=%-16s lport=%-5s lservice=%-10s %s msg=%s x%d' % (k + (c,)))

    print('== diag raw summary')
    dcnt = collections.Counter()
    for t, tag, d, rest in rows:
        if tag == 'EXPOSE_DIAG_RAW':
            dcnt[(d['dir'], d['port'], d['comm'])] += 1
    for k, c in sorted(dcnt.items()):
        print('  dir=%s port=%s comm=%s chunks=%d' % (k + (c,)))
    print('  first diag frames:')
    n = 0
    for t, tag, d, rest in rows:
        if tag == 'EXPOSE_DIAG_RAW' and d.get('offset') == '0':
            print('    %8.3f %s port=%s bytes=%s hex=%s' % (t, d['dir'], d['port'], d['bytes'], d['hex'][:96]))
            n += 1
            if n >= 12:
                break


if __name__ == '__main__':
    main()
