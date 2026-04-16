# models/message_passing.py
import queue
import time


class MessagePassingModel:

    def __init__(self):
        self.inbox = {}
        self.log = []
        self.stats = {"total_kirim": 0, "total_terima": 0, "node_aktif": 0}

    def tambah_node(self, node_id):
        if node_id not in self.inbox:
            self.inbox[node_id] = queue.Queue()
            self.stats["node_aktif"] = len(self.inbox)
            self.log.append(f"[{self._jam()}]  Node '{node_id}' terdaftar, inbox siap")

    def kirim_pesan(self, dari, ke, pesan):
        if ke not in self.inbox:
            return False
        self.stats["total_kirim"] += 1
        self.inbox[ke].put((dari, pesan))
        self.log.append(f"[{self._jam()}]  {dari} --> {ke} (masuk inbox) : \"{pesan}\"")
        return True

    def baca_pesan(self, node_id):
        if node_id not in self.inbox:
            return []
        hasil = []
        q = self.inbox[node_id]
        while not q.empty():
            pengirim, isi = q.get()
            self.stats["total_terima"] += 1
            hasil.append((pengirim, isi))
        return hasil

    def cek_inbox(self, node_id):
        if node_id not in self.inbox:
            return 0
        return self.inbox[node_id].qsize()

    def _jam(self):
        return time.strftime("%H:%M:%S")