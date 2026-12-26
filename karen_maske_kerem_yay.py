import base64
import json
import math
import os
import random
import socket
from datetime import datetime
from pathlib import Path

CONFIG_FILE = Path("karen_config.json")

MODES = {
    "hizli": "Kısa, net ve en hızlı şekilde cevap ver.",
    "pro": "Detaylı, derin ve yüksek doğrulukla analiz ederek cevap ver.",
    "uzgun": "Duygusal, durgun ve hüzünlü bir tonla cevap ver.",
    "sinirli": "Sert, sabırsız ve lafı dolandırmadan, küfür etmeden cevap ver.",
}


def load_config() -> dict:
    default_config = {
        "assistant_name": "Karen AI",
        "creator": "Cevdet Türkmenli",
        "mode": "hizli",
        "use_api": False,
        "permissions": {
            "microphone": False,
            "apps": False,
            "media": False,
            "bluetooth": False,
            "volume": False,
        },
        "recent_speakers": [],
        "notes": [],
    }
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                default_config.update(data)
        except Exception:
            pass
    return default_config


def save_config(cfg: dict) -> None:
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def record_speaker(cfg: dict, speaker: str, last_message: str) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cfg["recent_speakers"] = [
        item for item in cfg["recent_speakers"] if item["name"] != speaker
    ]
    cfg["recent_speakers"].insert(
        0, {"name": speaker, "last_message": last_message, "time": now}
    )
    cfg["recent_speakers"] = cfg["recent_speakers"][:10]
    save_config(cfg)


def request_permission(cfg: dict, perm_key: str, description: str) -> bool:
    if cfg["permissions"].get(perm_key):
        return True
    print(f"[İzin İsteği] '{perm_key}' erişimi gerekli: {description}")
    ans = input("Kabul ediyor musunuz? (evet/hayir): ").strip().lower()
    allowed = ans in ("evet", "e", "yes", "y")
    cfg["permissions"][perm_key] = allowed
    save_config(cfg)
    return allowed


def extract_song_name(text: str) -> str:
    cleaned = text.lower().strip()
    for prefix in ("hey karen", "bana", "şarkısını aç", "şarkıyı aç", "aç", "çal", "oynat"):
        cleaned = cleaned.replace(prefix, " ")
    return " ".join(cleaned.split()).strip()


