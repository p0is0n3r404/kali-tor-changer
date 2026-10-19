"""Linux-only Tor session with isolated daemon and owned firewall chains."""
from __future__ import annotations

import json
import os
from pathlib import Path
import pwd
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request


class TorIPChanger:
    NAT = 'TIPC_NAT'
    FILTER = 'TIPC_OUT'

    def __init__(self, timeout: float = 120):
        self.timeout = timeout
        self.runtime: Path | None = None
        self.process: subprocess.Popen | None = None
        self.log = None
        self.owned: list[tuple[str, str, str]] = []
        self.previous_ip: str | None = None
        self.last_rotation = 0.0

    @staticmethod
    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(args, check=True, capture_output=True, text=True,
                              timeout=15)

    def control(self, command: str) -> str:
        assert self.runtime is not None
        cookie = (self.runtime / 'data' / 'control_auth_cookie').read_bytes().hex()
        with socket.create_connection(('127.0.0.1', 19051), timeout=5) as sock:
            sock.settimeout(5)
            with sock.makefile('rwb') as stream:
                def exchange(message: str) -> str:
                    stream.write((message + '\r\n').encode('ascii'))
                    stream.flush()
                    lines = []
                    while True:
                        line = stream.readline(8192).decode('utf-8').rstrip('\r\n')
                        if not line:
                            raise RuntimeError('Tor kontrol bağlantısı kapandı.')
                        lines.append(line)
                        if len(line) >= 4 and line[3] == ' ':
                            if not line.startswith('250 '):
                                raise RuntimeError('Tor kontrol hatası: ' + line)
                            return '\n'.join(lines)
                exchange('AUTHENTICATE ' + cookie)
                return exchange(command)

    def start(self) -> None:
        for binary in ('tor', 'iptables', 'ip6tables', 'runuser'):
            if not shutil.which(binary):
                raise RuntimeError(f'Eksik bağımlılık: {binary}')
        user = pwd.getpwnam('debian-tor')
        # Refuse stale/conflicting chains instead of deleting somebody else's rules.
        for binary, table, chain in self.chain_specs():
            result = subprocess.run([binary, '-w', '5', '-t', table, '-S', chain],
                                    capture_output=True, timeout=15)
            if result.returncode == 0:
                raise RuntimeError(f'{binary}/{chain} zaten var; önce durumunu inceleyin.')
        self.runtime = Path(tempfile.mkdtemp(prefix='tor-ip-changer-'))
        self.runtime.chmod(0o755)
        data = self.runtime / 'data'
        data.mkdir(mode=0o700)
        os.chown(data, user.pw_uid, user.pw_gid)
        config = self.runtime / 'torrc'
        config.write_text(
            f'DataDirectory {data}\n'
            'SocksPort 0\nTransPort 127.0.0.1:19040\n'
            'DNSPort 127.0.0.1:19053\nControlPort 127.0.0.1:19051\n'
            'CookieAuthentication 1\nClientUseIPv6 0\n'
            'VirtualAddrNetworkIPv4 10.192.0.0/10\nAutomapHostsOnResolve 1\n'
            'Log notice stderr\n', encoding='utf-8')
        config.chmod(0o644)
        self.log = (self.runtime / 'tor.log').open('wb')
        self.process = subprocess.Popen(
            ['runuser', '-u', 'debian-tor', '--', 'tor', '-f', str(config)],
            stdout=self.log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(f'Tor başlatılamadı. Günlük: {self.runtime / "tor.log"}')
            ready = False
            try:
                ready = 'PROGRESS=100' in self.control('GETINFO status/bootstrap-phase')
            except (OSError, RuntimeError):
                pass
            if ready:
                self.install_firewall(str(user.pw_uid))
                return
            time.sleep(1)
        raise TimeoutError('Tor bağlantısı zamanında hazır olmadı.')

    def chain_specs(self) -> list[tuple[str, str, str]]:
        return [('iptables', 'nat', self.NAT),
                ('iptables', 'filter', self.FILTER),
                ('ip6tables', 'filter', self.FILTER)]

    def install_firewall(self, uid: str) -> None:
        for binary, table, chain in self.chain_specs():
            self.run(binary, '-w', '5', '-t', table, '-N', chain)
            self.owned.append((binary, table, chain))
        def rule(binary: str, table: str, chain: str, *args: str) -> None:
            self.run(binary, '-w', '5', '-t', table, '-A', chain, *args)
        rule('iptables', 'nat', self.NAT, '-m', 'owner', '--uid-owner', uid, '-j', 'RETURN')
        rule('iptables', 'nat', self.NAT, '-o', 'lo', '-j', 'RETURN')
        rule('iptables', 'nat', self.NAT, '-p', 'udp', '--dport', '53',
             '-j', 'REDIRECT', '--to-ports', '19053')
        rule('iptables', 'nat', self.NAT, '-p', 'tcp', '--syn',
             '-j', 'REDIRECT', '--to-ports', '19040')
        for binary in ('iptables', 'ip6tables'):
            rule(binary, 'filter', self.FILTER, '-o', 'lo', '-j', 'RETURN')
            if binary == 'iptables':
                rule(binary, 'filter', self.FILTER, '-m', 'owner', '--uid-owner', uid,
                     '-j', 'RETURN')
            rule(binary, 'filter', self.FILTER, '-j', 'REJECT')
        # Block external traffic before enabling redirection.
        for binary, table, chain in reversed(self.owned):
            self.run(binary, '-w', '5', '-t', table, '-I', 'OUTPUT', '1', '-j', chain)

    def get_ip_info(self) -> str:
        # Ignore environment proxy settings; verify the actual transparent route.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open('https://check.torproject.org/api/ip', timeout=20) as response:
            result = json.load(response)
        if result.get('IsTor') is not True or not result.get('IP'):
            raise RuntimeError('Tor üzerinden bağlantı doğrulanamadı; oturum kapatılıyor.')
        ip = result['IP']
        suffix = ' (öncekiyle aynı çıkış)' if ip == self.previous_ip else ''
        self.previous_ip = ip
        print(f'Doğrulanmış Tor çıkış IP: {ip}{suffix}')
        return ip

    def change_ip(self) -> str:
        delay = max(0.0, 10 - (time.monotonic() - self.last_rotation))
        if delay:
            time.sleep(delay)
        self.control('SIGNAL NEWNYM')
        self.last_rotation = time.monotonic()
        time.sleep(2)
        return self.get_ip_info()

    def restore_firewall(self) -> None:
        errors = []
        # Remove only chains created by this session. Preserve policies and other rules.
        for binary, table, chain in reversed(self.owned[:]):
            try:
                result = subprocess.run(
                    [binary, '-w', '5', '-t', table, '-C', 'OUTPUT', '-j', chain],
                    capture_output=True, timeout=15)
                if result.returncode == 0:
                    self.run(binary, '-w', '5', '-t', table, '-D', 'OUTPUT', '-j', chain)
                self.run(binary, '-w', '5', '-t', table, '-F', chain)
                self.run(binary, '-w', '5', '-t', table, '-X', chain)
                self.owned.remove((binary, table, chain))
            except Exception as exc:
                errors.append(str(exc))
        if errors:
            raise RuntimeError('Güvenlik duvarı temizliği tamamlanamadı: ' + '; '.join(errors))

    def close(self) -> None:
        try:
            self.restore_firewall()
        finally:
            if self.process is not None and self.process.poll() is None:
                try:
                    self.control('SIGNAL SHUTDOWN')
                    self.process.wait(timeout=15)
                except Exception:
                    self.process.terminate()
                    self.process.wait(timeout=15)
            if self.log is not None:
                self.log.close()
            # Keep runtime logs for diagnosis if firewall cleanup failed.
            if self.runtime is not None and not self.owned:
                shutil.rmtree(self.runtime)
