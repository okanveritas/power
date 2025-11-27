import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
import hashlib

try:
    from database import authenticate_user, save_simulation_result, get_organization_stats, DB_AVAILABLE, SessionLocal, Hane, AMIVeri
except:
    DB_AVAILABLE = False

try:
    from ml_optimization import NILMAnalyzer, EnergyOptimizer, DataDrivenAnalyzer
except:
    NILMAnalyzer = None
    EnergyOptimizer = None
    DataDrivenAnalyzer = None

st.set_page_config(page_title="POWER-CHALLENGE Demo", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

st.markdown("""<style>
* { box-sizing: border-box; }
.stApp { background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); }
.header-container { display: flex; align-items: center; justify-content: center; gap: 15px; padding: 20px 0; }
.header-logo { max-width: 80px; height: auto; }
.main-header { background: linear-gradient(90deg, #d5275f 0%, #e86525 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: clamp(1.8rem, 5vw, 2.5rem); font-weight: bold; text-align: center; }
.team-credit { text-align: center; font-size: 0.85rem; color: #e86525; font-style: italic; margin-top: 8px; }
.metric-card { background: linear-gradient(145deg, #1e3a5f, #16213e); border-radius: 15px; padding: clamp(12px, 3vw, 20px); border: 1px solid #d5275f; box-shadow: 0 8px 32px rgba(213, 39, 95, 0.2); }
.security-box { background: linear-gradient(145deg, #0d2137, #162447); border-radius: 15px; padding: clamp(15px, 3vw, 25px); border: 2px solid #e86525; margin: clamp(8px, 2vw, 10px) 0; }
.critical-alert { background: linear-gradient(145deg, #dc454c, #e86525); color: white; padding: clamp(15px, 3vw, 20px); border-radius: 15px; text-align: center; font-size: clamp(1.1rem, 3vw, 1.3rem); font-weight: bold; animation: pulse 2s infinite; margin-bottom: clamp(15px, 3vw, 20px); }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(220, 69, 76, 0.7); } 70% { box-shadow: 0 0 0 20px rgba(220, 69, 76, 0); } 100% { box-shadow: 0 0 0 0 rgba(220, 69, 76, 0); } }
.reward-badge { background: linear-gradient(145deg, #d5275f, #e86525); color: white; padding: clamp(20px, 4vw, 30px); border-radius: 20px; text-align: center; font-size: clamp(2rem, 5vw, 3rem); font-weight: bold; box-shadow: 0 10px 40px rgba(213, 39, 95, 0.4); margin: clamp(15px, 3vw, 20px) 0; }
.data-flow-box { background: rgba(22, 33, 62, 0.8); border: 2px dashed #e86525; border-radius: 10px; padding: clamp(12px, 2vw, 15px); margin: clamp(8px, 2vw, 10px) 0; text-align: center; font-size: clamp(0.85rem, 1.5vw, 1rem); }
.kvkk-badge { background: linear-gradient(145deg, #d5275f, #e86525); color: white; padding: clamp(8px, 1.5vw, 10px) clamp(15px, 2vw, 20px); border-radius: 25px; font-weight: bold; display: inline-block; font-size: clamp(0.8rem, 1.5vw, 0.95rem); }
.stTabs [data-baseweb="tab-list"] { gap: 4px; flex-wrap: wrap; }
.stTabs [data-baseweb="tab"] { background-color: #16213e; border-radius: 10px; padding: clamp(8px, 1.5vw, 10px) clamp(12px, 2vw, 20px); color: white; font-size: clamp(0.85rem, 1.5vw, 1rem); white-space: normal; }
.stTabs [aria-selected="true"] { background: linear-gradient(90deg, #d5275f, #e86525); }
@media (max-width: 480px) { .stContainer { padding-left: 0.5rem; padding-right: 0.5rem; } .header-logo { max-width: 60px; } }
</style>""", unsafe_allow_html=True)

if 'user' not in st.session_state:
    st.session_state.user = None
if 'sim_results' not in st.session_state:
    st.session_state.sim_results = None
if 'selected_hane' not in st.session_state:
    st.session_state.selected_hane = 1

def generate_household_hash(hane_no, org_id=1):
    unique_string = f"POWER-CHALLENGE-HANE-{hane_no}-ORG-{org_id}-2025"
    return hashlib.sha256(unique_string.encode()).hexdigest()[:16].upper()

def generate_30_household_data():
    """30 haneden oluşan AMI verisi - Her hane benzersiz profil"""
    haneler_data = {}
    for hane_no in range(1, 31):
        np.random.seed(42 + hane_no)
        df_list = []
        end_date = datetime(2025, 11, 26, 23, 45)
        start_date = end_date - timedelta(days=30)
        
        hane_type = 'düşük' if hane_no % 3 == 0 else ('yüksek' if hane_no % 3 == 1 else 'orta')
        base_peak = 1.3 if hane_type == 'düşük' else (3.2 if hane_type == 'yüksek' else 2.3)
        peak = base_peak + np.random.normal(0, 0.15)
        
        pf_base = 0.90 if hane_no % 5 == 0 else (0.73 if hane_no % 5 == 1 else (0.80 if hane_no % 5 == 2 else 0.85))
        verim_base = 88 if hane_type == 'yüksek' else (92 if hane_type == 'düşük' else 85)
        
        for ts in pd.date_range(start=start_date, end=end_date, freq='15min'):
            hour = ts.hour
            
            if 17 <= hour <= 18:
                hour_factor = 2.9 if hane_type == 'yüksek' else (1.6 if hane_type == 'düşük' else 2.1)
            elif 7 <= hour <= 9 or 19 <= hour <= 21:
                hour_factor = 2.1 if hane_type == 'yüksek' else (1.2 if hane_type == 'düşük' else 1.6)
            elif 22 <= hour or hour <= 6:
                hour_factor = 0.28 if hane_type == 'yüksek' else (0.22 if hane_type == 'düşük' else 0.25)
            else:
                hour_factor = 1.3 if hane_type == 'yüksek' else (0.75 if hane_type == 'düşük' else 1.0)
            
            load = peak * hour_factor + np.random.normal(0, 0.12)
            tuketim = max(0.25, load)
            
            df_list.append({
                'Hane': hane_no,
                'Hane_Tipi': hane_type,
                'Verim_Base': verim_base,
                'Zaman': ts,
                'Tuketim_kWh': tuketim,
                'PF': min(0.99, max(0.60, pf_base + np.random.normal(0, 0.05))),
                'Sicaklik_C': 18 + 8 * np.sin((hour - 6) * np.pi / 12) + np.random.normal(0, 1.3),
                'THD_%': (10 if 17 <= hour <= 18 else 5.2) + np.random.normal(0, 0.7)
            })
        
        haneler_data[hane_no] = pd.DataFrame(df_list)
    
    return haneler_data

def run_simulation_for_household(hane_no: int):
    """Ev spesifik simülasyon - Veriye dayalı ML analizi"""
    haneler_data = generate_30_household_data()
    ami_df = haneler_data.get(hane_no, pd.DataFrame())
    
    if ami_df.empty:
        return None
    
    total_consumption = ami_df['Tuketim_kWh'].sum()
    hane_hash = generate_household_hash(hane_no, 1)
    hane_tipi = ami_df['Hane_Tipi'].iloc[0]
    
    if NILMAnalyzer:
        nilm_result = NILMAnalyzer.disaggregate(total_consumption, ami_df['Zaman'].iloc[0], hane_no, hane_tipi)
    else:
        nilm_result = {
            'HVAC': {'tuketim_kwh': total_consumption * 0.42, 'yuzde': 42, 'durum': 'Yüksek', 'verim_skoru': 85},
            'Buzdolabı': {'tuketim_kwh': total_consumption * 0.18, 'yuzde': 18, 'durum': 'Normal', 'verim_skoru': 92},
            'Çamaşır Makinesi': {'tuketim_kwh': total_consumption * 0.15, 'yuzde': 15, 'durum': 'Normal', 'verim_skoru': 88},
            'Su Isıtıcı': {'tuketim_kwh': total_consumption * 0.12, 'yuzde': 12, 'durum': 'Normal', 'verim_skoru': 80},
            'Aydınlatma': {'tuketim_kwh': total_consumption * 0.08, 'yuzde': 8, 'durum': 'Normal', 'verim_skoru': 95},
            'Diğer': {'tuketim_kwh': total_consumption * 0.05, 'yuzde': 5, 'durum': 'Normal', 'verim_skoru': 75}
        }
    
    consumption_profile = {}
    anomalies = {}
    if DataDrivenAnalyzer:
        analyzer = DataDrivenAnalyzer()
        consumption_profile = analyzer.analyze_consumption_pattern(ami_df)
        anomalies = analyzer.detect_anomalies(ami_df)
    
    if EnergyOptimizer:
        opt_result = EnergyOptimizer.generate_personalized_recommendations(
            total_consumption, datetime.now().hour, nilm_result, 
            consumption_profile, anomalies, hane_no, hane_tipi
        )
    else:
        opt_result = {
            'aksiyon': 'Enerji optimize et', 
            'odul_puani': 90, 
            'tahmini_tasarruf_kwh': total_consumption * 0.15,
            'recommendations': []
        }
    
    return {
        'ami_df': ami_df,
        'hane_no': hane_no,
        'hane_hash': hane_hash,
        'consumption_profile': consumption_profile,
        'anomalies': anomalies,
        'nilm': {
            'toplam_tuketim_kwh': round(total_consumption, 2),
            'hvac_yuk_yuzdesi': 42.0,
            'ortalama_pf': round(ami_df['PF'].mean(), 3),
            'verimsizlik_skoru': 85,
            'kritik_saat_araligi': '17:00-18:30',
            'cihaz_dagilimi': nilm_result
        },
        'eslestirme': {'yz_id': f'YZ{hane_no:03d}ABC{5000+hane_no:05d}', 'bolgesel_durum': 'KRİTİK ZİRVE', 'sebeke_yuk_mw': 42.0},
        'ajan': opt_result
    }

def render_login():
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.markdown('<div style="text-align: center;"><img src="file/team_logo.png" style="max-width: 120px; margin-bottom: 10px;"></div>', unsafe_allow_html=True)
        try:
            st.image("team_logo.png", width=120, use_container_width=False)
        except:
            pass
        
        st.markdown('<h1 class="main-header">⚡ POWER-CHALLENGE</h1><div class="team-credit">Design by Okan Yaldız & Eylül Han</div>', unsafe_allow_html=True)
        st.markdown('<div class="security-box">', unsafe_allow_html=True)
        st.markdown("#### 🔐 Giriş Yap")
        email = st.text_input("📧 E-mail", value="admin@demo.com")
        password = st.text_input("🔐 Şifre", value="admin123", type="password")
        if st.button("Giriş", type="primary", use_container_width=True):
            user = authenticate_user(email, password)
            if user:
                st.session_state.user = user
                st.success("✅ Giriş başarılı!")
                st.rerun()
            else:
                st.error("❌ Giriş başarısız!")
        st.markdown('</div>', unsafe_allow_html=True)

def render_security():
    st.markdown("### 🛡️ Güvenlik & Mimari")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="security-box"><h4 style="color: #00d9ff;">🔐 KVKK Uyumlu</h4><p>Anonimleştirme + YZ ID</p></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="security-box"><h4 style="color: #e86525;">🏗️ ML/DL Mimarisi</h4><p>NILM + Optimizer</p></div>', unsafe_allow_html=True)
    if st.session_state.sim_results:
        st.code(f"YZ_ID: {st.session_state.sim_results['eslestirme']['yz_id']}")

def render_analysis():
    st.markdown("### 📊 YZ Analizi (NILM)")
    if st.session_state.sim_results:
        nilm = st.session_state.sim_results['nilm']
        hane_hash = st.session_state.sim_results.get('hane_hash', 'N/A')
        
        col1, col2, col3, col4 = st.columns(4)
        with col1: st.metric("Tüketim", f"{nilm['toplam_tuketim_kwh']:.1f} kWh")
        with col2: st.metric("Verim", f"{nilm['verimsizlik_skoru']}/100")
        with col3: st.metric("PF", f"{nilm['ortalama_pf']:.3f}")
        with col4: st.metric("Kritik", nilm['kritik_saat_araligi'])
        
        st.markdown(f"**🔐 Hane Kimlik Kodu:** `{hane_hash}`")
        st.markdown("---")
        st.markdown("#### 🔍 Cihaz Ayrıştırma (6 Cihaz NILM)")
        
        col1, col2 = st.columns(2)
        with col1:
            labels = list(nilm['cihaz_dagilimi'].keys())
            values = [nilm['cihaz_dagilimi'][c]['yuzde'] for c in labels]
            fig = go.Figure(data=[go.Pie(labels=labels, values=values, marker=dict(colors=['#d5275f', '#e86525', '#dc454c', '#f39c12', '#3498db', '#95a5a6']))])
            fig.update_layout(height=350, paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            data = []
            for c in labels:
                cihaz_info = nilm['cihaz_dagilimi'][c]
                data.append({
                    'Cihaz': c,
                    'Yük (%)': cihaz_info['yuzde'],
                    'kWh': round(cihaz_info['tuketim_kwh'], 2),
                    'Verim': f"{cihaz_info.get('verim_skoru', 85)}/100",
                    'Durum': cihaz_info['durum']
                })
            st.dataframe(pd.DataFrame(data), use_container_width=True)
        
        st.markdown("---")
        st.markdown("#### 📈 Cihaz Detayları")
        for cihaz, info in nilm['cihaz_dagilimi'].items():
            with st.expander(f"**{cihaz}** - {info['durum']}"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Tüketim", f"{info['tuketim_kwh']:.2f} kWh")
                with col2:
                    st.metric("Verim Skoru", f"{info.get('verim_skoru', 85)}/100")
                with col3:
                    st.metric("Tasarruf Potansiyeli", f"{info.get('teorik_tasarruf_potansiyeli', 0):.2f} kWh")

def render_optimization():
    st.markdown("### 🏆 Optimizasyon (ML - 5+ Önerisi)")
    if st.session_state.sim_results:
        ajan = st.session_state.sim_results['ajan']
        
        col1, col2, col3, col4 = st.columns(4)
        with col1: st.metric("Tahmini Tasarruf", f"{ajan['tahmini_tasarruf_kwh']:.1f} kWh")
        with col2: st.metric("Günlük Tasarruf", f"₺{ajan.get('tahmini_tasarruf_gunluk_tl', 0):.2f}")
        with col3: st.metric("Aylık Tasarruf", f"₺{ajan.get('tahmini_tasarruf_aylik_tl', 0):.2f}")
        with col4: st.metric("Ödül Puanı", f"+{ajan['odul_puani']}")
        
        st.markdown("---")
        st.markdown("#### 💡 AI Tarafından Üretilen Öneriler")
        
        recommendations = ajan.get('recommendations', [])
        for rec in recommendations:
            cols = st.columns([0.5, 4, 1])
            with cols[0]:
                st.markdown(rec['seviye'], unsafe_allow_html=True)
            with cols[1]:
                with st.expander(f"**{rec['baslik']}** - Aylık: ₺{rec.get('tasarruf_aylik_tl', 0):.2f}"):
                    st.write(f"📝 {rec['tafsil']}")
                    st.write(f"✅ **Aksiyon:** {rec['aksiyon']}")
                    col_t1, col_t2, col_t3 = st.columns(3)
                    with col_t1: st.metric("kWh", f"{rec['tasarruf_kwh']:.2f}")
                    with col_t2: st.metric("Günlük", f"₺{rec.get('tasarruf_gunluk_tl', 0):.2f}")
                    with col_t3: st.metric("Aylık", f"₺{rec.get('tasarruf_aylik_tl', 0):.2f}")
            with cols[2]:
                st.write(f"#{rec['no']}")

def render_history():
    st.markdown("### 📜 Veriler & İstatistikler")
    if st.session_state.sim_results:
        if DB_AVAILABLE and st.session_state.user:
            stats = get_organization_stats(st.session_state.user['organization_id'])
            col1, col2, col3, col4 = st.columns(4)
            with col1: st.metric("Simülasyon", stats['toplam_kayit'])
            with col2: st.metric("Tasarruf (kWh)", f"{stats['toplam_tasarruf_kwh']:.1f}")
            with col3: st.metric("Puan", stats['toplam_puan'])
            with col4: st.metric("PF Ort.", f"{stats['ort_pf']:.3f}")
        
        st.markdown("---")
        sub_tab1, sub_tab2 = st.tabs(["AMI Verisi", "Cihaz Ayrıştırma"])
        with sub_tab1:
            st.dataframe(st.session_state.sim_results['ami_df'].tail(30), use_container_width=True)
        with sub_tab2:
            nilm = st.session_state.sim_results['nilm']
            data = [{'Cihaz': c, 'Yük (%)': nilm['cihaz_dagilimi'][c]['yuzde'], 'kWh': round(nilm['cihaz_dagilimi'][c]['tuketim_kwh'], 2), 'Durum': nilm['cihaz_dagilimi'][c]['durum']} for c in nilm['cihaz_dagilimi'].keys()]
            st.dataframe(pd.DataFrame(data), use_container_width=True)

def render_profile():
    st.markdown("### 👤 Kullanıcı & 30 Hane Yönetimi")
    if st.session_state.user:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Ad:** {st.session_state.user.get('ad_soyad', 'Demo')}")
            st.markdown(f"**E-mail:** {st.session_state.user.get('email', '-')}")
        with col2:
            st.markdown(f"**Kuruluş:** {st.session_state.user.get('organization_ad', 'Demo Şirketi')}")

if st.session_state.user is None:
    render_login()
else:
    st.markdown('<h1 class="main-header">⚡ POWER-CHALLENGE - 30 Hane NILM Sistemi</h1><div class="team-credit">Okan Yaldız & Eylül Han tarafından tasarlandı</div>', unsafe_allow_html=True)
    
    with st.sidebar:
        st.markdown(f"### {st.session_state.user['ad_soyad']}")
        if st.button("🚪 Çıkış", use_container_width=True):
            st.session_state.user = None
            st.rerun()
        
        st.markdown("---")
        st.markdown("### 🏠 Hane Seçim (1-30)")
        hane_no = st.selectbox("Hangi haneyi analiz et?", range(1, 31), key="hane_select")
        st.session_state.selected_hane = hane_no
        
        if st.button("▶️ Simülasyon Çalıştır", type="primary", use_container_width=True):
            st.session_state.sim_results = run_simulation_for_household(hane_no)
            if DB_AVAILABLE and st.session_state.user:
                try:
                    save_simulation_result(st.session_state.user['organization_id'], st.session_state.user['id'], st.session_state.sim_results)
                except:
                    pass
            st.success(f"✅ Hane {hane_no} simülasyonu tamamlandı!")
        
        st.markdown("---")
        st.markdown("### 📥 İndir")
        if st.session_state.sim_results:
            ami_csv = st.session_state.sim_results['ami_df'].to_csv(index=False)
            st.download_button("📈 AMI CSV", ami_csv, f"hane_{hane_no}_ami.csv", "text/csv", use_container_width=True)
    
    if st.session_state.sim_results is None:
        st.session_state.sim_results = run_simulation_for_household(st.session_state.selected_hane)
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🛡️ Güvenlik", "📊 NILM", "🏆 Optimizasyon", "📜 Veriler", "👤 Profil"])
    
    with tab1: render_security()
    with tab2: render_analysis()
    with tab3: render_optimization()
    with tab4: render_history()
    with tab5: render_profile()
