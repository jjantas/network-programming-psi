
# PSI – Zadanie 1.1 – UDP klient/serwer + Docker

Projekt realizuje zadanie 1.1 z laboratoriów PSI:

- implementacja **serwera UDP** w C (`udp_server.c`),
- implementacja **klienta UDP** w C (`udp_client.c`),
- uruchamianie klienta i serwera w **oddzielnych kontenerach Dockera**,
- komunikacja odbywa się w prekonfigurowanej sieci Dockera zespołu **z17_network**.

Format datagramu:

- 2 bajty (w kolejności sieciowej, `htons`) – **długość całego datagramu UDP** (łącznie z tymi 2 bajtami),
- reszta – payload: kolejne litery `A–Z` cyklicznie (`A B C ... Z A B C ...`).

Serwer:
- odbiera datagramy,
- sprawdza spójność:
  - czy długość w nagłówku zgadza się z faktycznie odebraną długością,
  - czy payload ma poprawny wzorzec A–Z,
- odsyła odpowiedź:
  - datagram z takim samym formatem (2 bajty długości + tekst),
  - tekst: `OK`, `ERR_LEN`, `ERR_CONTENT`.

Klient:
- wysyła kolejne datagramy o rosnących rozmiarach payloadu,
- odbiera odpowiedzi serwera i wypisuje je na standardowe wyjście.


## Struktura katalogów

Przyjmujemy następującą strukturę katalogów:

```
Projekt/
├── Server/
│   ├── udp_server.c
│   └── dockerfile
└── Client/
    ├── udp_client.c
    └── dockerfile
```

Pliki `dockerfile` znajdują się **w katalogach `Server/` i `Client/`**, obok odpowiednich plików źródłowych.


## Dockerfile – Server

Plik: `Server/dockerfile`

```dockerfile
FROM gcc:4.9

COPY . /Server
WORKDIR /Server/

RUN gcc -std=gnu99 -Wall -Wextra -O2 -o udp_server udp_server.c

ENTRYPOINT ["./udp_server"]
```


## Dockerfile – Client

Plik: `Client/dockerfile`

```dockerfile
FROM gcc:4.9

COPY . /Client
WORKDIR /Client/

RUN gcc -std=gnu99 -Wall -Wextra -O2 -o udp_client udp_client.c

ENTRYPOINT ["./udp_client"]
```


## Budowanie obrazów Dockera

> Uwaga: wszystkie polecenia `docker` wykonujemy **na serwerze bigubu**, będąc w odpowiednich katalogach.
> Obowiązuje prefiks zespołu `z17_` oraz sieć `z17_network` (zgodnie z instrukcjami laboratoriów).

### 1. Budowa obrazu serwera

W katalogu `Server/`:

```bash
cd Server
docker build -t z17_udp_server .
```

- `-t z17_udp_server` – tag obrazu (musi mieć prefiks `z17_`).


### 2. Budowa obrazu klienta

W katalogu `Client/`:

```bash
cd Client
docker build -t z17_udp_client .
```


## Uruchamianie kontenerów

Zakładamy, że:

- sieć `z17_network` już istnieje (nie wolno tworzyć własnej sieci),
- serwer będzie nasłuchiwał na porcie `9000`,
- dla serwera nadamy alias sieciowy `z17_server`, którego użyje klient jako nazwy hosta.
- oba kontenery najlepiej uruchomić w **ODDZIELNYCH** terminalach, aby widzieć co oba "printują"

### 1. Uruchomienie serwera UDP

W katalogu głównym projektu (lub gdziekolwiek, to nie ma znaczenia):

```bash
docker run -it   --network z17_network   --network-alias z17_server   --name z17_server   z17_udp_server 9000
```

Wyjaśnienie parametrów:

- `--network z17_network` – podłączenie do właściwej sieci zespołu,
- `--network-alias z17_server` – nazwa hosta widziana w sieci dockerowej (klient używa jej zamiast IP),
- `--name z17_server` – nazwa kontenera (musi zaczynać się od `z17_`),
- `z17_udp_server 9000` – obraz + argument przekazywany do programu (`argv[1] = "9000"` – port).


### 2. Uruchomienie klienta UDP

Klient uruchamiamy **po starcie serwera**:

```bash
docker run -it   --network z17_network   --name z17_client   z17_udp_client  z17_server 9000
```

Wyjaśnienie parametrów:

- `--network z17_network` – ta sama sieć, co serwer,
- `--name z17_client` – nazwa kontenera z prefiksem `z17_`,
- `z17_udp_client z17_server 9000` – obraz + argumenty przekazywane do `main()` klienta:
  - `argv[1] = "z17_server"` – nazwa serwera (alias z `--network-alias`),
  - `argv[2] = "9000"` – port serwera.

Klient wysyła serię datagramów o rosnących rozmiarach, odbiera odpowiedzi i wypisuje je na standardowe wyjście.

### 3. Posprzątanie po sobie

```bash
docker stop z17_client
docker stop z17_server
```

```bash
docker rm z17_client
docker rm z17_server
```

Usuwać obrazu nie trzeba, bo nawet gdy będziemy tworzyć nowy pod tą samą nazwą to docker nadpisze tag nową wersją.

## Maksymalny rozmiar datagramu UDP

W eksperymentach:

- **największy datagram, który przechodził**, miał całkowity rozmiar:
  - `65507` bajtów (w tym 2 pierwsze bajty nagłówka z długością),
- dla datagramu o rozmiarze:
  - `65508` bajtów – wysłanie kończyło się błędem (`sendto()` zwracało -1).

### Skąd bierze się 65507?

Limit wielkości datagramu UDP wynika z ograniczeń protokołu IP:

- całkowita długość datagramu IP (nagłówek IP + nagłówek UDP + dane) jest ograniczona do `65535` bajtów,
- nagłówek IPv4 ma typowo `20` bajtów,
- nagłówek UDP ma `8` bajtów,

więc maksymalna długość danych UDP (czyli argument `len` w `sendto()`):

```text
max_len = 65535 - 20 - 8 = 65507 bajtów
```

W naszym protokole:

- 2 pierwsze bajty wewnątrz datagramu to nagłówek z długością całego datagramu,
- reszta to payload (`A–Z`),
- czyli:

```text
total_len = 2 + payload_len
```

Żeby datagram przeszedł, musi być:

```text
total_len <= 65507
```

Stąd:

```text
payload_len <= 65505
total_len = 2 + 65505 = 65507   →  OK

payload_len = 65506
total_len   = 2 + 65506 = 65508 →  przekracza limit, sendto() zgłasza błąd
```

Właśnie dlatego datagram o całkowitej długości `65507` bajtów przechodził, a `65508` już nie.
