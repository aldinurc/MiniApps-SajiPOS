

def _crc16(data):
    crc = 0xFFFF
    for byte in data.encode("ascii"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def _tlv(tag, nilai):
    return f"{tag}{len(nilai):02d}{nilai}"


def buat_payload_qris(jumlah, id_pesanan, merchant="RESTO TERPADU", kota="SURABAYA"):
    badan = (_tlv("00", "01") + _tlv("01", "12")
             + _tlv("26", _tlv("00", "ID.CO.RESTO.WWW") + _tlv("01", "DEMO000001"))
             + _tlv("52", "5812") + _tlv("53", "360")
             + _tlv("54", str(int(jumlah)))
             + _tlv("58", "ID") + _tlv("59", merchant[:25]) + _tlv("60", kota[:15])
             + _tlv("62", _tlv("01", str(id_pesanan)[:25])) + "6304")
    return badan + _crc16(badan)


def verifikasi_payload(payload):
    return payload[-4:] == _crc16(payload[:-4])
