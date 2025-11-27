# POWER-CHALLENGE Demo Uygulaması

## Genel Bakış
Bu proje, enerji optimizasyonu ve akıllı şebeke yönetimi için KVKK uyumlu bir demo uygulamasıdır. Manisa/Yunusemre pilot bölgesi için tasarlanmış olup, jüri sunumları için tek bir Python/Streamlit uygulaması olarak çalıştırılabilir.

## Proje Yapısı
```
├── app.py                             # Streamlit GUI: 30 hane NILM + ML/Optimizasyon
├── database.py                        # SQLAlchemy: Organization, User, Hane, AMIVeri, vb.
├── ml_optimization.py                 # NILM Algoritması + RandomForest Optimizer
├── .streamlit/config.toml             # Streamlit config (koyu tema)
├── AMI_30Gun_Tuketim.csv              # 30 günlük test verisi (otomatik oluşturulur)
└── pyproject.toml                     # Dependencies: pandas, numpy, plotly, scikit-learn
```

## Özellikler

### 30 Hane NILM Sistemi
- **30 Haneden Oluşan Veri**: Her hane için 30 günlük, 15 dakikalık granülarıtede AMI verileri (2880 kayıt/hane)
  - Toplam veri: 86,400+ kayıt (30 hane × 2880 veri noktası)
  - Tüketim (kWh), PF, Sıcaklık, THD, Cihaz Ayrıştırma
  - Kritik zirve: 17:00-18:30 (peak demand prediction)
- **Hane Yönetimi**: Dropdown menü ile 1-30 arası hane seçim + haneye özel analiz

### NILM (Non-Intrusive Load Monitoring) Algoritması
- **6 Cihaz Ayrıştırma**: HVAC (42%), Buzdolabı (18%), Çamaşır (15%), Su Isıtıcı (12%), Aydınlatma (8%), Diğer (5%)
- **Verimsizlik Skoru**: 0-100 (AI tabanlı kalite analizi)
- **Güç Faktörü İyileştirmesi**: PF ortalama (0.77-0.99 arası)
- **Sıcaklık-Tüketim Korelasyonu**: Otomatik iklim kontrolü önerileri

### ML/DL Optimizasyon Sistemi
- **RandomForest Regressor**: scikit-learn ile tüketim tahmini (10 ağaç, max_depth=5)
- **Standardizasyon**: Feature scaling (hour, temp, PF)
- **Akıllı Öneriler**: Maliyet-fayda analizi yapan dinamik optimization
- **Tahmini Tasarruf**: Ev bazında aylık/yıllık TL cinsinden tasarruf hesaplaması

### 5 Sekmeli Kontrol Paneli (Mobil Uyumlu)
1. **🛡️ Güvenlik & Mimari (KVKK)**: YZ ID kimlik bilgileri, veri akışı şeması, anonimleştirme
2. **📊 YZ Analizi (NILM)**: Cihaz ayrıştırma pie chart + tablo, toplam tüketim, verim skoru
3. **🏆 Optimizasyon (ML)**: ML-generated öneriler, gauge chart puan sistemi, tahmini tasarruf
4. **📜 Veriler & İstatistikler**: Tarihsel veri tabloları, trend analizi, cihaz detayları
5. **👤 Kullanıcı & 30 Hane Yönetimi**: Profil bilgileri, hane seçim dropdown

### PostgreSQL Veritabanı Mimarisi
- **haneler**: 30 hane profili (hane_no, yz_id, peak_tuketim, pf_ortalama)
- **ami_veriler**: 15-dakikalık granülarlıkta AMI ölçümleri + NILM sonuçları (hvac_kwh, buzdolabi_kwh, etc.)
- **simulasyon_kayitlari**: NILM sonuçları, ML önerileri, tasarruf tahmini
- **kullanici_profilleri**: Enerji hedefleri, tercihler, puan geçmişi
- **organizations, users, audit_logs**: KVKK uyumlu kullanıcı yönetimi

