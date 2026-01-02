from subprocess import call, check_call, CalledProcessError, getoutput
from os import devnull
from os.path import isfile, basename
from sys import exit, stdout, stderr
from atexit import register
from json import load
from urllib.request import urlopen
from urllib.error import URLError
from time import sleep
import threading


class Tor_ip_tablosu:

  def __init__(self):
    self.virtual_net = "10.0.0.0/10"
    self.local_loopback = "127.0.0.1"
    self.local_dnsport = "53"
    self.tor_net = ["192.168.0.0/16", "172.16.0.0/12"]
    self.tor = ["127.0.0.0/9", "127.128.0.0/10", "127.0.0.0/8"]
    self.tor_id = getoutput("id -ur debian-tor")
    self.trans_port = "9040"
    self.tor_config_dosyasi = '/etc/tor/torrc'
    self.torrc = r'''
    ## Inserted by %s for tor iptables rules set
    ## Transparently route all traffic thru tor on port %s
    VirtualAddrNetwork %s
    AutomapHostsOnResolve 1
    TransPort %s
    DNSPort %s
    ''' % (basename(__file__), self.trans_port, self.virtual_net, self.trans_port, self.local_dnsport)


  def restore_firewall(self):
    """Restore iptables to default state (Clean Exit)"""
    print("\n {0}".format("[\033[5;93m!\033[0m] Güvenlik duvarı kuralları temizleniyor..."))
    call(["iptables", "-F"])
    call(["iptables", "-t", "nat", "-F"])
    call(["iptables", "-P", "INPUT", "ACCEPT"])
    call(["iptables", "-P", "OUTPUT", "ACCEPT"])
    call(["iptables", "-P", "FORWARD", "ACCEPT"])
    print(" {0}".format("[\033[5;92m+\033[0m] Orijinal ağ ayarları geri yüklendi."))


  def ip_degistirici(self):
    # Reset existing rules first
    call(["iptables", "-F"])
    call(["iptables", "-t", "nat", "-F"])
    
    # Extend tor network list if necessary (avoid duplication in loop if called multiple times)
    if self.tor_net[0] not in self.tor:
        self.tor.extend(self.tor_net)

    # Tor restart logic
    bknull = open(devnull, 'w')
    try:
      tor_restart = check_call(["service", "tor", "restart"], stdout=bknull, stderr=bknull)
      
      # Check and update torrc if needed
      if isfile(self.tor_config_dosyasi):
          try:
              content = open(self.tor_config_dosyasi).read()
          except:
              content = ""
          
          if 'VirtualAddrNetwork' not in content:
              try:
                  with open(self.tor_config_dosyasi, 'a+') as torrconf:
                      torrconf.write(self.torrc)
              except PermissionError:
                  print("\033[91m[!] Hata: /etc/tor/torrc dosyasına yazılamadı. Root musunuz?\033[0m")
      
      if tor_restart == 0:
        print(" {0}".format("[\033[5;92m+\033[0m] Gizlilik Durumu [\033[5;92mACIK\033[0m]"))
        self.ip_bilgisi()
    except CalledProcessError as Err:
      print("\033[5;91m[!] Komut Başarısız: %s\033[0m" % ' '.join(Err.cmd))
    finally:
        bknull.close()

    # IPTables Rules setup
    try:
        call(["iptables", "-I", "OUTPUT", "!", "-o", "lo", "!", "-d", self.local_loopback, "!", "-s", self.local_loopback, "-p", "tcp", "-m", "tcp", "--tcp-flags", "ACK,FIN", "ACK,FIN", "-j", "DROP"])
        call(["iptables", "-I", "OUTPUT", "!", "-o", "lo", "!", "-d", self.local_loopback, "!", "-s", self.local_loopback, "-p", "tcp", "-m", "tcp", "--tcp-flags", "ACK,RST", "ACK,RST", "-j", "DROP"])
        call(["iptables", "-t", "nat", "-A", "OUTPUT", "-m", "owner", "--uid-owner", "%s" % self.tor_id, "-j", "RETURN"])
        call(["iptables", "-t", "nat", "-A", "OUTPUT", "-p", "udp", "--dport", self.local_dnsport, "-j", "REDIRECT", "--to-ports", self.local_dnsport])

        for bk in self.tor:
          call(["iptables", "-t", "nat", "-A", "OUTPUT", "-d", "%s" % bk, "-j", "RETURN"])

        call(["iptables", "-t", "nat", "-A", "OUTPUT", "-p", "tcp", "--syn", "-j", "REDIRECT", "--to-ports", "%s" % self.trans_port])
        call(["iptables", "-A", "OUTPUT", "-m", "state", "--state", "ESTABLISHED,RELATED", "-j", "ACCEPT"])

        for bk in self.tor:
          call(["iptables", "-A", "OUTPUT", "-d", "%s" % bk, "-j", "ACCEPT"])

        call(["iptables", "-A", "OUTPUT", "-m", "owner", "--uid-owner", "%s" % self.tor_id, "-j", "ACCEPT"])
        call(["iptables", "-A", "OUTPUT", "-j", "REJECT"])
    except Exception as e:
        print("\033[91m[!] Iptables kural hatası: {}\033[0m".format(str(e)))


  def ip_bilgisi(self):
    print(" {0}".format("[\033[5;95m*\033[0m] Public IP alınıyor, lütfen bekleyin..."))
    sayac = 0
    public_ip = None
    while sayac < 10 and not public_ip:
      sayac += 1
      try:
        public_ip = load(urlopen('https://check.torproject.org/api/ip', timeout=5))['IP']
      except (URLError, Exception):
        print(" [\033[5;93m?\033[0m] IP adresi bekleniyor... ({}/10)".format(sayac))
        sleep(2)
    
    if not public_ip:
        try:
           public_ip = getoutput('wget -qO - ifconfig.me')
        except:
           pass

    if not public_ip:
      print(" \033[5;91m[!]\033[0m Public ip addresi alınamıyor!")
    else:
      print(" {0}".format("[\033[5;96m$\033[0m] Yeni IP adresiniz: \033[92m%s\033[0m" % public_ip))
