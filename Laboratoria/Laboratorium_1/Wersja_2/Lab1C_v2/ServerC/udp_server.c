/* PSI – serwer UDP do zadania 1.1 */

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
#define DEFAULT_PORT "9000"

#define bailout(s) { perror(s); exit(1); }

/* Uproszczona funkcja, mozna dodac jakis warunek zakonczenia w miare potrzeb */
static int Work(void) {
    return 1;
}

/* Funkcja sprawdza czy dane maja postac cyklicznego A-Z */
static int verify_pattern(const char *data, size_t len) {
    for (size_t i = 0; i < len; i++) {
        char expected = 'A' + (i % 26);
        if (data[i] != expected) {
            return 0; /* falsz */
        }
    }
    return 1; /* prawda */
}

int main(int argc, char *argv[]) {
    const char *port = DEFAULT_PORT;
    if (argc >= 2) {
        port = argv[1];
    }

    int sockfd;
    struct addrinfo hints;
    struct addrinfo *bind_addr = NULL;

    memset(&hints, 0, sizeof(hints));
    hints.ai_family   = AF_INET;     /* IPv4 */
    hints.ai_socktype = SOCK_DGRAM;  /* UDP */
    hints.ai_flags    = AI_PASSIVE;  /* nasluch na wszystkich interfejsach */

    if (getaddrinfo(NULL, port, &hints, &bind_addr) != 0) {
        bailout("getaddrinfo");
    }

    sockfd = socket(bind_addr->ai_family,
                    bind_addr->ai_socktype,
                    bind_addr->ai_protocol);
    if (sockfd == -1) {
        bailout("socket");
    }

    if (bind(sockfd, bind_addr->ai_addr, bind_addr->ai_addrlen) == -1) {
        bailout("bind");
    }

    freeaddrinfo(bind_addr);

    printf("UDP server listening on port %s\n", port);
    fflush(stdout);

    char buf[BSIZE];
    char outbuf[BSIZE];

    while (Work()) {
        struct sockaddr_in client_addr;
        socklen_t client_len = sizeof(client_addr);
        ssize_t nread;

        nread = recvfrom(sockfd, buf, sizeof(buf), 0,
                         (struct sockaddr *)&client_addr, &client_len);
        if (nread < 0) {
            perror("recvfrom");
            continue;
        }

        if (nread < 2) {
            fprintf(stderr, "Datagram too short (%zd bytes)\n", nread);
            continue;
        }

        /* pierwsze 2 bajty to dlugosc calego datagramu (razem z tymi 2 bajtami) */
        uint16_t net_total_len;
        memcpy(&net_total_len, buf, sizeof(net_total_len));
        uint16_t total_len = ntohs(net_total_len);

        printf("Received datagram: nread=%zd, header_total_len=%u\n",
               nread, (unsigned)total_len);

        const char *resp_text = NULL;

        if (total_len < 2) {
            resp_text = "ERR_LEN";
            fprintf(stderr, "Header total_len < 2\n");
        } else if (total_len != (uint16_t)nread) {
            /* dlugosc sprecyzowana w naglowku rozna od faktycznej ilosci odebranych bajtow */
            resp_text = "ERR_LEN";
            fprintf(stderr, "Length mismatch: header=%u, actual=%zd\n",
                    (unsigned)total_len, nread);
        } else {
            /* total_len == nread, więc payload ma dlugosc: total_len - 2 i zaczyna sie w buf+2*/
            size_t payload_len = (size_t)total_len - 2;
            const char *payload = buf + 2;

            if (!verify_pattern(payload, payload_len)) {
                resp_text = "ERR_CONTENT";
                fprintf(stderr, "Content verification failed\n");
            } else {
                resp_text = "OK";
                printf("Datagram verified OK (payload_len=%zu)\n", payload_len);
            }
        }

        size_t resp_payload_len = strlen(resp_text);
        uint16_t resp_total_len = (uint16_t)(2 + resp_payload_len);

        if (resp_total_len > BSIZE) {
            fprintf(stderr,
                    "Response too long (%u), skipping send\n",
                    (unsigned)resp_total_len);
            continue;
        }

        uint16_t net_resp_total_len = htons(resp_total_len);
        memcpy(outbuf, &net_resp_total_len, sizeof(net_resp_total_len));
        memcpy(outbuf + 2, resp_text, resp_payload_len);

        ssize_t nsent = sendto(sockfd, outbuf, resp_total_len, 0,
                               (struct sockaddr *)&client_addr, client_len);
        if (nsent < 0) {
            perror("sendto");
        } else {
            printf("Sent response '%s' (%zd bytes)\n", resp_text, nsent);
        }

        fflush(stdout);
    }

    close(sockfd);
    return 0;
}
