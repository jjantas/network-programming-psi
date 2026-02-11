import struct


HEADER_SIZE = 11
TOKEN_SIZE = 512
DATA_SIZE = TOKEN_SIZE - HEADER_SIZE


class Message:
    def __init__(self, src="", dst="", seq_num=0, data=""):
        self.seq_num = seq_num
        self.src = src
        self.dst = dst
        self.data = data

    def serialize(self):
        header = struct.pack("!B4s4sH", self.seq_num,
                             self.src.encode("ascii"), self.dst.encode("ascii"), len(self.data))
        return header + self.data.encode("ascii")

    @classmethod
    def deserialize(cls, bytes):
        seq_num, src, dst, data_len = struct.unpack(
            "!B4s4sH", bytes[:HEADER_SIZE])
        data = bytes[HEADER_SIZE:HEADER_SIZE+data_len].decode("ascii")
        return cls(src.decode("ascii").rstrip("\x00"), dst.decode("ascii").rstrip("\x00"), seq_num, data)
