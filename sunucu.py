import json
import socket
import threading

HOST = "0.0.0.0"
PORT = 5050

# oda_kodu -> soket listesi
odalar: dict[str, list[socket.socket]] = {}
kilit = threading.Lock()


def odaya_yayinla(oda_kodu: str, veri_satiri: bytes, gonderen: socket.socket) -> None:
    with kilit:
        istemciler = list(odalar.get(oda_kodu, []))
    for istemci in istemciler:
        if istemci is gonderen:
            continue
        try:
            istemci.sendall(veri_satiri)
        except Exception:
            istemci_cikar(oda_kodu, istemci)


def istemci_cikar(oda_kodu: str | None, istemci: socket.socket) -> None:
    with kilit:
        if oda_kodu and oda_kodu in odalar:
            if istemci in odalar[oda_kodu]:
                odalar[oda_kodu].remove(istemci)
            if not odalar[oda_kodu]:
                del odalar[oda_kodu]
    try:
        istemci.close()
    except Exception:
        pass


def istemci_isle(conn: socket.socket, addr: tuple[str, int]) -> None:
    aktif_oda: str | None = None
    tampon = b""
    try:
        while True:
            parca = conn.recv(4096)
            if not parca:
                break
            tampon += parca
            while b"\n" in tampon:
                satir, tampon = tampon.split(b"\n", 1)
                if not satir.strip():
                    continue
                try:
                    paket = json.loads(satir.decode("utf-8"))
                except Exception:
                    continue

                oda_kodu = str(paket.get("room_code", "")).strip().upper()
                if oda_kodu:
                    if aktif_oda and aktif_oda != oda_kodu:
                        istemci_cikar(aktif_oda, conn)
                    aktif_oda = oda_kodu
                    with kilit:
                        odalar.setdefault(aktif_oda, [])
                        if conn not in odalar[aktif_oda]:
                            odalar[aktif_oda].append(conn)

                    cevap = {
                        "type": "ack",
                        "room_code": aktif_oda,
                        "received_type": paket.get("type", "unknown"),
                    }
                    conn.sendall((json.dumps(cevap, ensure_ascii=False) + "\n").encode("utf-8"))
                    odaya_yayinla(aktif_oda, satir + b"\n", conn)
    finally:
        istemci_cikar(aktif_oda, conn)


def baslat() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sunucu:
        sunucu.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sunucu.bind((HOST, PORT))
        sunucu.listen()
        print(f"Test sunucusu {HOST}:{PORT} üzerinde dinleniyor...")
        while True:
            conn, addr = sunucu.accept()
            threading.Thread(target=istemci_isle, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    baslat()
