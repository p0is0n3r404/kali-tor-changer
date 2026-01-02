# Tor IP Değiştirici (Gelişmiş Versiyon)

Linux (Kali/Debian) sistemler için Tor ağı üzerinden IP adresi değiştiren ve tüm trafiği güvenli bir şekilde yönlendiren araç.

## Özellikler

- **Otomatik IP Değişimi**: Belirlenen aralıklarla Tor kimliğini ve IP adresini yeniler.
- **Tam Trafik Yönlendirme**: Tüm TCP ve DNS sorgularını Tor ağına yönlendirir (Transparent Proxy).
- **Güvenli Çıkış (Clean Exit)**: Program `Ctrl+C` ile kapatıldığında orijinal güvenlik duvarı kurallarını ve ağ ayarlarını otomatik olarak geri yükler.
- **Root Koruması**: Yetkisiz çalışmayı engeller.

## Kurulum ve Kullanım

Gerekli paketlerin kurulması:

```bash
sudo apt-get install tor figlet python3
```

Aracın çalıştırılması (Root yetkisi gereklidir):

```bash
sudo python3 ip_degistirici.py
```

## Notlar

- Uygulama çalışırken `iptables` kurallarını değiştirdiği için mevcut özel güvenlik duvarı kurallarınızı geçici olarak silebilir.
- Çıkış yapmak için `Ctrl+C` kombinasyonunu kullanın. Bu sayede internet bağlantınız kesilmez ve ayarlar eski haline döner.