class OdaTabanliOnlineIstemci:
    def __init__(self, host: str = "127.0.0.1", port: int = 5050, timeout: float = 2.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.aktif_oda: str | None = None
        self.oyuncu_adi: str = "Cevdet"

    def odaya_gir(self, oda_kodu: str, oyuncu_adi: str = "Cevdet") -> dict | None:
        kod = oda_kodu.strip().upper()
        if not kod:
            return None
        self.aktif_oda = kod
        self.oyuncu_adi = oyuncu_adi.strip() or "Cevdet"
        return self._gonder_al({
            "type": "join_room",
            "room_code": self.aktif_oda,
            "player": self.oyuncu_adi,
            "time": datetime.now().strftime("%H:%M:%S"),
        })

    def durum_gonder(self, oyun_durumu: dict) -> dict | None:
        if not self.aktif_oda:
            return None
        return self._gonder_al({
            "type": "state_update",
            "room_code": self.aktif_oda,
            "player": self.oyuncu_adi,
            "state": oyun_durumu,
        })

    def ses_paketi_gonder(self, ses_baytlari: bytes, format_adi: str = "wav") -> dict | None:
        if not self.aktif_oda or not ses_baytlari:
            return None
        encoded_audio = base64.b64encode(ses_baytlari).decode("ascii")
        return self._gonder_al({
            "type": "voice_packet",
            "room_code": self.aktif_oda,
            "player": self.oyuncu_adi,
            "audio_format": format_adi,
            "audio_b64": encoded_audio,
            "time": datetime.now().strftime("%H:%M:%S"),
        })

    def _gonder_al(self, paket: dict) -> dict | None:
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
                raw = json.dumps(paket, ensure_ascii=False).encode("utf-8")
                sock.sendall(raw + b"\n")
                parcalar = []
                while True:
                    veri = sock.recv(4096)
                    if not veri:
                        break
                    parcalar.append(veri)
                    if b"\n" in veri:
                        break
                if not parcalar:
                    return None
                metin = b"".join(parcalar).decode("utf-8").split("\n", 1)[0]
                return json.loads(metin)
        except Exception:
            return None


class MaskeninArdindaOyunu:
    def __init__(self, online: OdaTabanliOnlineIstemci | None = None) -> None:
        self.oyun_adi = "Maskenin Ardında"
        self.karakter_listesi = ["AdminCevdet", "KuscuCharlie", "Kerem"]
        self.karakter_index = 0
        self.secili_karakter = self.karakter_listesi[self.karakter_index]

        self.yay_aktif = True
        self.ok_sayisi = 15
        self.yay_menzili = 25.0

        self.serit_x = [-3.6, -1.8, 0.0, 1.8, 3.6]
        self.sinir_x = (-25.0, 25.0)
        self.sinir_z = (-30.0, 200.0)

        self.oyuncu_pos = [0.0, 0.0, 0.0]
        self.havada = False
        self.sandy_pos = [0.0, 0.0, -10.0]
        self.sandy_hizi = 3.6
        self.yakalama_mesafesi = 1.45

        self.kontrol_noktasi = 0
        self.toplam_kontrol = 5
        self.hareketsizlik_adimi = 0
        self.uzun_bekleme_esigi = 5
        self.engellenen_kelimeler = ["aptal", "salak", "gerizekali"]
        self.son_mesaj = ""
        self.online = online
        self.rehberler = [
            "Bolge_1: İleri ilerle, yayını hazır tut ve Sandy ile mesafeyi koru.",
            "Bolge_2: Şerit değiştir, kontrol noktalarını geç ve gerekirse yay kullan.",
            "Bolge_3: Sandy hızlanıyor; mesafeyi açmaya dikkat et.",
        ]

    def durum_ozeti(self) -> dict:
        return {
            "karakter": self.secili_karakter,
            "pos": self.oyuncu_pos,
            "sandy_pos": self.sandy_pos,
            "sandy_hizi": self.sandy_hizi,
            "kontrol": self.kontrol_noktasi,
            "ok_sayisi": self.ok_sayisi,
            "son_mesaj": self.son_mesaj,
        }

    def _senkronize_et(self) -> None:
        if self.online and self.online.aktif_oda:
            self.online.durum_gonder(self.durum_ozeti())

    def karakter_degistir(self) -> str:
        self.karakter_index = (self.karakter_index + 1) % len(self.karakter_listesi)
        self.secili_karakter = self.karakter_listesi[self.karakter_index]
        self._senkronize_et()
        return f"Aktif karakter: {self.secili_karakter}"

    def zipla(self) -> str:
        if not self.havada:
            self.havada = True
            self.oyuncu_pos[1] = 1.5
            self._senkronize_et()
            return f"{self.secili_karakter} zıpladı."
        return f"{self.secili_karakter} zaten havada."

    def yay_atisi_yap(self) -> str:
        if not self.yay_aktif:
            return "Yay şu an pasif."
        if self.ok_sayisi <= 0:
            return "Ok kalmadı! Yeni ok toplamak için ilerle."

        self.ok_sayisi -= 1
        mesafe = abs(self.oyuncu_pos[2] - self.sandy_pos[2])
        if mesafe <= self.yay_menzili:
            self.sandy_pos[2] = max(self.sinir_z[0], self.sandy_pos[2] - 4.5)
            self._senkronize_et()
            return (
                f"{self.secili_karakter} yayla isabetli atış yaptı! Sandy 4.5 birim geri itildi. "
                f"Kalan ok: {self.ok_sayisi}"
            )

        self._senkronize_et()
        return (
            f"{self.secili_karakter} yayla ok fırlattı (menzil dışı: {mesafe:.1f} / {self.yay_menzili:.1f}). "
            f"Kalan ok: {self.ok_sayisi}"
        )

    def mesaj_gonder(self, ham_mesaj: str) -> str:
        temiz = ham_mesaj
        for kelime in self.engellenen_kelimeler:
            temiz = temiz.replace(kelime, "***").replace(kelime.capitalize(), "***")
        self.son_mesaj = temiz
        self._senkronize_et()
        return f"[Mesaj]: {temiz}"

    def stres_testi(self, dongu: int = 20000, nesne: int = 100) -> str:
        toplam = 0.0
        for i in range(dongu):
            toplam += math.sin(i * 0.01) * math.cos(i * 0.01)
        return f"Stres testi bitti (nesne={nesne}, özet={toplam:.2f})."

    def adim_ilerlet(self) -> str:
        onceki_z = self.oyuncu_pos[2]
        self.havada = False
        self.oyuncu_pos[1] = 0.0

        serit_secimi = random.choice(self.serit_x)
        self.oyuncu_pos[0] = max(self.sinir_x[0], min(self.sinir_x[1], serit_secimi))
        self.oyuncu_pos[2] = min(self.sinir_z[1], self.oyuncu_pos[2] + 4.0)

        if abs(self.oyuncu_pos[2] - onceki_z) < 0.05:
            self.hareketsizlik_adimi += 1
        else:
            self.hareketsizlik_adimi = 0

        rehber_notu = ""
        if self.hareketsizlik_adimi >= self.uzun_bekleme_esigi:
            self.hareketsizlik_adimi = 0
            idx = min(self.kontrol_noktasi, len(self.rehberler) - 1)
            rehber_notu = f" | [Rehber]: {self.rehberler[idx]}"

        if self.kontrol_noktasi < self.toplam_kontrol and self.oyuncu_pos[2] >= (self.kontrol_noktasi + 1) * 20:
            self.kontrol_noktasi += 1
            self.sandy_hizi += 0.25
            self.ok_sayisi += 3

        if self.sandy_pos[2] < self.oyuncu_pos[2]:
            self.sandy_pos[2] = min(self.oyuncu_pos[2], self.sandy_pos[2] + self.sandy_hizi * 0.5)

        mesafe = abs(self.oyuncu_pos[2] - self.sandy_pos[2])
        if mesafe <= self.yakalama_mesafesi:
            self.sandy_pos[2] = max(self.sinir_z[0], self.oyuncu_pos[2] - 6.0)
            self._senkronize_et()
            return (
                f"Sandy yakaladı! ... -> Yakalandığın yerde gözlerini açtın. "
                f"Konum Z={self.oyuncu_pos[2]:.1f}, Kontrol={self.kontrol_noktasi}/{self.toplam_kontrol}"
            )

        self._senkronize_et()
        return (
            f"[{self.oyun_adi}] Karakter={self.secili_karakter} | "
            f"Konum=({self.oyuncu_pos[0]:.1f}, {self.oyuncu_pos[2]:.1f}) | "
            f"Ok={self.ok_sayisi} | SandyMesafe={mesafe:.1f} | "
            f"Kontrol={self.kontrol_noktasi}/{self.toplam_kontrol} | SandyHız={self.sandy_hizi:.1f}{rehber_notu}"
        )


def oyun_modu(oyun: MaskeninArdindaOyunu) -> str:
    oda_bilgi = f" | Oda: {oyun.online.aktif_oda}" if (oyun.online and oyun.online.aktif_oda) else " | Yerel Mod"
    print(f"\n=== {oyun.oyun_adi}{oda_bilgi} ===")
    print("Komutlar: adim, karakter, zipla, yay, oda <KOD>, ses <metin>, mesaj <metin>, stres, cikis")
    while True:
        girdi = input("Oyun > ").strip()
        low = girdi.lower()
        if low in ("cikis", "çıkış", "q", "exit"):
            return "Maskenin Ardında oyunundan çıkıldı, Karen AI'a dönüldü."
        if low in ("adim", "adım", ""):
            print(oyun.adim_ilerlet())
        elif low in ("karakter", "degistir", "değiştir"):
            print(oyun.karakter_degistir())
        elif low in ("zipla", "zıpla"):
            print(oyun.zipla())
        elif low in ("yay", "atis", "atış", "ok"):
            print(oyun.yay_atisi_yap())
        elif low.startswith("oda "):
            if not oyun.online:
                oyun.online = OdaTabanliOnlineIstemci()
            kod = girdi[4:].strip()
            yanit = oyun.online.odaya_gir(kod, oyun.secili_karakter)
            if yanit is not None:
                print(f"'{kod.upper()}' odasına bağlanıldı.")
            else:
                print(f"'{kod.upper()}' oda kodu seçildi; sunucu bağlantısı bekleniyor (yerel senkron hazır).")
        elif low.startswith("ses "):
            if not oyun.online or not oyun.online.aktif_oda:
                print("Önce 'oda <KOD>' ile bir odaya gir.")
            else:
                ses_veri = girdi[4:].strip().encode("utf-8")
                sonuc = oyun.online.ses_paketi_gonder(ses_veri, format_adi="sim_pcm")
                print("Ses paketi odaya gönderildi." if sonuc is not None else "Ses paketi kuyruklandı (sunucu yanıt vermedi).")
        elif low.startswith("mesaj "):
            print(oyun.mesaj_gonder(girdi[6:].strip()))
        elif low == "stres":
            print(oyun.stres_testi())
        else:
            print("Geçerli komutlar: adim, karakter, zipla, yay, oda <KOD>, ses <metin>, mesaj <metin>, stres, cikis")


def run_command(cfg: dict, oyun: MaskeninArdindaOyunu, user_text: str) -> str | None:
    low = user_text.lower().strip()

    if "maskenin ardında" in low or "maske oyunu" in low or low in ("oyun aç", "oyun", "/oyun"):
        return oyun_modu(oyun)

    if "whatsapp" in low and ("gir" in low or "aç" in low):
        if not request_permission(cfg, "apps", "Uygulamaları açmak için"):
            return "Uygulama izni verilmedi."
        return "WhatsApp açılıyor..."

    if any(k in low for k in ("çal", "oynat", "şarkı aç")) or low.endswith(" aç"):
        if not request_permission(cfg, "media", "Müzik ve medya oynatıcıyı kontrol etmek için"):
            return "Medya izni verilmedi."
        song = extract_song_name(user_text)
        return f"Şarkı oynatılıyor: '{song or 'varsayılan liste'}'"

    if "kulaklığ" in low or "kulaklik" in low:
        if not request_permission(cfg, "bluetooth", "Bluetooth kulaklığa bağlanmak için"):
            return "Bluetooth izni verilmedi."
        return "Kulaklığa bağlanılıyor..."

    if "ses aç" in low or "sesi aç" in low:
        if not request_permission(cfg, "volume", "Ses seviyesini artırmak için"):
            return "Ses izni verilmedi."
        return "Ses seviyesi artırıldı (+10%)."

    if "ses kıs" in low or "sesi kıs" in low:
        if not request_permission(cfg, "volume", "Ses seviyesini azaltmak için"):
            return "Ses izni verilmedi."
        return "Ses seviyesi azaltıldı (-10%)."

    if low.startswith("not al ") or low.startswith("not: "):
        note = user_text.split(" ", 2)[-1].strip()
        cfg["notes"].append({"text": note, "time": datetime.now().strftime("%H:%M")})
        save_config(cfg)
        return f"Not kaydedildi: {note}"

    return None


def generate_reply(cfg: dict, prompt: str) -> str:
    mode = cfg["mode"]
    style = MODES.get(mode, MODES["hizli"])
    api_key = os.getenv("GEMINI_API_KEY")

    if cfg["use_api"] and api_key:
        return f"[{cfg['assistant_name']} | {mode.upper()} | API] {style} -> Yanıt: {prompt}"

    return f"[{cfg['assistant_name']} | {mode.upper()} | Yerel] ({style}) '{prompt}' işlendi."


def wake_word_loop(cfg: dict, oyun: MaskeninArdindaOyunu) -> None:
    if not request_permission(cfg, "microphone", "'Hey Karen' ile arka planda dinlemek için"):
        print("Mikrofon izni verilmedi.")
        return
    print("Arka plan dinleme aktif. Tetiklemek için 'hey karen' yaz (çıkmak için 'kapat'):")
    while True:
        heard = input("(Mikrofon) > ").strip()
        if heard.lower() == "kapat":
            break
        if "hey karen" in heard.lower():
            cmd = input("Karen dinliyor, komutun ne? > ").strip()
            out = run_command(cfg, oyun, cmd) or generate_reply(cfg, cmd)
            record_speaker(cfg, cfg["creator"], cmd)
            print(out)


def main() -> None:
    cfg = load_config()
    online = OdaTabanliOnlineIstemci()
    oyun = MaskeninArdindaOyunu(online=online)
    print(f"=== {cfg['assistant_name']} (Yapımcı: {cfg['creator']}) ===")

    while True:
        print(f"\nAktif Mod: {cfg['mode']} | Komutlar: /mod, /ayar, /son, /dinle, /oyun, /cikis")
        user_input = input("Sen > ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("/cikis", "çıkış", "exit"):
            break
        if user_input.lower().startswith("/mod "):
            new_mode = user_input.split(" ", 1)[1].strip().lower()
            if new_mode in MODES:
                cfg["mode"] = new_mode
                save_config(cfg)
                print(f"Mod '{new_mode}' olarak değiştirildi.")
            else:
                print("Geçerli modlar:", ", ".join(MODES.keys()))
            continue
        if user_input.lower() == "/ayar":
            print(json.dumps(cfg, ensure_ascii=False, indent=2))
            continue
        if user_input.lower() == "/son":
            for s in cfg["recent_speakers"]:
                print(f"- {s['name']} ({s['time']}): {s['last_message']}")
            continue
        if user_input.lower() == "/dinle":
            wake_word_loop(cfg, oyun)
            continue

        record_speaker(cfg, cfg["creator"], user_input)
        result = run_command(cfg, oyun, user_input) or generate_reply(cfg, user_input)
        print(result)


if __name__ == "__main__":
    main()
