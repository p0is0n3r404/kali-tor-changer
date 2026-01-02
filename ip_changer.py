import os
import signal
import sys
from time import sleep
from iptablosu import Tor_ip_tablosu

# Helper to clear screen
def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

# Root check
if os.geteuid() != 0:
    print("\033[91m[!] Bu aracı çalıştırmak için ROOT yetkisi gereklidir!\033[0m")
    print("    Lütfen 'sudo python3 ip_degistirici.py' komutu ile çalıştırın.")
    sys.exit(1)

# Initialize the changer
tor_manager = Tor_ip_tablosu()

def signal_handler(sig, frame):
    """Handle Ctrl+C to restore firewall"""
    print("\n\n\033[93m[!] Çıkış yapılıyor... Lütfen bekleyin.\033[0m")
    tor_manager.restore_firewall()
    sys.exit(0)

# Register signal handler
signal.signal(signal.SIGINT, signal_handler)

# Register signal handler
signal.signal(signal.SIGINT, signal_handler)

def print_banner():
    banner = """
\033[91m
░██████████  ░██████   ░█████████     ░██████░█████████       ░██████  ░██     ░██    ░███    ░███    ░██   ░██████  ░██████████ ░█████████  
    ░██     ░██   ░██  ░██     ░██      ░██  ░██     ░██     ░██   ░██ ░██     ░██   ░██░██   ░████   ░██  ░██   ░██ ░██         ░██     ░██ 
    ░██    ░██     ░██ ░██     ░██      ░██  ░██     ░██    ░██        ░██     ░██  ░██  ░██  ░██░██  ░██ ░██        ░██         ░██     ░██ 
    ░██    ░██     ░██ ░█████████       ░██  ░█████████     ░██        ░██████████ ░█████████ ░██ ░██ ░██ ░██  █████ ░█████████  ░█████████  
    ░██    ░██     ░██ ░██   ░██        ░██  ░██            ░██        ░██     ░██ ░██    ░██ ░██  ░██░██ ░██     ██ ░██         ░██   ░██   
    ░██     ░██   ░██  ░██    ░██       ░██  ░██             ░██   ░██ ░██     ░██ ░██    ░██ ░██   ░████  ░██  ░███ ░██         ░██    ░██  
    ░██      ░██████   ░██     ░██    ░██████░██              ░██████  ░██     ░██ ░██    ░██ ░██    ░███   ░█████░█ ░██████████ ░██     ░██ 
                                                                                                                                             
                                                                                                                                             
                                                                                                                                             
    \033[0m
    \033[1;97m-- Tor IP Changer & Transparent Proxy --\033[0m
    """
    print(banner)

clear_screen()
print_banner()
print("")

try:
  print("\033[94m[*] Tor IP Değiştirici Başlatılıyor...\033[0m")
  sure_input = input("Dakika'da kaç defa IP değişsin? [\033[92mmax:10\033[0m] : ")
  try:
      sure = int(sure_input)
  except ValueError:
      print("\033[91m[!] Lütfen geçerli bir sayı girin!\033[0m")
      sys.exit(1)

  if (sure > 10):
    print("\033[91m[!] Çok sık değişim Tor ağına zarar verebilir. Max: 10.\033[0m")
    sys.exit(1)
  if (sure <= 0):
    print("\033[91m[!] Lütfen 0'dan büyük bir değer girin.\033[0m")
    sys.exit(1)
  
  sleep_time = int(60/sure)
  print(f"\033[92m[+] IP adresi her {sleep_time} saniyede bir değiştirilecek.\033[0m")
  print("\033[93m[!] Çıkmak için CTRL+C tuşlarına basın (Ağ ayarları geri yüklenecektir).\033[0m")
  print("-" * 50)

except KeyboardInterrupt:
    signal_handler(None, None)

while True:
    try:
        tor_manager.ip_degistirici()
        sleep(sleep_time)
    except KeyboardInterrupt:
        signal_handler(None, None)
    except Exception as e:
        print(f"\033[91m[!] Beklenmedik bir hata oluştu: {e}\033[0m")
        # Try to restore anyway if critical
        tor_manager.restore_firewall()
        sys.exit(1)

