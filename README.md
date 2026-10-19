# Tor IP Changer v2

Debian/Kali Linux için terminal aracı. Python 3.10+ ve root yetkisi gerekir.
Windows üzerinde ağ yönlendirmesi yapmaz. Harici Python paketi gerektirmez.

## Kurulum

```sh
sudo apt-get update
sudo apt-get install tor iptables util-linux python3
sudo python3 ip_changer.py --interval 60
```

`--interval` saniye cinsindedir, en az 10 olabilir. Ctrl+C veya SIGTERM oturumu
kapatır ve normal ağ bağlantısına döndürür. Tor kimliğinin yenilenmesi farklı bir
çıkış IP adresini garanti etmez. Mevcut bağlantılar yeni kimliğe taşınmaz.

## Davranış

- Sistemdeki Tor servisine ve /etc/tor/torrc dosyasına dokunmaz.
- debian-tor hesabıyla ayrı bir Tor süreci, geçici veri dizini ve cookie kimlik
  doğrulamalı yerel kontrol portu kullanır.
- 19040, 19053 ve 19051 yerel portlarının boş olması gerekir.
- Tor hazır olduktan sonra kendi TIPC_NAT ve TIPC_OUT zincirlerini ekler.
- Yerel makinenin IPv4 TCP ve UDP/53 DNS trafiğini yönlendirir; diğer dış UDP
  trafiğini ve dış IPv6 trafiğini engeller. Loopback ve Tor kullanıcısının IPv4
  trafiği mevcut güvenlik duvarı kurallarına bırakılır.
- check.torproject.org API yanıtında IsTor=true doğrulandıktan sonra IP gösterir.
- Çıkışta yalnızca oturumun oluşturduğu zincirleri kaldırır; mevcut politikaları,
  INPUT/FORWARD kurallarını ve diğer zincirleri değiştirmez.
- Aynı anda ikinci uygulama oturumunu kilitle engeller. Önceden kalmış aynı adlı
  zincirler varsa onları silmeden işlemi durdurur.

## Sınırlar ve doğrulama

Bu araç tam anonimlik garantisi vermez. Başlangıçta Tor hazırlanırken normal ağ
bağlantısı sürer. Mevcut TCP bağlantıları kesilebilir. Yönlendirme yerel OUTPUT
trafiği içindir; konteyner, ayrı ağ ad alanı veya yönlendirilen başka cihazların
trafiğini kapsamaz. Mevcut güvenlik duvarı Tor bağlantısını ayrıca engelleyebilir.

Kuralların eklenmesi/kaldırılması atomik değildir. SIGKILL, elektrik kesintisi veya
işletim sistemi çökmesinde temizlik çalışmaz; zincirler kalabilir. Hata mesajı
temizliğin tamamlanmadığını belirtirse zincirleri yönetici olarak inceleyin.
Tor süreci arızalanırsa yönlendirilmiş bağlantılar başarısız olur; bir sonraki
doğrulama hatasında uygulama oturumu kapatıp normal ağa döner. Bu, kalıcı bir
kill switch değildir.

Otomatik kontroller:

```sh
python3 -m unittest -v
```

Testler komutları ve ağ yanıtlarını taklit eder. Gerçek Tor, IPv4/IPv6, DNS,
SIGTERM, mevcut firewall ile uyum ve hata sonrası temizleme davranışı, üretim
kullanımından önce yalıtılmış bir Linux sanal makinesinde doğrulanmalıdır.
