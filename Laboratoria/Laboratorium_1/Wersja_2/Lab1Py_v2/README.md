
# PSI – Zadanie 1.1 – UDP klient/serwer w Pythonie + Docker

Ta część projektu realizuje zadanie 1.1 z laboratoriów PSI w **Pythonie**:

- implementacja **serwera UDP** w Pythonie (`server_python.py`),
- implementacja **klienta UDP** w Pythonie (`client_python.py`),
- uruchamianie klienta i serwera w **oddzielnych kontenerach Dockera**,
- komunikacja odbywa się w prekonfigurowanej sieci Dockera zespołu **z17_network**.

Format datagramu (taki sam jak w wersji C):

- 2 bajty (w kolejności sieciowej, `htons` / `struct.pack("!H", ...)`) – **długość całego datagramu UDP** (łącznie z tymi 2 bajtami),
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
- wysyła kolejne datagramy o rosnących rozmiarach payloadu (np. 1, 100, 200, 1000, 2000, 4000, 8000, 12000, 65505, 65506, ...),
- odbiera odpowiedzi serwera i wypisuje je na standardowe wyjście.


## Struktura katalogów

Przykładowa struktura katalogów dla części Pythonowej:

```
Projekt/
├── PyServer/
│   ├── server_python.py
│   └── dockerfile
└── PyClient/
    ├── client_python.py
    └── dockerfile
```

Pliki `dockerfile` znajdują się **w katalogach `PyServer/` i `PyClient/`**, obok odpowiednich plików źródłowych.


## Dockerfile – serwer Python

Plik: `PyServer/dockerfile`

```dockerfile
FROM python:3

COPY . /ServerPy
WORKDIR /ServerPy

ENTRYPOINT ["python3", "-u", "server_python.py"]
```


## Dockerfile – klient Python

Plik: `PyClient/dockerfile`

```dockerfile
FROM python:3

COPY . /ClientPy
WORKDIR /ClientPy

ENTRYPOINT ["python3", "-u", "client_python.py"]
```


## Budowanie obrazów Dockera

> Uwaga: wszystkie polecenia `docker` wykonujemy **na serwerze bigubu**, będąc w odpowiednich katalogach.
> Obowiązuje prefiks zespołu `z17_` oraz sieć `z17_network` (zgodnie z instrukcjami laboratoriów).

### 1. Budowa obrazu serwera Python

W katalogu `PyServer/`:

```bash
cd PyServer
docker build -t z17_py_udp_server .
```

- `-t z17_py_udp_server` – tag obrazu (musi mieć prefiks `z17_`).


### 2. Budowa obrazu klienta Python

W katalogu `PyClient/`:

```bash
cd PyClient
docker build -t z17_py_udp_client .
```


## Uruchamianie kontenerów

Zakładamy, że:

- sieć `z17_network` już istnieje (nie wolno tworzyć własnej sieci),
- serwer będzie nasłuchiwał na porcie `9000`,
- dla serwera nadamy alias sieciowy `z17_py_server`, którego użyje klient jako nazwy hosta.

### 1. Uruchomienie serwera UDP w Pythonie

W katalogu głównym projektu (lub dowolnym, komenda działa globalnie):

```bash
docker run -it   --network z17_network   --network-alias z17_py_server   --name z17_py_server   z17_py_udp_server 9000
```

Wyjaśnienie parametrów:

- `--network z17_network` – podłączenie do właściwej sieci zespołu,
- `--network-alias z17_py_server` – nazwa hosta widziana w sieci dockerowej (klient używa jej zamiast IP),
- `--name z17_py_server` – nazwa kontenera (musi zaczynać się od `z17_`),
- `z17_py_udp_server 9000` – obraz + argument przekazywany do programu (`argv[1] = "9000"` – port).


### 2. Uruchomienie klienta UDP w Pythonie

Klienta uruchamiamy **po starcie serwera**:

```bash
docker run -it   --network z17_network   --name z17_py_client   z17_py_udp_client  z17_py_server 9000
```

Wyjaśnienie parametrów:

- `--network z17_network` – ta sama sieć, co serwer,
- `--name z17_py_client` – nazwa kontenera z prefiksem `z17_`,
- `z17_py_udp_client z17_py_server 9000` – obraz + argumenty przekazywane do `main()` klienta:
  - `argv[1] = "z17_py_server"` – nazwa serwera (alias z `--network-alias`),
  - `argv[2] = "9000"` – port serwera.

Klient wysyła serię datagramów o rosnących rozmiarach, odbiera odpowiedzi i wypisuje je na standardowe wyjście.

### 3. Sprzątanie po sobie

```bash
docker stop z17_py_client
docker stop z17_py_server
```

```bash
docker rm z17_py_client
docker rm z17_py_server
```

## Maksymalny rozmiar datagramu UDP (Python)

Analogicznie jak w wersji C. Dokładne wytłumaczenie zagadnienia w pliku README.md objaśniającym programy w C.
