# models/publish_subscribe.py
import time


class PublishSubscribeModel:

    def __init__(self):
        self.topik = {}
        self.log = []
        self.stats = {
            "total_publish": 0,
            "total_terima": 0,
            "topik_aktif": 0
        }

    def daftar_subscriber(self, topik, subscriber_id):
        if topik not in self.topik:
            self.topik[topik] = []
        if subscriber_id not in self.topik[topik]:
            self.topik[topik].append(subscriber_id)
        self.stats["topik_aktif"] = len(self.topik)
        self.log.append(f"[{self._jam()}]  SUB-{subscriber_id} bergabung ke grup '{topik}'")

    def publish(self, publisher_id, topik, pesan):
        self.stats["total_publish"] += 1
        self.log.append(f"[{self._jam()}]  PUB-{publisher_id} kirim ke grup '{topik}'  :  \"{pesan}\"")
        daftar_penerima = self.topik.get(topik, [])
        if not daftar_penerima:
            self.log.append(f"[{self._jam()}]  Grup '{topik}' kosong, tidak ada yang menerima")
            return
        for sub in daftar_penerima:
            self.stats["total_terima"] += 1
            self.log.append(f"[{self._jam()}]  SUB-{sub} menerima dari grup '{topik}'  :  \"{pesan}\"")

    def _jam(self):
        return time.strftime("%H:%M:%S")