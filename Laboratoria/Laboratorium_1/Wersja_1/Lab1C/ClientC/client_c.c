/* (c) Grzegorz Blinowski 2000-2023 [TIN / PSI] */
#include <arpa/inet.h>
#include <err.h>
#include <netdb.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/types.h>
#include <unistd.h>

#define DGRAMSIZE 70000
#define RESPONSESIZE 1

#define bailout(s) \
    {              \
        perror(s); \
        exit(1);   \
    }
#define Usage()                                                              \
    {                                                                        \
        errx(0, "Usage: %s <host> <port> <count> <delay-in-ms>\n", argv[0]); \
    }
#define timeinms(tv) ((tv.tv_sec) * 1000.0 + (tv.tv_usec) / 1000.0)

void print_address(const char *s, struct sockaddr *address, socklen_t addrlen)
{
    char addrbuffer[NI_MAXHOST];

    getnameinfo(address, addrlen, addrbuffer, NI_MAXHOST, 0, 0, NI_NUMERICHOST);
    printf("%s %s\n", s, addrbuffer);
}

int main(int argc, char *argv[])
{
    char databuf[DGRAMSIZE];
    char recvbuf[RESPONSESIZE + 1];
    int sock;
    struct sockaddr_in server;
    struct hostent *hp;
    long int i, udelay, j;
    unsigned short packet_sizes;
    unsigned short len;
    ssize_t nread;

    if (argc != 3)
    {
        Usage();
    }

    /* Create socket. */
    sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock == -1)
        bailout("opening stream socket");

    /* uzyskajmy adres IP z nazwy . */
    server.sin_family = AF_INET;
    hp = gethostbyname2(argv[1], AF_INET);

    /* hostbyname zwraca strukture zawierajaca adres danego hosta */
    if (hp == (struct hostent *)0)
    {
        errx(2, "%s: unknown host\n", argv[1]);
    }
    printf("address resolved...\n");

    memcpy((char *)&server.sin_addr, (char *)hp->h_addr, hp->h_length);
    server.sin_port = htons(atoi(argv[2]));

    connect(sock, (struct sockaddr *)&server, sizeof(server));
    print_address("sending packets to: ", (struct sockaddr *)&server, sizeof(server));
    for (packet_sizes = 65000; packet_sizes < 65535; packet_sizes++)
    {
        len = htons(packet_sizes);
        memcpy(databuf, &len, 2);

        for (j = 2; j < packet_sizes; j++)
        {
            databuf[j] = 'A' + ((j - 2) % 26);
        }

        printf("sending %d bytes \n", packet_sizes);
        fflush(stdout);
        if ((send(sock, databuf, packet_sizes, 0)) < 0)
        {
            perror("sendto error!\n");
        }

        ssize_t nread = recv(sock, recvbuf, RESPONSESIZE, 0);
        if (nread < 0)
            fprintf(stderr, "failed recv\n");
        else
        {
            recvbuf[RESPONSESIZE + 1] = '\0';
            printf("server response: %s\n", recvbuf);
        }
    }

    close(sock);
    exit(0);
}
