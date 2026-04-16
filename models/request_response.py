# models/request_response.py
# Model komunikasi Request-Response
# Cara kerja: client kirim request, lalu MENUNGGU sampai server balas
# Sifat: SINKRON - pengirim harus tunggu sebelum bisa lanjut
# Analogi dunia nyata: telepon ke bank, harus tunggu jawaban sebelum bisa lanjut

import time


class RequestResponseModel:

    def __init__(self):
        self.log = []
        self.stats = {
            "total_request": 0,
            "total_response": 0,
            "rata_latency": 0,
            "_latency_list": []
        }

    def kirim_request(self, client_id, pesan, delay=1.0):
        """
        Client mengirim request ke server dan menunggu respons.
        Proses ini blocking - client tidak bisa lanjut sebelum dapat balasan.
        """
        self.stats["total_request"] += 1
        mulai = time.time()
        self.log.append(
            f"[{self._jam()}]  CLIENT-{client_id} kirim request  :  \"{pesan}\""
        )

        # server "memproses" selama beberapa detik
        time.sleep(delay * 0.1)

        balasan = f"OK: {pesan[:30]}... diproses server"
        selesai = time.time()
        latency_ms = round((selesai - mulai) * 1000, 1)

        self.stats["total_response"] += 1
        self.stats["_latency_list"].append(latency_ms)
        rata = sum(self.stats["_latency_list"]) / len(self.stats["_latency_list"])
        self.stats["rata_latency"] = round(rata, 1)

        self.log.append(
            f"[{self._jam()}]  SERVER balas ke CLIENT-{client_id}  :  \"{balasan}\""
        )
        return balasan

    def _jam(self):
        return time.strftime("%H:%M:%S")