import threading
import queue
import argparse
from node import TokenRingNode
from message_struct import Message


def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument("node_name", type=str)
    parser.add_argument("next_node_name", type=str)
    parser.add_argument(
        "--token",
        action="store_true"
    )
    parser.add_argument(
        "--cli",
        action="store_true"
    )
    parser.add_argument(
        "--message",
        action="append"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Walidacja nazw zarezerwowanych dla komunikatów sterujących
    RESERVED_NAME = "CTRL"
    if args.node_name == RESERVED_NAME:
        raise SystemExit("Błąd: nazwa węzła 'CTRL' jest zarezerwowana dla komunikatów sterujących. Nice try :)")
    if args.next_node_name == RESERVED_NAME:
        raise SystemExit("Błąd: następnik nie może mieć nazwy 'CTRL' (nazwa zarezerwowana). Nice try :)")

    data_que = queue.Queue()
    stop_signal = threading.Event()
    if args.message:
        for msg in args.message:
            receiver, data = msg.split(" ", 1)
            if receiver == "CTRL":
                raise SystemExit("Błąd: odbiorca 'CTRL' jest zarezerwowany (komunikaty sterujące). Nice try :)")
            data_que.put(Message(args.node_name, receiver, 0, data))
    initial_token = None
    if args.token:
        initial_token = Message()
    node = TokenRingNode(
        name=args.node_name,
        next_name=args.next_node_name,
        data_que=data_que,
        stop_signal=stop_signal,
        tkn=initial_token,
        logging=not args.cli
    )
    node.start()

    try:
        if args.cli:
            print("Wpisz 'exit' aby wyjść")
            while True:
                receiver = input("Odbiorca: ")
                if receiver.lower() == "exit":
                    break
                if receiver == "CTRL":
                    print("Błąd: odbiorca 'CTRL' jest zarezerwowany (komunikaty sterujące). Nice try :)")
                    continue
                data = input("Tresc: ")
                data_que.put(Message(args.node_name, receiver, 0, data))
        else:
            input("Naciśnij Enter aby zatrzymac\n")
    except KeyboardInterrupt:
        pass
    stop_signal.set()
    print("Oczekiwanie na odłączenie węzła")
    node.join()

if __name__ == "__main__":
    main()
