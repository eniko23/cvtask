import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog, QSlider, QComboBox, QSpinBox
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap

class AnaUygulama(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Goruntu Isleme")
        self.setGeometry(100, 100, 900, 650)
        
        self.videoYolu = None
        self.kareler = []
        self.mevcutKare = 0
        self.oynatiliyor = False
        self.seciliMod = "Normal"
        self.roiBaslangic = None
        self.roiBitis = None
        self.oncekiGri = None
        self.takipci = None
        self.takipKutusu = None
        self.fotoModu = False
        self.yuzKasket = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        self.arayuzOlustur()
        
        self.zamanlayici = QTimer()
        self.zamanlayici.timeout.connect(self.kareGoster)
        
    def arayuzOlustur(self):
        anaWidget = QWidget()
        self.setCentralWidget(anaWidget)
        anaDuzen = QVBoxLayout()
        
        self.videoEtiketi = QLabel()
        self.videoEtiketi.setMinimumSize(800, 450)
        self.videoEtiketi.setStyleSheet("background-color: black;")
        self.videoEtiketi.setAlignment(Qt.AlignCenter)
        self.videoEtiketi.mousePressEvent = self.fareBasildi
        self.videoEtiketi.mouseReleaseEvent = self.fareBirakildi
        anaDuzen.addWidget(self.videoEtiketi)
        
        kontrolDuzen = QHBoxLayout()
        
        self.videoAcBtn = QPushButton("Video Ac")
        self.videoAcBtn.clicked.connect(self.videoAc)
        kontrolDuzen.addWidget(self.videoAcBtn)
        
        self.fotoAcBtn = QPushButton("Foto Ac")
        self.fotoAcBtn.clicked.connect(self.fotoAc)
        kontrolDuzen.addWidget(self.fotoAcBtn)
        
        self.oynatBtn = QPushButton("Oynat")
        self.oynatBtn.clicked.connect(self.oynatDurdur)
        kontrolDuzen.addWidget(self.oynatBtn)
        
        self.modSecici = QComboBox()
        self.modSecici.addItems(["Normal", "Yuz Blur", "Nesne Takip", "Optik Akis", "Gri", "HSV", "ROI", "Daire Kirp"])
        self.modSecici.currentTextChanged.connect(self.modDegistir)
        kontrolDuzen.addWidget(self.modSecici)
        
        self.kaydetBtn = QPushButton("Kaydet")
        self.kaydetBtn.clicked.connect(self.kaydet)
        kontrolDuzen.addWidget(self.kaydetBtn)
        
        self.terstenBtn = QPushButton("Tersten")
        self.terstenBtn.clicked.connect(self.terstenKaydet)
        kontrolDuzen.addWidget(self.terstenBtn)
        
        anaDuzen.addLayout(kontrolDuzen)
        
        trimDuzen = QHBoxLayout()
        trimDuzen.addWidget(QLabel("Bas:"))
        self.basSpin = QSpinBox()
        self.basSpin.setRange(0, 10000)
        trimDuzen.addWidget(self.basSpin)
        trimDuzen.addWidget(QLabel("Son:"))
        self.sonSpin = QSpinBox()
        self.sonSpin.setRange(0, 10000)
        trimDuzen.addWidget(self.sonSpin)
        self.trimBtn = QPushButton("Trim")
        self.trimBtn.clicked.connect(self.videoTrim)
        trimDuzen.addWidget(self.trimBtn)
        anaDuzen.addLayout(trimDuzen)
        
        self.slider = QSlider(Qt.Horizontal)
        self.slider.sliderMoved.connect(self.sliderDegisti)
        anaDuzen.addWidget(self.slider)
        
        anaWidget.setLayout(anaDuzen)
        
    def videoAc(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Video Sec", "", "Video (*.mp4 *.avi *.mkv)")
        if yol:
            self.fotoModu = False
            self.videoYolu = yol
            video = cv2.VideoCapture(yol)
            self.kareler = []
            while True:
                ret, kare = video.read()
                if not ret:
                    break
                self.kareler.append(kare)
            video.release()
            self.mevcutKare = 0
            self.slider.setRange(0, len(self.kareler) - 1)
            self.sonSpin.setRange(0, len(self.kareler) - 1)
            self.sonSpin.setValue(len(self.kareler) - 1)
            self.basSpin.setRange(0, len(self.kareler) - 1)
            self.oncekiGri = None
            self.takipKutusu = None
            self.kareGoster()
            
    def fotoAc(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Foto Sec", "", "Resim (*.jpg *.png *.bmp *.jpeg)")
        if yol:
            self.fotoModu = True
            self.videoYolu = yol
            kare = cv2.imread(yol)
            self.kareler = [kare]
            self.mevcutKare = 0
            self.slider.setRange(0, 0)
            self.oncekiGri = None
            self.takipKutusu = None
            self.kareGoster()
            
    def oynatDurdur(self):
        if self.fotoModu:
            return
        if self.oynatiliyor:
            self.zamanlayici.stop()
            self.oynatBtn.setText("Oynat")
        else:
            self.zamanlayici.start(33)
            self.oynatBtn.setText("Durdur")
        self.oynatiliyor = not self.oynatiliyor
        
    def modDegistir(self, mod):
        self.seciliMod = mod
        self.takipKutusu = None
        self.oncekiGri = None
        if self.kareler:
            self.mevcutKare = max(0, self.mevcutKare - 1)
            self.kareGoster()
        
    def kareGoster(self):
        if not self.kareler:
            return
        if self.mevcutKare >= len(self.kareler):
            self.mevcutKare = 0
            
        kare = self.kareler[self.mevcutKare].copy()
        kare = self.efektUygula(kare)
        
        kare = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
        h, w, c = kare.shape
        qImg = QImage(kare.data, w, h, c * w, QImage.Format_RGB888)
        self.videoEtiketi.setPixmap(QPixmap.fromImage(qImg).scaled(self.videoEtiketi.size(), Qt.KeepAspectRatio))
        
        self.slider.setValue(self.mevcutKare)
        if not self.fotoModu:
            self.mevcutKare += 1
        
    def efektUygula(self, kare):
        if self.seciliMod == "Yuz Blur":
            gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
            yuzler = self.yuzKasket.detectMultiScale(gri, scaleFactor=1.3, minNeighbors=5)
            for (x, y, w, h) in yuzler:
                kare[y:y+h, x:x+w] = cv2.blur(kare[y:y+h, x:x+w], (30, 30))
                
        elif self.seciliMod == "Nesne Takip":
            if self.takipKutusu is not None and self.takipci is not None:
                basarili, kutu = self.takipci.update(kare)
                if basarili:
                    x, y, w, h = tuple(map(int, kutu))
                    p1 = (x, y)
                    p2 = (x + w, y + h)
                    cv2.rectangle(kare, p1, p2, (0, 255, 0), 3)
                    
        elif self.seciliMod == "Optik Akis":
            gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
            if self.oncekiGri is not None:
                akis = cv2.calcOpticalFlowFarneback(self.oncekiGri, gri, None, 0.5, 3, 15, 3, 5, 1.2, 0)
                buyukluk, aci = cv2.cartToPolar(akis[:, :, 0], akis[:, :, 1], angleInDegrees=True)
                hsvMask = np.zeros_like(kare)
                hsvMask[:, :, 1] = 255
                hsvMask[:, :, 0] = aci / 2
                hsvMask[:, :, 2] = cv2.normalize(buyukluk, None, 0, 255, cv2.NORM_MINMAX)
                kare = cv2.cvtColor(hsvMask, cv2.COLOR_HSV2BGR)
            self.oncekiGri = gri
            
        elif self.seciliMod == "Gri":
            gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
            kare = cv2.cvtColor(gri, cv2.COLOR_GRAY2BGR)
            
        elif self.seciliMod == "HSV":
            kare = cv2.cvtColor(kare, cv2.COLOR_BGR2HSV)
            
        elif self.seciliMod == "ROI":
            if self.roiBaslangic and self.roiBitis:
                x1, y1 = self.roiBaslangic
                x2, y2 = self.roiBitis
                cv2.rectangle(kare, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
        elif self.seciliMod == "Daire Kirp":
            if self.roiBaslangic and self.roiBitis:
                maske = np.zeros(kare.shape[:2], dtype=np.uint8)
                x1, y1 = self.roiBaslangic
                x2, y2 = self.roiBitis
                merkez = ((x1 + x2) // 2, (y1 + y2) // 2)
                yaricap = min(abs(x2 - x1), abs(y2 - y1)) // 2
                cv2.circle(maske, merkez, yaricap, 255, -1)
                kare = cv2.bitwise_and(kare, kare, mask=maske)
                
        return kare
        
    def fareBasildi(self, event):
        self.roiBaslangic = (event.x(), event.y())
        
    def fareBirakildi(self, event):
        self.roiBitis = (event.x(), event.y())
        if self.seciliMod == "Nesne Takip" and self.kareler:
            x1, y1 = self.roiBaslangic
            x2, y2 = self.roiBitis
            x = min(x1, x2)
            y = min(y1, y2)
            w = abs(x2 - x1)
            h = abs(y2 - y1)
            self.takipKutusu = (x, y, w, h)
            self.takipci = cv2.legacy.TrackerCSRT_create()
            self.takipci.init(self.kareler[self.mevcutKare], self.takipKutusu)
        if self.fotoModu:
            self.kareGoster()
            
    def sliderDegisti(self, deger):
        self.mevcutKare = deger
        self.kareGoster()
        
    def kaydet(self):
        if not self.kareler:
            return
        if self.fotoModu:
            yol, _ = QFileDialog.getSaveFileName(self, "Kaydet", "", "Resim (*.jpg *.png)")
            if yol:
                kare = self.kareler[0].copy()
                islenmis = self.efektUygula(kare)
                if self.roiBaslangic and self.roiBitis and self.seciliMod == "ROI":
                    x1, y1 = self.roiBaslangic
                    x2, y2 = self.roiBitis
                    x1, x2 = min(x1, x2), max(x1, x2)
                    y1, y2 = min(y1, y2), max(y1, y2)
                    islenmis = islenmis[y1:y2, x1:x2]
                cv2.imwrite(yol, islenmis)
        else:
            self.videoKaydet()
            
    def videoKaydet(self):
        if not self.kareler:
            return
        yol, _ = QFileDialog.getSaveFileName(self, "Kaydet", "", "Video (*.avi)")
        if yol:
            h, w = self.kareler[0].shape[:2]
            if self.roiBaslangic and self.roiBitis and self.seciliMod == "ROI":
                x1, y1 = self.roiBaslangic
                x2, y2 = self.roiBitis
                x1, x2 = min(x1, x2), max(x1, x2)
                y1, y2 = min(y1, y2), max(y1, y2)
                w = x2 - x1
                h = y2 - y1
            vw = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*'XVID'), 30, (w, h))
            for kare in self.kareler:
                islenmis = self.efektUygula(kare.copy())
                if self.roiBaslangic and self.roiBitis and self.seciliMod == "ROI":
                    islenmis = islenmis[y1:y2, x1:x2]
                vw.write(islenmis)
            vw.release()
            
    def terstenKaydet(self):
        if not self.kareler or self.fotoModu:
            return
        yol, _ = QFileDialog.getSaveFileName(self, "Tersten Kaydet", "", "Video (*.avi)")
        if yol:
            h, w = self.kareler[0].shape[:2]
            vw = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*'XVID'), 30, (w, h))
            for kare in reversed(self.kareler):
                vw.write(kare)
            vw.release()
            
    def videoTrim(self):
        if not self.kareler or self.fotoModu:
            return
        bas = self.basSpin.value()
        son = self.sonSpin.value()
        if bas < son:
            yol, _ = QFileDialog.getSaveFileName(self, "Trim", "", "Video (*.avi)")
            if yol:
                h, w = self.kareler[0].shape[:2]
                vw = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*'XVID'), 30, (w, h))
                for kare in self.kareler[bas:son+1]:
                    vw.write(kare)
                vw.release()

uygulama = QApplication(sys.argv)
pencere = AnaUygulama()
pencere.show()
uygulama.exec_()