### Raporlama Özellikleri
- **Excel Raporu**: 4 sheet (AMI Verisi, Bölgesel Veri, Analiz Özeti, Cihaz Ayrıştırma)
- **CSV Özet Raporu**: Kompakt rapor formatı
- **Ham Veri İndirme**: AMI verilerini direkt CSV olarak indir

## Tasarım & UX
- **Renk Şeması**: #d5275f (ana), #e86525 (vurgu), #dc454c (uyarı)
- **Mobil Responsive**: Tüm ekranlar için optimize edilmiş (480px - desktop)
- **CSS Optimizasyonları**: clamp() fonksiyonu ile akışkan responsive tasarım
- **Media Queries**: Tablet (768px) ve mobil (480px) breakpoints

## Teknolojiler
- **Python 3.11**
- **Streamlit 1.x** (GUI framework)
- **SQLAlchemy + PostgreSQL** (veri persiste, veritabanı ORM)
- **scikit-learn 1.7+** (ML: RandomForest, StandardScaler)
- **Pandas** (veri işleme, 86k+ kayıt işlemesi)
- **NumPy** (veri simülasyonu, matematiksel işlemler)
- **Plotly** (interaktif NILM pie charts, ML gauge indicators)

## Çalıştırma
```bash
streamlit run app.py --server.port 5000
```

## Son Değişiklikler (27 Kasım 2025)

### v3.0 - 30 Hane NILM + ML Optimizasyon (FINAL)
- ✅ **30 Hane Sistemi**: Dropdown ile hane seçimi (1-30), haneye özel NILM analizi
- ✅ **NILM Algoritması** (ml_optimization.py): 6 cihaz ayrıştırma, verimsizlik skoru
- ✅ **ML Optimizasyon**: RandomForest Regressor, StandardScaler, konsumption prediction
- ✅ **Database Expansion**: Hane + AMIVeri tabloları, 30 hane otomatik seeding
- ✅ **UI Integration**: Sidebar hane seçim dropdown, ev spesifik NILM pie charts
- ✅ **Data Pipeline**: 86,400+ AMI kayıt (30 hane × 2880 veri noktası), NILM sonuçları
- ✅ **Tasarruf Analizi**: Hane bazında yıllık TL cinsinden maliyet hesaplaması

### v2.1 - Tasarım & Mobil Optimizasyon
- ✅ Renk şeması: #d5275f (ana), #e86525 (vurgu), #dc454c (uyarı)
- ✅ Mobil responsive CSS (clamp, media queries)
- ✅ CSV export fonksiyonları
- ✅ Sidebar filtreleme ve kontrol paneli

## Kullanıcı Tercihleri
- **Dil**: Türkçe
- **Tema**: Koyu gradient tema tercih
- **Renk Şeması**: Custom (pembe/turuncu/kırmızı palette)
- **Mobil Uyumluluğu**: Çok önemli

## Mimari & Veri Akışı

### Mikroservis Mantığı
1. **Hane Yönetim Servisi** (Sidebar): 30 hane seçimi, haneye özel parametreler
2. **NILM Servisi** (ml_optimization.py): Toplam tüketimi 6 cihaza ayırma, verimsizlik skoru
3. **ML Optimizasyon Servisi** (EnergyOptimizer): Tüketim tahmini, tasarruf önerileri, puanlama
4. **Veri Persiste Servisi** (database.py): PostgreSQL'de haneler, AMI verileri, simülasyon sonuçları

### Veri Akışı
```
Hane Seçim (1-30) → NILM Analizi → ML Optimizer → UI Görselleştirme → PostgreSQL Persiste
```

## Bilinenen Sorunlar & Notlar
- LSP Uyarıları: database.py'de relationship tip kontrolü (çalışma zamanında sorun yaratmaz)
- Tema sidebar renk uyarıları: Streamlit sınırlaması (görsel etki yok)
- Veritabanı başlangıçta: Otomatik 30 hane seeding (init_db'de yapılır)
