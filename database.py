import hashlib
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, JSON, Boolean, ForeignKey, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

DATABASE_URL = os.environ.get('DATABASE_URL')

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Organization(Base):
    """Şirket/Kuruluş tablosu"""
    __tablename__ = 'organizations'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ad = Column(String(255), unique=True, nullable=False)
    vergi_no = Column(String(50), unique=True)
    bolge = Column(String(100), default='Manisa/Yunusemre')
    olusturulma_tarihi = Column(DateTime, default=datetime.now)
    aktif = Column(Boolean, default=True)
    
    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    simulations = relationship("SimulasyonKaydi", back_populates="organization", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Organization(id={self.id}, ad={self.ad})>"


class User(Base):
    """Kullanıcı tablosu"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    sifre_hash = Column(String(255), nullable=False)
    ad_soyad = Column(String(255), nullable=False)
    rol = Column(String(50), default='kullanici')  # admin, supervisor, kullanici
    olusturulma_tarihi = Column(DateTime, default=datetime.now)
    son_giris = Column(DateTime)
    aktif = Column(Boolean, default=True)
    
    organization = relationship("Organization", back_populates="users")
    profiles = relationship("KullaniciProfili", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user")
    
    def set_password(self, password: str):
        self.sifre_hash = hashlib.sha256(password.encode()).hexdigest()
    
    def check_password(self, password: str) -> bool:
        return self.sifre_hash == hashlib.sha256(password.encode()).hexdigest()
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"


class SimulasyonKaydi(Base):
    """Simülasyon sonuçlarını saklamak için tablo"""
    __tablename__ = 'simulasyon_kayitlari'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'))
    tarih = Column(DateTime, default=datetime.now)
    yz_id = Column(String(50))
    bolge = Column(String(100), default='Manisa/Yunusemre')
    
    toplam_tuketim_kwh = Column(Float)
    hvac_yuk_yuzdesi = Column(Float)
    ortalama_pf = Column(Float)
    verimsizlik_skoru = Column(Integer)
    
    bolgesel_durum = Column(String(50))
    sebeke_yuk_mw = Column(Float)
    
    aksiyon = Column(Text)
    odul_puani = Column(Integer)
    tahmini_tasarruf_kwh = Column(Float)
    tahmini_maliyet_tasarrufu_tl = Column(Float)
    
    cihaz_dagilimi = Column(JSON)
    
    organization = relationship("Organization", back_populates="simulations")
    user = relationship("User")
    
    def __repr__(self):
        return f"<SimulasyonKaydi(id={self.id}, tarih={self.tarih})>"


class KullaniciProfili(Base):
    """Kullanıcı tercihlerini saklamak için tablo"""
    __tablename__ = 'kullanici_profilleri'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    yz_id = Column(String(50))
    olusturulma_tarihi = Column(DateTime, default=datetime.now)
    guncelleme_tarihi = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    aylik_tuketim_hedefi_kwh = Column(Float, default=300.0)
    tasarruf_hedefi_yuzde = Column(Float, default=15.0)
    tercih_edilen_sicaklik = Column(Float, default=22.0)
    
    bildirim_tercihi = Column(String(20), default='anlik')
    puan_gecmisi = Column(Integer, default=0)
    enerji_profili = Column(String(50), default='standart')
    
    user = relationship("User", back_populates="profiles")
    
    def __repr__(self):
        return f"<KullaniciProfili(id={self.id}, user_id={self.user_id})>"


class Hane(Base):
    """30 Haneden oluşan AMI veri tablosu"""
    __tablename__ = 'haneler'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    hane_no = Column(Integer, unique=True, nullable=False)  # 1-30
    bolge = Column(String(100), default='Manisa/Yunusemre')
    adres = Column(String(255))
    yz_id = Column(String(50), unique=True)
    
    olusturulma_tarihi = Column(DateTime, default=datetime.now)
    aktif = Column(Boolean, default=True)
    
    aylik_ortalama_tuketim = Column(Float, default=300.0)
    peak_tuketim = Column(Float, default=2.5)
    pf_ortalama = Column(Float, default=0.85)
    
    ami_verisi = relationship("AMIVeri", back_populates="hane", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Hane(hane_no={self.hane_no}, yz_id={self.yz_id})>"


class AMIVeri(Base):
    """Her hane için 15 dakikalık AMI verileri"""
    __tablename__ = 'ami_veriler'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    hane_id = Column(Integer, ForeignKey('haneler.id'), nullable=False)
    zaman_damgasi = Column(DateTime, nullable=False)
    
    tuketim_kwh = Column(Float)
    guc_faktoru = Column(Float)
    sicaklik_c = Column(Float)
    thd_yuzdesi = Column(Float)
    
    hvac_kwh = Column(Float)
    buzdolabi_kwh = Column(Float)
    camasir_kwh = Column(Float)
    su_isitici_kwh = Column(Float)
    aydinlatma_kwh = Column(Float)
    diger_kwh = Column(Float)
    
    hane = relationship("Hane", back_populates="ami_verisi")
    
    def __repr__(self):
        return f"<AMIVeri(hane_id={self.hane_id}, zaman_damgasi={self.zaman_damgasi})>"


class AuditLog(Base):
    """Denetim logu tablosu"""
    __tablename__ = 'audit_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    organization_id = Column(Integer, ForeignKey('organizations.id'))
    aksiyon = Column(String(255), nullable=False)
    tablo = Column(String(100))
    kayit_id = Column(Integer)
    eski_veri = Column(JSON)
    yeni_veri = Column(JSON)
    tarih = Column(DateTime, default=datetime.now)
    ip_adresi = Column(String(50))
    
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, aksiyon={self.aksiyon}, tarih={self.tarih})>"


def init_db():
    """Veritabanı tablolarını oluştur"""
    Base.metadata.create_all(bind=engine)
    _create_default_org()
    return True


def _create_default_org():
    """Varsayılan kuruluş oluştur ve 30 hane ekle"""
    db = SessionLocal()
    try:
        existing = db.query(Organization).filter(Organization.ad == "Demo Şirketi").first()
        if not existing:
            org = Organization(ad="Demo Şirketi", vergi_no="12345678901", bolge="Manisa/Yunusemre")
            db.add(org)
            
            user = User(
                organization_id=1,
                email="admin@demo.com",
                ad_soyad="Admin Kullanıcı",
                rol="admin"
            )
            user.set_password("admin123")
            db.add(user)
            db.commit()
        
        # 30 hane ekle
        existing_haneler = db.query(Hane).count()
        if existing_haneler == 0:
            for i in range(1, 31):
                hane = Hane(
                    hane_no=i,
                    bolge='Manisa/Yunusemre',
                    adres=f'Sokak No: {i}, Yunusemre',
                    yz_id=f'YZ{i:03d}ABC{5000+i:05d}',
                    aylik_ortalama_tuketim=250 + (i * 5) % 100,
                    peak_tuketim=2.0 + (i * 0.1) % 1.5,
                    pf_ortalama=0.80 + (i * 0.01) % 0.15
                )
                db.add(hane)
            db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def get_db():
    """Veritabanı oturumu al"""
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


def create_user(organization_id: int, email: str, password: str, ad_soyad: str, rol: str = "kullanici"):
    """Yeni kullanıcı oluştur"""
    db = get_db()
    try:
        user = User(
            organization_id=organization_id,
            email=email,
            ad_soyad=ad_soyad,
            rol=rol
        )
        user.set_password(password)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


def authenticate_user(email: str, password: str):
    """Kullanıcı kimliğini doğrula"""
    db = get_db()
    try:
        user = db.query(User).filter(User.email == email, User.aktif == True).first()
        if user and user.check_password(password):
            user.son_giris = datetime.now()
            db.commit()
            return {
                'id': user.id,
                'email': user.email,
                'ad_soyad': user.ad_soyad,
                'rol': user.rol,
                'organization_id': user.organization_id,
                'organization_ad': user.organization.ad if user.organization else None
            }
        return None
    finally:
        db.close()


def get_user(user_id: int):
    """Kullanıcı bilgisini getir"""
    db = get_db()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            return {
                'id': user.id,
                'email': user.email,
                'ad_soyad': user.ad_soyad,
                'rol': user.rol,
                'organization_id': user.organization_id,
                'organization_ad': user.organization.ad if user.organization else None
            }
        return None
    finally:
        db.close()


def save_simulation_result(organization_id: int, user_id: int, sim_results):
    """Simülasyon sonuçlarını veritabanına kaydet"""
    db = get_db()
    try:
        nilm = sim_results['nilm']
        ajan = sim_results['ajan']
        eslestirme = sim_results['eslestirme']
        
        kayit = SimulasyonKaydi(
            organization_id=organization_id,
            user_id=user_id,
            yz_id=eslestirme['yz_id'],
            toplam_tuketim_kwh=nilm['toplam_tuketim_kwh'],
            hvac_yuk_yuzdesi=nilm['hvac_yuk_yuzdesi'],
            ortalama_pf=nilm['ortalama_pf'],
            verimsizlik_skoru=nilm['verimsizlik_skoru'],
            bolgesel_durum=eslestirme['bolgesel_durum'],
            sebeke_yuk_mw=eslestirme['sebeke_yuk_mw'],
            aksiyon=ajan['aksiyon'],
            odul_puani=ajan['odul_puani'],
            tahmini_tasarruf_kwh=ajan['tahmini_tasarruf_kwh'],
            tahmini_maliyet_tasarrufu_tl=ajan['tahmini_maliyet_tasarrufu_tl'],
            cihaz_dagilimi=nilm.get('cihaz_dagilimi', {})
        )
        
        db.add(kayit)
        db.commit()
        db.refresh(kayit)
        
        log_audit("Simülasyon Kaydı Oluşturuldu", user_id, organization_id, "simulasyon_kayitlari", kayit.id)
        
        return kayit.id
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


def get_organization_simulations(organization_id: int, limit: int = 100):
    """Şirketin simülasyon kayıtlarını getir"""
    db = get_db()
    try:
        kayitlar = db.query(SimulasyonKaydi).filter(
            SimulasyonKaydi.organization_id == organization_id
        ).order_by(SimulasyonKaydi.tarih.desc()).limit(limit).all()
        return kayitlar
    finally:
        db.close()


def get_organization_stats(organization_id: int):
    """Şirketin istatistiklerini getir"""
    db = get_db()
    try:
        toplam_kayit = db.query(func.count(SimulasyonKaydi.id)).filter(
            SimulasyonKaydi.organization_id == organization_id
        ).scalar() or 0
        
        if toplam_kayit == 0:
            return {
                'toplam_kayit': 0,
                'toplam_kullanici': db.query(func.count(User.id)).filter(User.organization_id == organization_id).scalar() or 0,
                'ort_tuketim': 0,
                'ort_pf': 0,
                'toplam_puan': 0,
                'toplam_tasarruf_kwh': 0,
                'toplam_maliyet_tasarrufu_tl': 0
            }
        
        stats = db.query(
            func.avg(SimulasyonKaydi.toplam_tuketim_kwh).label('ort_tuketim'),
            func.avg(SimulasyonKaydi.ortalama_pf).label('ort_pf'),
            func.sum(SimulasyonKaydi.odul_puani).label('toplam_puan'),
            func.sum(SimulasyonKaydi.tahmini_tasarruf_kwh).label('toplam_tasarruf_kwh'),
            func.sum(SimulasyonKaydi.tahmini_maliyet_tasarrufu_tl).label('toplam_maliyet_tasarrufu_tl')
        ).filter(SimulasyonKaydi.organization_id == organization_id).first()
        
        total_users = db.query(func.count(User.id)).filter(User.organization_id == organization_id).scalar() or 0
        
        return {
            'toplam_kayit': toplam_kayit,
            'toplam_kullanici': total_users,
            'ort_tuketim': round(stats.ort_tuketim or 0, 2),
            'ort_pf': round(stats.ort_pf or 0, 2),
            'toplam_puan': int(stats.toplam_puan or 0),
            'toplam_tasarruf_kwh': round(stats.toplam_tasarruf_kwh or 0, 2),
            'toplam_maliyet_tasarrufu_tl': round(stats.toplam_maliyet_tasarrufu_tl or 0, 2)
        }
    finally:
        db.close()


def get_organization_users(organization_id: int):
    """Şirketin tüm kullanıcılarını getir"""
    db = get_db()
    try:
        users = db.query(User).filter(User.organization_id == organization_id).all()
        return users
    finally:
        db.close()


def log_audit(aksiyon: str, user_id: int, organization_id: int, tablo: str = None, kayit_id: int = None, eski_veri: dict = None, yeni_veri: dict = None):
    """Denetim logu oluştur"""
    db = get_db()
    try:
        log = AuditLog(
            user_id=user_id,
            organization_id=organization_id,
            aksiyon=aksiyon,
            tablo=tablo,
            kayit_id=kayit_id,
            eski_veri=eski_veri,
            yeni_veri=yeni_veri
        )
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def get_audit_logs(organization_id: int, limit: int = 100):
    """Şirketin denetim loglarını getir"""
    db = get_db()
    try:
        logs = db.query(AuditLog).filter(
            AuditLog.organization_id == organization_id
        ).order_by(AuditLog.tarih.desc()).limit(limit).all()
        return logs
    finally:
        db.close()


def update_user_role(user_id: int, new_role: str):
    """Kullanıcı rolünü güncelle"""
    db = get_db()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            old_role = user.rol
            user.rol = new_role
            db.commit()
            log_audit(f"Kullanıcı Rolü Güncellendi: {old_role} -> {new_role}", user_id, user.organization_id, "users", user_id)
            return True
        return False
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()
