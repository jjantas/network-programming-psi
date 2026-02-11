import socket
import time
import queue
from message_struct import Message, TOKEN_SIZE
import threading


TIMEOUT_SEC = 3.0
DELAY_SEC = 3


class TokenRingNode(threading.Thread):
    def __init__(self, name, next_name, data_que, stop_signal, tkn=None, logging=True):
        super().__init__()
        self.name = name
        self.data_que = data_que
        self.next_name = next_name
        self.stop_signal = stop_signal
        self.tkn = tkn
        self.port = 5555
        self.curr_seq = 0
        self.expected_seq = 0
        self.logging = logging
        self.socket = None
        self.leave_ack = False
        self.new_next_name = None
        self.new_next_seq = None

    def print_log(self, text):
        if self.logging:
            print(text)

    def run(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.socket.bind(("0.0.0.0", self.port))
            while not self.leave_ack:
                if self.tkn is not None:
                    # Check if there is only one node in the ring
                    if self.name == self.next_name:
                        self.print_log("Został tylko 1 węzeł w pierścieniu")
                        return
                    self.process_token()
                    self.pass_token()
                else:
                    self.await_token()
        finally:
            if self.socket is not None:
                self.socket.close()

    def await_token(self):
        self.print_log("\nOczekuje na dane")
        self.socket.settimeout(None)
        token_data, src_addr = self.socket.recvfrom(TOKEN_SIZE)
        token = Message.deserialize(token_data)
        if token.seq_num == self.expected_seq:
            self.tkn = token
            self.expected_seq = 1 - self.expected_seq
        ack_message = Message(self.name, "", token.seq_num)
        self.socket.sendto(ack_message.serialize(), src_addr)

    def process_token(self):
        if len(self.tkn.data) > 0:
            self.print_log(
                f"Otrzymano token, Nadawca: {self.tkn.src} Odbiorca: {self.tkn.dst}")
            if self.tkn.dst == self.name:
                self.print_log(
                    f"Treść wiadomości: {self.tkn.data}")
                self.tkn = self.create_packet()
            elif self.tkn.src == self.name:
                self.print_log("Nie znaleziono odbiorcy")
                self.tkn = self.create_packet()
            elif self.tkn.dst == "CTRL":
                ctrl_type, *ctrl_args = self.tkn.data.split()
                self.print_log(
                    f"Otrzymano komunikat sterujący: {self.tkn.data}")
                if ctrl_type == "LEAVE_REQ":
                    if ctrl_args[0] == self.next_name:
                        self.new_next_name = ctrl_args[1]
                        self.new_next_seq = int(ctrl_args[2])
                        self.tkn = Message(self.name, "CTRL", self.curr_seq,
                                           f"LEAVE_ACK {self.next_name} {self.name} {ctrl_args[2]}")
                        self.print_log(
                            "Przygotowano komunikat LEAVE_ACK")
                elif ctrl_type == "LEAVE_ACK":
                    if ctrl_args[0] == self.name:
                        self.print_log(
                            "Opuszczanie pierścienia")
                        self.leave_ack = True
                        self.tkn = Message(
                            self.name, self.next_name, self.curr_seq, "")
        else:
            self.print_log("Otrzymano pusty token")
            self.tkn = self.create_packet()
        time.sleep(DELAY_SEC)

    def pass_token(self):
        self.socket.settimeout(TIMEOUT_SEC)
        packet_acknowledged = False
        self.tkn.seq_num = self.curr_seq
        self.print_log("Wysyłanie pakietu")
        while not packet_acknowledged:
            try:
                self.socket.sendto(self.tkn.serialize(),
                                   (self.next_name, self.port))
                ack_data, src_addr = self.socket.recvfrom(
                    TOKEN_SIZE)
                ack_message = Message.deserialize(ack_data)
                if ack_message.seq_num == self.curr_seq:
                    self.print_log(
                        "Potwierdzono odebranie pakietu")
                    packet_acknowledged = True
                else:
                    self.print_log(
                        f"Niepoprawny numer potwierdzenia {ack_message.seq_num}, spodziewane {self.curr_seq}")
            except socket.timeout:
                self.print_log(
                    f"Nie otrzymano potwierdzenia otrzymania pakietu, ponowne wysyłanie pakietu")
        self.curr_seq = 1 - self.curr_seq
        self.tkn = None
        if self.new_next_name is not None:
            self.next_name = self.new_next_name
            self.curr_seq = self.new_next_seq
            self.new_next_name = None

    def create_packet(self):
        if self.stop_signal.is_set():
            self.print_log("Wysyłanie komunikatu o opuszczeniu pierścienia")
            return Message(self.name, "CTRL", self.curr_seq, f"LEAVE_REQ {self.name} {self.next_name} {self.curr_seq}")
        else:
            try:
                return self.data_que.get(block=False)
            except queue.Empty:
                return Message(self.name, self.next_name, self.curr_seq, "")
