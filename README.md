# Goruntu Isleme Projesi

Bu proje PyQt5 ve OpenCV kullanarak video ve foto uzerinde goruntu isleme yapiyor.

## Kurulum

```
pip install PyQt5 opencv-python numpy
```

## Calistirma

```
python calistir.py
```

## Ozellikler

- Video ve foto acma
- Yuz blurlama
- Nesne takibi
- Optik akis
- Gri tonlama
- HSV donusumu
- ROI secimi
- Daire seklinde kirpma
- Tersten kaydetme
- Trim (baslangic-bitis kesme)

---

## Kitaptan Aldgim Kodlar

Kitap: "OpenCV ve Python ile Goruntu Isleme"

### Yuz Tespiti ve Blurlama (Satir 153-157)

Ornek 4.16 Cascade Classifier kodunu kullandim. Sayfa 337de var bu kod.

```python
yuzKasket = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
yuzler = self.yuzKasket.detectMultiScale(gri, scaleFactor=1.3, minNeighbors=5)
for (x, y, w, h) in yuzler:
    kare[y:y+h, x:x+w] = cv2.blur(kare[y:y+h, x:x+w], (30, 30))
```

Kitapta detectMultiScale fonksiyonu scaleFactor=1.3 ve minNeighbors=6 ile kullanilmis ben 5 yaptim. Yuz bulunca o bolgeyi blur yaptim.

---

### Nesne Takibi (Satir 159-167)

Ornek 5.7 Nesne Takip Algoritmalarini kullandim. Sayfa 383te var.

```python
self.takipci = cv2.TrackerCSRT_create()
self.takipci.init(self.kareler[self.mevcutKare], self.takipKutusu)
basarili, kutu = self.takipci.update(kare)
if basarili:
    x, y, w, h = tuple(map(int, kutu))
    p1 = (x, y)
    p2 = (x + w, y + h)
    cv2.rectangle(kare, p1, p2, (0, 255, 0), 3)
```

Kitapta BOOSTING, MIL, KCF, CSRT, MEDIANFLOW, TLD, MOSSE, GOTURN tracker var. Ben CSRT sectim cunku en iyi sonucu veriyor. selectROI yerine fare ile secim yaptim.

---

### Optik Akis (Satir 169-179)

Ornek 5.4 Gunnar Farneback ile Optik Akis kodunu kullandim. Sayfa 365te var.

```python
akis = cv2.calcOpticalFlowFarneback(self.oncekiGri, gri, None, 0.5, 3, 15, 3, 5, 1.2, 0)
buyukluk, aci = cv2.cartToPolar(akis[:, :, 0], akis[:, :, 1], angleInDegrees=True)
hsvMask = np.zeros_like(kare)
hsvMask[:, :, 1] = 255
hsvMask[:, :, 0] = aci / 2
hsvMask[:, :, 2] = cv2.normalize(buyukluk, None, 0, 255, cv2.NORM_MINMAX)
kare = cv2.cvtColor(hsvMask, cv2.COLOR_HSV2BGR)
```

Kitapta ayni parametreler var: pyr_scale=0.5, levels=3, winsize=15, iterations=3, poly_n=5, poly_sigma=1.2. cartToPolar ile buyukluk ve aci hesapladim sonra HSV maskesine cevirip goruntulettim.

---

### Gri Tonlama (Satir 181-183)

Basit cvtColor kullandim. Kitabin 3. bolumunde renk donusumleri anlatiliyor.

```python
gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
kare = cv2.cvtColor(gri, cv2.COLOR_GRAY2BGR)
```

BGR den griye cevirdim sonra tekrar 3 kanala cevirdim cunku video yazarken 3 kanal lazim.

---

### HSV Donusumu (Satir 185-186)

Yine 3. bolumden renk uzaylari.

```python
kare = cv2.cvtColor(kare, cv2.COLOR_BGR2HSV)
```

BGR yi HSV ye cevirdim. Sayfa 187-191 arasinda renk uzaylari anlatiliyor.

---

### ROI Secimi (Satir 188-193)

Fare ile baslangic ve bitis noktasi alip rectangle ciziyorum.

```python
if self.roiBaslangic and self.roiBitis:
    x1, y1 = self.roiBaslangic
    x2, y2 = self.roiBitis
    cv2.rectangle(kare, (x1, y1), (x2, y2), (0, 255, 0), 2)
```

Kaydet deyince bu bolgeyi kesip kaydediyorum.

---

### Daire Seklinde Kirpma (Satir 195-203)

Bitwise islemleri kullandim. Ornek 2.25 sayfa 161de var.

```python
maske = np.zeros(kare.shape[:2], dtype=np.uint8)
merkez = ((x1 + x2) // 2, (y1 + y2) // 2)
yaricap = min(abs(x2 - x1), abs(y2 - y1)) // 2
cv2.circle(maske, merkez, yaricap, 255, -1)
kare = cv2.bitwise_and(kare, kare, mask=maske)
```

Sifirlardan maske olusturdum daire cizidm sonra bitwise_and ile sadece daire icini aldim.

---

### Video Kaydetme (Satir 227-241)

Ornek 5.2 OpenCV ile Video Kaydetme. Sayfa 352de var.

```python
vw = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*'XVID'), 30, (w, h))
for kare in self.kareler:
    islenmis = self.efektUygula(kare.copy())
    vw.write(islenmis)
vw.release()
```

Kitapta XVID kodeki kullanilmis ben de onu kullandim. VideoWriter_fourcc ile codec belirledim.

---

### Tersten Kaydetme (Satir 243-252)

Ayni video kaydetme mantigi ama reversed() ile kareleri tersten yaziyorum.

```python
for kare in reversed(self.kareler):
    vw.write(kare)
```

---

### Trim (Satir 254-265)

Baslangic ve bitis frame numaralari arasindaki kareleri kaydediyorum.

```python
for kare in self.kareler[bas:son+1]:
    vw.write(kare)
```

Python slicing kullandim.

---

## Kullanim

1. Video Ac veya Foto Ac butonuna tikla
2. Modlardan birini sec (Yuz Blur, Nesne Takip, vs)
3. Nesne takip veya ROI icin fare ile bolge sec
4. Kaydet butonuyla kaydet
5. Video icin Tersten veya Trim de kullanabilirsin
