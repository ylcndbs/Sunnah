# Sunnah.com Claude Eklentisi (MCP)

Claude'a sunnah.com'da hadis arama yeteneği ekler.

## 1) Bilgisayarında denemek (isteğe bağlı)
```
pip install -r requirements.txt
python server.py
```
Sunucu http://localhost:8000/mcp adresinde çalışır.

## 2) Internete yayınlamak (Render.com, ücretsiz)
1. github.com'da ücretsiz hesap aç, yeni bir depo (repository) oluştur, bu klasördeki 3 dosyayı (server.py, requirements.txt, README.md) yükle ("Add file → Upload files").
2. render.com'da hesap aç → **New → Web Service** → GitHub deponu seç.
3. Ayarlar:
   - Runtime: **Python 3**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python server.py`
   - Plan: Free
4. Deploy bitince sana `https://ISIM.onrender.com` gibi bir adres verir.
   Senin MCP adresin: **`https://ISIM.onrender.com/mcp`**

Not: Ücretsiz planda sunucu bir süre kullanılmazsa uyur, ilk istek ~30 sn sürebilir.

## 3) Claude'a eklemek
Claude → Ayarlar → Connectors → **Özel connector ekle** → adres olarak `https://ISIM.onrender.com/mcp` yaz.

Sonra sohbette şöyle sorabilirsin: "sunnah.com'da niyet hakkındaki hadisleri ara."

## Dikkat
- Bu sunucu sunnah.com arama sayfasını okur. Sitenin kullanım koşullarına uy, aşırı istek atma, kişisel kullanım için tut.
- Adresini bilen herkes kullanabilir; herkese açık paylaşma.
- Site tasarımı değişirse sonuçlar boş gelebilir; o zaman `_parse_hadiths` fonksiyonunun güncellenmesi gerekir.
