"""Command-line entry point. No network changes occur on import."""
from __future__ import annotations

import argparse
import os
import signal
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(description='Doğrulanmış Tor çıkışı ve kontrollü kimlik yenileme')
    parser.add_argument('--interval', type=int, default=60,
                        help='Yenilemeler arasındaki en az süre, saniye (varsayılan: 60)')
    args = parser.parse_args()
    if args.interval < 10:
        parser.error('--interval en az 10 olmalıdır')
    if sys.platform != 'linux':
        parser.error('Bu uygulama yalnızca Linux üzerinde çalışır.')
    if os.geteuid() != 0:
        parser.error('Root yetkisi gerekir: sudo python3 ip_changer.py')
    import fcntl
    from ip_tables import TorIPChanger

    # /run is root-owned; exclusive creation prevents following a preexisting symlink.
    try:
        fd = os.open('/run/tor-ip-changer.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        lock = os.fdopen(fd, 'w')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        print(f'Oturum kilidi alınamadı: {exc}', file=sys.stderr)
        return 1

    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    manager = TorIPChanger()
    status = 0
    try:
        print('Tor hazırlanıyor. Hazır olana kadar normal ağ bağlantınız devam eder.')
        manager.start()
        manager.get_ip_info()
        print('Tor yönlendirmesi etkin. Çıkış: Ctrl+C. Farklı IP garantisi yoktur.')
        while True:
            time.sleep(args.interval)
            manager.change_ip()
    except KeyboardInterrupt:
        print('\nOturum kapatılıyor; normal ağ bağlantısına dönülüyor.')
    except Exception as exc:
        print(f'Hata: {exc}', file=sys.stderr)
        status = 1
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        try:
            manager.close()
        except Exception as exc:
            print(f'Temizleme hatası: {exc}. TIPC_OUT / TIPC_NAT zincirlerini inceleyin.',
                  file=sys.stderr)
            status = 1
        lock.close()
    return status


if __name__ == '__main__':
    raise SystemExit(main())
