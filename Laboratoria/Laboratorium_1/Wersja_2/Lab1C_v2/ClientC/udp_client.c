/* (c) PSI – klient UDP do zadania 1.1 */

#include <arpa/inet.h>
#include <netdb.h>
#include <netinet/in.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#define BSIZE 65535

#define bailout(s) { perror(s); exit(1); }

static void Usage(const char *prog) {
    fprintf(stderr, "Usage: %s <server_addr> <port>\n", prog);
}

/* Wypelnia bufor cyklicznym ciagiem A-Z */
static void fill_pattern(char *buf, size_t len) {
    for (size_t i = 0; i < len; i++) {
        buf[i] = (char)('A' + (i % 26));
    }
}

int main(int argc, char *argv[]) {
    if (argc < 3) {
        Usage(argv[0]);
        return 1;
    }

    const char *server_host = argv[1];
    const char *server_port = argv[2];

    int sockfd;
    struct addrinfo hints;
    struct addrinfo *servinfo = NULL;

    memset(&hints, 0, sizeof(hints));
    hints.ai_family   = AF_INET;     /* IPv4 */
    hints.ai_socktype = SOCK_DGRAM;  /* UDP */

    if (getaddrinfo(server_host, server_port, &hints, &servinfo) != 0) {
        bailout("getaddrinfo");
    }

    /* Uzywamy pierwszego zwroconego adresu (powinien byc tylko 1 raczej) */
    if (servinfo == NULL) {
        fprintf(stderr, "getaddrinfo returned no results\n");
        exit(1);
    }

    sockfd = socket(servinfo->ai_family, servinfo->ai_socktype, servinfo->ai_protocol);
    if (sockfd == -1) {
        bailout("socket");
    }

    printf("UDP client will send to %s:%s\n", server_host, server_port);

    /* Przykladowe rozmiary PAYLOADU (bez 2 bajtow naglowka) */
    size_t payload_sizes[] = {1, 1000, 5000, 10000, 30000, 50000, 60000, 65502, 65503, 65504, 65505, 65506, 65507};
    size_t num_sizes = sizeof(payload_sizes) / sizeof(payload_sizes[0]);

    char buf[BSIZE];
    char resp_text[BSIZE];

    for (size_t i = 0; i < num_sizes; i++) {
        size_t payload_len = payload_sizes[i];
        size_t total_len = 2 + payload_len; /* 2 bajty naglowka + payload */

        if (total_len > BSIZE) {
            fprintf(stderr, "Skipping payload %zu: too large for buffer\n", payload_len);
            continue;
        }

        if (total_len > 0xFFFF) {
            fprintf(stderr, "Skipping payload %zu: total_len=%zu > 65535\n",
                    payload_len, total_len);
            continue;
        }

        /* Naglowek: dlugosc calego datagramu (razem z tymi 2 bajtami na poczatku) */
        uint16_t net_total_len = htons((uint16_t)total_len);
        memcpy(buf, &net_total_len, sizeof(net_total_len));

        /* Payload: cyklicznie A-Z */
        fill_pattern(buf + 2, payload_len);

        printf("\nSending datagram #%zu: payload_len=%zu, total_len=%zu\n",
               i + 1, payload_len, total_len);

        ssize_t nsent = sendto(sockfd, buf, total_len, 0,
                               servinfo->ai_addr, servinfo->ai_addrlen);
        if (nsent < 0) {
            perror("sendto");
            continue;
        }

        printf("Sent %zd bytes\n", nsent);

        /* Odbior odpowiedzi */
        struct sockaddr_in resp_addr;
        socklen_t resp_addr_len = sizeof(resp_addr);

        ssize_t nread = recvfrom(sockfd, buf, sizeof(buf), 0,
                                 (struct sockaddr *)&resp_addr, &resp_addr_len);
        if (nread < 0) {
            perror("recvfrom");
            continue;
        }

        if (nread < 2) {
            fprintf(stderr, "Response too short (%zd bytes)\n", nread);
            continue;
        }

        /* Odczyt naglowka odpowiedzi */
        uint16_t net_resp_total_len;
        memcpy(&net_resp_total_len, buf, sizeof(net_resp_total_len));
        uint16_t resp_total_len = ntohs(net_resp_total_len);

        printf("Response: nread=%zd, header_total_len=%u\n",
               nread, (unsigned)resp_total_len);

        if (resp_total_len < 2) {
            fprintf(stderr, "Response header < 2 bytes\n");
            continue;
        }

        size_t resp_payload_len = resp_total_len - 2;
        size_t actual_payload   = (size_t)nread - 2;

        if (resp_payload_len > actual_payload) {
            fprintf(stderr,
                    "Response length mismatch: header_payload=%zu, actual=%zu\n",
                    resp_payload_len, actual_payload);
            continue;
        }

        /* kopiujemy tekst odpowiedzi i dokladamy '\0' aby bylo to stringiem */
        memcpy(resp_text, buf + 2, resp_payload_len);
        resp_text[resp_payload_len] = '\0';

        printf("Server response: \"%s\"\n", resp_text);

        sleep(1); /* 1s - dla czytelnosci logow :)*/
    }

    freeaddrinfo(servinfo);
    close(sockfd);
    return 0;
}
