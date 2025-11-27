# NILM ve ML modülleri - Veriye Dayalı Analiz
import numpy as np
import pandas as pd
import hashlib
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timedelta
from scipy import stats

class DataDrivenAnalyzer:
    """Her hanenin verilerine dayalı statististiksel analiz ve anomali tespiti"""
    
    @staticmethod
    def analyze_consumption_pattern(ami_df):
        """Tüketim paternini analiz et - istatistiksel profil oluştur"""
        if ami_df.empty:
            return {}
        
        data = ami_df['Tuketim_kWh'].values
        temps = ami_df['Sicaklik_C'].values
        pfs = ami_df['PF'].values
        
        # Temel istatistikler
        mean_consumption = np.mean(data)
        std_consumption = np.std(data)
        
        # Anomalileri tespit et (Z-score > 2.5)
        z_scores = np.abs(stats.zscore(data))
        anomalies = np.where(z_scores > 2.5)[0]
        anomaly_rate = len(anomalies) / len(data) if len(data) > 0 else 0
        
        # Saatlik profil
        ami_df['hour'] = pd.to_datetime(ami_df['Zaman']).dt.hour
        hourly_avg = ami_df.groupby('hour')['Tuketim_kWh'].agg(['mean', 'std', 'min', 'max'])
        
        # En yüksek tüketim saatleri
        peak_hours = hourly_avg.nlargest(3, 'mean').index.tolist()
        peak_consumption = hourly_avg.loc[peak_hours, 'mean'].values
        
        # Sıcaklık korelasyonu
        temp_corr = np.corrcoef(data, temps)[0, 1] if len(data) > 1 else 0
        
        # Güç faktörü profili
        pf_mean = np.mean(pfs)
        pf_std = np.std(pfs)
        pf_anomalies = np.sum(pfs < 0.75)  # Low PF count
        
        # Tüketim değişkenliği
        cv = std_consumption / mean_consumption if mean_consumption > 0 else 0  # Coefficient of variation
        
        return {
            'mean': round(mean_consumption, 3),
            'std': round(std_consumption, 3),
            'cv': round(cv, 3),  # 0 = stable, >0.5 = highly variable
            'anomaly_rate': round(anomaly_rate, 3),
            'peak_hours': peak_hours,
            'peak_values': [round(v, 2) for v in peak_consumption],
            'temp_correlation': round(float(temp_corr), 3),
            'pf_mean': round(pf_mean, 3),
            'pf_issues': pf_anomalies,
            'min': round(np.min(data), 2),
            'max': round(np.max(data), 2),
            'q25': round(np.percentile(data, 25), 2),
            'median': round(np.median(data), 2),
            'q75': round(np.percentile(data, 75), 2)
        }
    
    @staticmethod
    def detect_anomalies(ami_df):
        """Veri anormallikleri tespit et - IQR method"""
        data = ami_df['Tuketim_kWh'].values
        Q1 = np.percentile(data, 25)
        Q3 = np.percentile(data, 75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        anomalies = {
            'high_consumption': np.sum(data > upper_bound),
            'low_consumption': np.sum(data < lower_bound),
            'anomaly_hours': np.where((data > upper_bound) | (data < lower_bound))[0].tolist()
        }
        
        return anomalies

class NILMAnalyzer:
    """NILM: Non-Intrusive Load Monitoring - Veriye dayalı cihaz ayrıştırması"""
    
    # Türkçe elektrik fiyatlandırması (TL/kWh) - 2025
    FIYATLAR = {
        'Mesken_Dusuk': 1.49,      # Düşük Kademe (Günde 08:00-17:00 arası dışı)
        'Mesken_Yuksek': 1.39,     # Yüksek Kademe (Günde 08:00-17:00 arası)
        'Sistem_Kaybi': 0.04       # Sistem kaybı ve vergi ek
    }
    
    @staticmethod
    def get_hane_cihaz_profili(hane_tipi: str) -> dict:
        """Hane tipine göre cihaz dağılımını dinamikle oluştur"""
        if hane_tipi == 'düşük':
            return {
                'HVAC': {'min': 0.8, 'max': 2.5, 'yuzde': 35, 'verim_degeri': 0.88},
                'Buzdolabı': {'min': 0.25, 'max': 0.6, 'yuzde': 22, 'verim_degeri': 0.94},
                'Çamaşır Makinesi': {'min': 0.1, 'max': 2.0, 'yuzde': 18, 'verim_degeri': 0.90},
                'Su Isıtıcı': {'min': 0.3, 'max': 1.2, 'yuzde': 14, 'verim_degeri': 0.82},
                'Aydınlatma': {'min': 0.05, 'max': 0.3, 'yuzde': 7, 'verim_degeri': 0.96},
                'Diğer': {'min': 0.03, 'max': 0.2, 'yuzde': 4, 'verim_degeri': 0.78}
            }
        elif hane_tipi == 'yüksek':
            return {
                'HVAC': {'min': 2.0, 'max': 5.5, 'yuzde': 45, 'verim_degeri': 0.82},
                'Buzdolabı': {'min': 0.4, 'max': 1.0, 'yuzde': 16, 'verim_degeri': 0.90},
                'Çamaşır Makinesi': {'min': 0.3, 'max': 3.5, 'yuzde': 14, 'verim_degeri': 0.85},
                'Su Isıtıcı': {'min': 0.6, 'max': 2.5, 'yuzde': 11, 'verim_degeri': 0.78},
                'Aydınlatma': {'min': 0.1, 'max': 0.8, 'yuzde': 9, 'verim_degeri': 0.94},
                'Diğer': {'min': 0.1, 'max': 0.5, 'yuzde': 5, 'verim_degeri': 0.72}
            }
        else:  # orta
            return {
                'HVAC': {'min': 1.2, 'max': 3.8, 'yuzde': 40, 'verim_degeri': 0.85},
                'Buzdolabı': {'min': 0.3, 'max': 0.8, 'yuzde': 19, 'verim_degeri': 0.92},
                'Çamaşır Makinesi': {'min': 0.2, 'max': 2.8, 'yuzde': 16, 'verim_degeri': 0.88},
                'Su Isıtıcı': {'min': 0.45, 'max': 1.8, 'yuzde': 12, 'verim_degeri': 0.80},
                'Aydınlatma': {'min': 0.08, 'max': 0.5, 'yuzde': 8, 'verim_degeri': 0.95},
                'Diğer': {'min': 0.06, 'max': 0.3, 'yuzde': 5, 'verim_degeri': 0.75}
            }
    
    @staticmethod
    def disaggregate(total_consumption_kwh: float, timestamp: datetime, hane_no: int = 1, hane_tipi: str = 'orta') -> dict:
        """Toplam tüketimi cihazlara ayır - Detaylı Analiz"""
        hour = timestamp.hour
        result = {}
        
        # Hane tipine göre cihaz profili al
        CIHAZLAR = NILMAnalyzer.get_hane_cihaz_profili(hane_tipi)
        
        for cihaz, spec in CIHAZLAR.items():
            if cihaz == 'HVAC':
                if 17 <= hour <= 18:
                    tuketim = total_consumption_kwh * 0.50
                    durum = 'KRİTİK'
                elif 7 <= hour <= 9 or 19 <= hour <= 22:
                    tuketim = total_consumption_kwh * 0.45
                    durum = 'Yüksek'
                else:
                    tuketim = total_consumption_kwh * spec['yuzde'] / 100
                    durum = 'Normal'
            
            elif cihaz == 'Aydınlatma':
                if hour <= 6 or hour >= 20:
                    tuketim = total_consumption_kwh * 0.15
                    durum = 'Yüksek'
                else:
                    tuketim = total_consumption_kwh * 0.03
                    durum = 'Normal'
            
            elif cihaz == 'Su Isıtıcı':
                if 6 <= hour <= 8 or 18 <= hour <= 20:
                    tuketim = total_consumption_kwh * 0.18
                    durum = 'Yüksek'
                else:
                    tuketim = total_consumption_kwh * spec['yuzde'] / 100
                    durum = 'Normal'
            
            elif cihaz == 'Çamaşır Makinesi':
                if 7 <= hour <= 10 or 15 <= hour <= 18:
                    tuketim = total_consumption_kwh * 0.20
                    durum = 'Yüksek'
                else:
                    tuketim = total_consumption_kwh * spec['yuzde'] / 100
                    durum = 'Normal'
            
            else:
                tuketim = total_consumption_kwh * spec['yuzde'] / 100
                durum = 'Normal' if tuketim <= total_consumption_kwh * 0.15 else 'Yüksek'
            
            verim_skoru = int(spec['verim_degeri'] * 100 + np.random.normal(0, 5))
            verim_skoru = max(50, min(100, verim_skoru))
            
            result[cihaz] = {
                'tuketim_kwh': round(tuketim, 2),
                'yuzde': spec['yuzde'],
                'durum': durum,
                'verim_skoru': verim_skoru,
                'min_tuketim': spec['min'],
                'max_tuketim': spec['max'],
                'teorik_tasarruf_potansiyeli': round(tuketim * (1 - spec['verim_degeri']), 3),
                'saat_analiz': f"Saat {hour}:00'de {durum} seviye"
            }
        
        return result
    
    @staticmethod
    def generate_household_hash(hane_no: int, organization_id: int = 1) -> str:
        """Her hane için benzersiz hash kodu oluştur"""
        unique_string = f"POWER-CHALLENGE-HANE-{hane_no}-ORG-{organization_id}-{datetime.now().year}"
        hash_obj = hashlib.sha256(unique_string.encode())
        return hash_obj.hexdigest()[:16].upper()

class EnergyOptimizer:
    """ML tabanlı enerji optimizasyonu - Veriye dayalı kişiselleştirilmiş öneriler"""
    
    def __init__(self):
        self.model = RandomForestRegressor(n_estimators=10, random_state=42, max_depth=5)
        self.scaler = StandardScaler()
        self.trained = False
    
    def train_model(self, historical_data):
        """Geçmiş verilerle model eğit"""
        if len(historical_data) < 10:
            return
        
        X = np.array([[d['hour'], d['temp'], d['pf']] for d in historical_data])
        y = np.array([d['consumption'] for d in historical_data])
        
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, y)
        self.trained = True
    
    @staticmethod
    def calculate_daily_savings(kwh_savings: float, hours: int = 24) -> tuple:
        """Günlük tasarrufu hesapla - Düşük/Yüksek kademe fiyatlandırması"""
        # Tahmini: 08:00-17:00 Yüksek kademe, gerisi Düşük kademe
        high_hours = 9
        low_hours = 15
        
        daily_kwh_high = (kwh_savings / 24) * high_hours
        daily_kwh_low = (kwh_savings / 24) * low_hours
        
        daily_tl = (daily_kwh_high * NILMAnalyzer.FIYATLAR['Mesken_Yuksek']) + \
                   (daily_kwh_low * NILMAnalyzer.FIYATLAR['Mesken_Dusuk'])
        
        monthly_tl = daily_tl * 30
        yearly_tl = daily_tl * 365
        
        return daily_tl, monthly_tl, yearly_tl
    
    @staticmethod
    def generate_personalized_recommendations(consumption: float, hour: int, nilm: dict, 
                                            consumption_profile: dict, anomalies: dict, hane_no: int = 1, hane_tipi: str = 'orta') -> dict:
        """Hanenin verilerine dayalı kişiselleştirilmiş öneriler üret - Gerçekçi fiyatlandırma"""
        recommendations = []
        savings_potential = 0.0
        
        # 1. Tüketim Variabilitesi Analizi
        cv = consumption_profile.get('cv', 0)
        if cv > 0.5:
            tasarruf_kwh = consumption * 0.08
            daily_tl, monthly_tl, yearly_tl = EnergyOptimizer.calculate_daily_savings(tasarruf_kwh)
            recommendations.append({
                'no': 1,
                'seviye': '🟠 UYARI',
                'baslik': f'Yüksek Tüketim Değişkenliği (CV: {cv:.2f})',
                'tafsil': f'Haneniz çok değişken tüketim gösteriyor (Normal: <0.3)',
                'aksiyon': 'Cihaz açılıp kapanma sürelerini standardize edin. Zamanlı görevler kullanın.',
                'tasarruf_kwh': round(tasarruf_kwh, 2),
                'tasarruf_gunluk_tl': round(daily_tl, 2),
                'tasarruf_aylik_tl': round(monthly_tl, 2),
                'tasarruf_yillik_tl': round(yearly_tl, 2),
                'tip': 'verim'
            })
            savings_potential += tasarruf_kwh
        
        # 2. Sıcaklık Korelasyonu
        temp_corr = consumption_profile.get('temp_correlation', 0)
        if temp_corr > 0.6:
            tasarruf_kwh = consumption * 0.15
            daily_tl, monthly_tl, yearly_tl = EnergyOptimizer.calculate_daily_savings(tasarruf_kwh)
            rec_no = len(recommendations) + 1
            recommendations.append({
                'no': rec_no,
                'seviye': '🔴 KRİTİK',
                'baslik': f'Sıcaklık Bağımlılığı Yüksek (r: {temp_corr:.2f})',
                'tafsil': 'Hanenizin tüketimi sıcaklıkla çok bağlantılı - HVAC sistemi verimsiz',
                'aksiyon': 'İzolasyon iyileştir, programlanabilir termostat kur, perdeyi etkin kullan',
                'tasarruf_kwh': round(tasarruf_kwh, 2),
                'tasarruf_gunluk_tl': round(daily_tl, 2),
                'tasarruf_aylik_tl': round(monthly_tl, 2),
                'tasarruf_yillik_tl': round(yearly_tl, 2),
                'tip': 'hvac'
            })
            savings_potential += tasarruf_kwh
        
        # 3. Güç Faktörü Sorunları
        pf_issues = consumption_profile.get('pf_issues', 0)
        pf_mean = consumption_profile.get('pf_mean', 0.85)
        if pf_mean < 0.8 or pf_issues > 10:
            tasarruf_kwh = consumption * 0.05
            daily_tl, monthly_tl, yearly_tl = EnergyOptimizer.calculate_daily_savings(tasarruf_kwh)
            rec_no = len(recommendations) + 1
            recommendations.append({
                'no': rec_no,
                'seviye': '🟡 ORTA',
                'baslik': f'Düşük Güç Faktörü (PF: {pf_mean:.2f})',
                'tafsil': f'Reactive güç yüksek - {pf_issues} interval\'de PF < 0.75',
                'aksiyon': 'Kapasitif kompenzasyon ekle, yüksek reaktif cihazları kontrol et',
                'tasarruf_kwh': round(tasarruf_kwh, 2),
                'tasarruf_gunluk_tl': round(daily_tl, 2),
                'tasarruf_aylik_tl': round(monthly_tl, 2),
                'tasarruf_yillik_tl': round(yearly_tl, 2),
                'tip': 'pf'
            })
            savings_potential += tasarruf_kwh
        
        # 4. Anomali Tespiti - Beklenmedik Tüketim
        high_anom = anomalies.get('high_consumption', 0)
        if high_anom > 5:
            tasarruf_kwh = consumption * 0.12
            daily_tl, monthly_tl, yearly_tl = EnergyOptimizer.calculate_daily_savings(tasarruf_kwh)
            rec_no = len(recommendations) + 1
            recommendations.append({
                'no': rec_no,
                'seviye': '🔴 KRİTİK',
                'baslik': f'{high_anom} Beklenmedik Yüksek Tüketim Olayı',
                'tafsil': f'Hanenizde {high_anom} kez normal seviyeleri aşan tüketim tespit edildi',
                'aksiyon': 'Enerji audit yapın - eski/bozuk cihazları kontrol edin, phantom load araştırın',
                'tasarruf_kwh': round(tasarruf_kwh, 2),
                'tasarruf_gunluk_tl': round(daily_tl, 2),
                'tasarruf_aylik_tl': round(monthly_tl, 2),
                'tasarruf_yillik_tl': round(yearly_tl, 2),
                'tip': 'anomali'
            })
            savings_potential += tasarruf_kwh
        
        # 5. Zirve Saatleri - Pik Tüketim
        peak_hours = consumption_profile.get('peak_hours', [])
        if 17 in peak_hours or 18 in peak_hours:
            tasarruf_kwh = consumption * 0.10
            daily_tl, monthly_tl, yearly_tl = EnergyOptimizer.calculate_daily_savings(tasarruf_kwh)
            rec_no = len(recommendations) + 1
            recommendations.append({
                'no': rec_no,
                'seviye': '🔴 KRİTİK',
                'baslik': 'Pik Saatlerde Yüksek Tüketim',
                'tafsil': f'Haneniz zirve saatlerde (17-18) tepe tüketim yapıyor',
                'aksiyon': 'Ağır işleri (çamaşır, bulaşık) 22:00 sonrasına taşıyın. Klima 25°C\'ye ayarlayın.',
                'tasarruf_kwh': round(tasarruf_kwh, 2),
                'tasarruf_gunluk_tl': round(daily_tl, 2),
                'tasarruf_aylik_tl': round(monthly_tl, 2),
                'tasarruf_yillik_tl': round(yearly_tl, 2),
                'tip': 'pik'
            })
            savings_potential += tasarruf_kwh
        
        # 6. İstatistiksel Aykırılık - Q1/Q3 dışında
        q25 = consumption_profile.get('q25', 0)
        q75 = consumption_profile.get('q75', 0)
        if (q75 - q25) / consumption_profile.get('median', 1) > 0.8:
            tasarruf_kwh = consumption * 0.07
            daily_tl, monthly_tl, yearly_tl = EnergyOptimizer.calculate_daily_savings(tasarruf_kwh)
            rec_no = len(recommendations) + 1
            recommendations.append({
                'no': rec_no,
                'seviye': '🟡 ORTA',
                'baslik': 'Geniş Tüketim Aralığı',
                'tafsil': f'Hanenizin Q1-Q3 aralığı geniş ({q25:.1f}-{q75:.1f} kWh)',
                'aksiyon': 'Tüketim alışkanlıklarını standardize et, otomasyonu artır',
                'tasarruf_kwh': round(tasarruf_kwh, 2),
                'tasarruf_gunluk_tl': round(daily_tl, 2),
                'tasarruf_aylik_tl': round(monthly_tl, 2),
                'tasarruf_yillik_tl': round(yearly_tl, 2),
                'tip': 'desen'
            })
            savings_potential += tasarruf_kwh
        
        # Eğer hiç tavsiye yoksa temel bilgi
        if not recommendations:
            tasarruf_kwh = consumption * 0.03
            daily_tl, monthly_tl, yearly_tl = EnergyOptimizer.calculate_daily_savings(tasarruf_kwh)
            recommendations.append({
                'no': 1,
                'seviye': '🟢 İYİ',
                'baslik': 'Enerji Tüketimi Normal',
                'tafsil': f'Hane #{hane_no} normal tüketim paternine sahip',
                'aksiyon': 'Mevcut alışkanlıklarınızı devam ettirin. Enerji verimi zaten iyi.',
                'tasarruf_kwh': round(tasarruf_kwh, 2),
                'tasarruf_gunluk_tl': round(daily_tl, 2),
                'tasarruf_aylik_tl': round(monthly_tl, 2),
                'tasarruf_yillik_tl': round(yearly_tl, 2),
                'tip': 'normal'
            })
        
        # Final tasarruf hesaplaması
        final_savings = min(savings_potential, consumption * 0.3)
        daily_tl_final, monthly_tl_final, yearly_tl_final = EnergyOptimizer.calculate_daily_savings(final_savings)
        
        return {
            'aksiyon': recommendations[0]['baslik'] if recommendations else "Normal",
            'odul_puani': min(200, 50 + int(savings_potential * 100)),
            'tahmini_tasarruf_kwh': round(final_savings, 2),
            'tahmini_tasarruf_gunluk_tl': round(daily_tl_final, 2),
            'tahmini_tasarruf_aylik_tl': round(monthly_tl_final, 2),
            'tahmini_tasarruf_yillik_tl': round(yearly_tl_final, 2),
            'tahmini_maliyet_tasarrufu_tl': round(monthly_tl_final, 2),  # Uyumluluk için aylık değer
            'recommendations': recommendations[:6],
            'toplam_potansiyel_tasarruf': round(savings_potential, 2),
            'profil_analizi': consumption_profile,
            'anomali_tespiti': anomalies
        }
