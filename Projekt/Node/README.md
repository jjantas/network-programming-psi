# Przed uruchomieniem programu należy zapoznać się z instrukcją

Program nie ma opcji ustawienia portu i korzysta z nazw domenowych więc trzeba uruchamiać w dockerze 1 węzeł = 1 kontener.

Nazwy węzłów muszą być zgodne z aliasami kontenerów.

Należy najpierw uruchomić wszystkie kontenery, a dopiero poźniej uruchomić program python, aby unikność błędu mapowania nazw domenowych na adres logiczny

## Uruchomienie jednego węzła

- Utworzenie kontenera: docker run -it --name z17_token_ring_a --network z17_network --network-alias a z17_token_ring
- W cmd-line dockerowy: python3 main.py <nazwa_węzła> <nazwa_następnego_węzła> [opcje]

## Opcje programu main

- --token - Program zaczyna z pustym tokenem
- --cli - Umożliwia dodawanie nowych wiadomości poprzez Cmd-line w trakcie działania, nie wyświetla komunikatów o działaniu programu
- --message - dodaje wiadomość do kolejki, można stosowac wielokrotnie. Format "<Odbiorca> <Treść>"

python3 main.py a b [opcje] --message "b Hellow b" --message "c Hi c"

