import importlib
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput


class KarenMaskeEkrani(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=12, spacing=10, **kwargs)

        self.baslik = Label(
            text="Karen AI & Maskenin Ardında",
            size_hint_y=None,
            height=44,
            bold=True,
        )
        self.add_widget(self.baslik)

        self.durum_etiketi = Label(
            text="Modül durumu kontrol ediliyor...",
            size_hint_y=None,
            height=36,
        )
        self.add_widget(self.durum_etiketi)

        self.girdi = TextInput(
            hint_text="Komut girin (ör. /oyun, oda kodu, mesaj)",
            multiline=False,
            size_hint_y=None,
            height=48,
        )
        self.girdi.bind(on_text_validate=self.komut_gonder)
        self.add_widget(self.girdi)

        buton_satiri = BoxLayout(size_hint_y=None, height=46, spacing=8)
        gonder_btn = Button(text="Gönder")
        gonder_btn.bind(on_press=self.komut_gonder)
        temizle_btn = Button(text="Temizle")
        temizle_btn.bind(on_press=self.ekrani_temizle)
        buton_satiri.add_widget(gonder_btn)
        buton_satiri.add_widget(temizle_btn)
        self.add_widget(buton_satiri)

        self.cikti_alani = Label(
            text="",
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        self.cikti_alani.bind(texture_size=self.cikti_boyut_guncelle)
        self.cikti_alani.bind(width=self.cikti_genislik_guncelle)

        kaydirma = ScrollView(size_hint=(1, 1))
        kaydirma.add_widget(self.cikti_alani)
        self.add_widget(kaydirma)

        self.modul = self.modulu_yukle()

    def modulu_yukle(self):
        try:
            modul = importlib.import_module("karen_maske_kerem_yay")
            self.durum_etiketi.text = "karen_maske_kerem_yay yüklendi."
            return modul
        except Exception as hata:
            self.durum_etiketi.text = f"Modül uyarısı: {hata}"
            return None

    def cikti_genislik_guncelle(self, instance, value):
        instance.text_size = (value, None)

    def cikti_boyut_guncelle(self, instance, value):
        instance.height = value[1]

    def ekrani_temizle(self, _instance=None):
        self.cikti_alani.text = ""

    def komut_gonder(self, _instance=None):
        metin = self.girdi.text.strip()
        if not metin:
            return
        self.girdi.text = ""
        self.cikti_alani.text += f"\n> {metin}"

        if self.modul is None:
            self.cikti_alani.text += "\n[Uyarı] karen_maske_kerem_yay modülü bulunamadı."
            return

        # İsteğe bağlı olarak karen_maske_kerem_yay içine komut işleyen bir fonksiyon eklersen buradan çağırabilirsin
        for aday_fonksiyon in ("komut_isle", "yanit_uret", "islem_yap"):
            fn = getattr(self.modul, aday_fonksiyon, None)
            if callable(fn):
                try:
                    sonuc = fn(metin)
                    self.cikti_alani.text += f"\n{sonuc}"
                    return
                except Exception as hata:
                    self.cikti_alani.text += f"\n[Hata] {hata}"
                    return

        self.cikti_alani.text += (
            "\n[Bilgi] Komut alındı. Arayüze özel fonksiyon bağlamak için "
            "karen_maske_kerem_yay.py içine 'komut_isle(metin)' tanımlayabilirsin."
        )


class KarenMaskeApp(App):
    def build(self):
        return KarenMaskeEkrani()


if __name__ == "__main__":
    KarenMaskeApp().run()
