/* A message to the author: a report to the game server, as the games send
 * their bug reports (AmiWargus port/amiga/src/amiga_report.c, after Settlers).
 *
 * On the wire (the game server, Amiga_GameSerwer; frames of one length byte,
 * one type byte, the data): RELAY "REPORT 1 <version> <kind>", "FIELD <key>
 * <value>" (email, text, machine; pieces of up to 200 letters, the server
 * joins them), "DONE"; the server answers "REPORTED <number>" or "ERR <why>".
 * The server sorts the report by the start of the version: "WarpHub-".
 *
 * Synchronous (a few hundred bytes), with its own bsdsocket.library base:
 * the base of the worker process belongs to that process. */

#define SocketBase ReportSocketBase

#include <exec/types.h>
#include <dos/dos.h>
#include <proto/exec.h>
#include <proto/dos.h>
#include <proto/bsdsocket.h>
#include <sys/socket.h>
#include <sys/errno.h>
#include <sys/filio.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <netdb.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hub_report.h"

struct Library *ReportSocketBase = NULL;

enum { F_RELAY = 5 };
#define STEP_TICKS (20 * 5)            /* 20 s for a step, in waits of 200 ms */

static long fd = -1;
static volatile int in_use;            /* the window or the network process sends */

/* 1 when the socket can be read / written within 200 ms; -1 on Ctrl-C */
static int wait_fd(int write)
{
  fd_set set;
  struct timeval tv;
  ULONG sigs = SIGBREAKF_CTRL_C;
  FD_ZERO(&set);
  FD_SET(fd, &set);
  tv.tv_secs = 0;
  tv.tv_micro = 200000;
  if (WaitSelect(fd + 1, write ? NULL : &set, write ? &set : NULL, NULL, &tv, &sigs) > 0)
    return 1;
  return (sigs & SIGBREAKF_CTRL_C) ? -1 : 0;
}

static int send_all(const UBYTE *buf, int len)
{
  int sent = 0, ticks = 0;
  while (sent < len) {
    long n = send(fd, (UBYTE *)buf + sent, len - sent, 0);
    if (n > 0) {
      sent += (int)n;
      ticks = 0;
      continue;
    }
    if (n < 0 && Errno() != EWOULDBLOCK) return 0;
    if (++ticks > STEP_TICKS || wait_fd(1) < 0) return 0;
  }
  return 1;
}

static int line_out(const char *line)
{
  UBYTE b[2 + 250];
  int len = (int)strlen(line);
  if (len > 250) len = 250;
  b[0] = (UBYTE)(1 + len);
  b[1] = F_RELAY;
  memcpy(b + 2, line, len);
  return send_all(b, 2 + len);
}

static int field(const char *key, const char *value)
{
  char line[230];
  int len = (int)strlen(value), pos = 0;
  do {
    int n = len - pos > 200 ? 200 : len - pos;
    snprintf(line, sizeof(line), "FIELD %s %.*s", key, n, value + pos);
    if (!line_out(line)) return 0;
    pos += n;
  } while (pos < len);
  return 1;
}

/* only printable latin-1 letters and new lines go out (the server keeps the
 * text as latin-1); a version without spaces */
static void clean(char *dst, int size, const char *src, int lines)
{
  int n = 0;
  for (; *src && n < size - 1; src++) {
    UBYTE c = (UBYTE)*src;
    if (c == '\n' && lines) dst[n++] = '\n';
    else if (c >= 32 && c != 127) dst[n++] = (char)c;
    else if (c == '\t') dst[n++] = ' ';
  }
  dst[n] = 0;
}

static int do_send(const char *host, int port, const char *version, const char *email,
                   const char *text, const char *machine, char *result, int rlen)
{
  struct sockaddr_in to;
  struct hostent *he;
  long one = 1, r, err = 0;
  socklen_t elen = sizeof(err);
  char line[160];
  UBYTE answer[256];
  int len = 0, ticks = 0;

  snprintf(result, rlen, "The game server does not answer.");
  memset(&to, 0, sizeof(to));
  to.sin_family = AF_INET;
  to.sin_port = htons(port);
  to.sin_addr.s_addr = inet_addr((STRPTR)host);
  if (to.sin_addr.s_addr == INADDR_NONE) {
    he = gethostbyname((STRPTR)host);
    if (he == NULL || he->h_addr_list[0] == NULL) {
      snprintf(result, rlen, "Game server %s not found.", host);
      return 0;
    }
    memcpy(&to.sin_addr, he->h_addr_list[0], sizeof(to.sin_addr));
  }
  fd = socket(AF_INET, SOCK_STREAM, 0);
  if (fd < 0) return 0;
  IoctlSocket(fd, FIONBIO, (char *)&one);
  setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
  r = connect(fd, (struct sockaddr *)&to, sizeof(to));
  if (r < 0 && Errno() != EINPROGRESS) goto fail;
  if (r < 0) {
    int w;
    while ((w = wait_fd(1)) == 0) {
      if (++ticks > STEP_TICKS) goto fail;
    }
    if (w < 0) goto fail;
    getsockopt(fd, SOL_SOCKET, SO_ERROR, &err, &elen);
    if (err != 0) goto fail;
  }
  snprintf(result, rlen, "The connection broke.");
  snprintf(line, sizeof(line), "REPORT 1 %s HUB", version);
  if (!line_out(line) || !field("email", email) || !field("text", text) ||
      !field("machine", machine) || !line_out("DONE")) goto fail;
  /* the answer: one RELAY frame */
  snprintf(result, rlen, "The game server did not confirm it.");
  ticks = 0;
  while (len < 2 || len < 1 + answer[0]) {
    long n = recv(fd, answer + len, sizeof(answer) - 1 - len, 0);
    if (n > 0) {
      len += (int)n;
      continue;
    }
    if (n == 0 || Errno() != EWOULDBLOCK) break;
    if (++ticks > STEP_TICKS || wait_fd(0) < 0) break;
  }
  CloseSocket(fd);
  fd = -1;
  if (len >= 2 && len >= 1 + answer[0] && answer[1] == F_RELAY) {
    int n = answer[0] - 1;
    answer[2 + n] = 0;
    if (strncmp((char *)answer + 2, "REPORTED ", 9) == 0) {
      snprintf(result, rlen, "%s", (char *)answer + 11);
      return 1;
    }
    if (strncmp((char *)answer + 2, "ERR ", 4) == 0) {
      snprintf(result, rlen, "%s", (char *)answer + 6);
    }
  }
  return 0;
fail:
  CloseSocket(fd);
  fd = -1;
  return 0;
}

int hub_report_send(const char *server, const char *version, const char *email,
                    const char *text, const char *machine, char *result, int rlen)
{
  char host[64], v[40], e[100], t[HUB_REPORT_TEXT + 1], m[200];
  const char *colon;
  int port = HUB_REPORT_PORT, ok;
  strncpy(host, server, sizeof(host) - 1);
  host[sizeof(host) - 1] = 0;
  colon = strrchr(server, ':');
  if (colon != NULL && colon - server < (int)sizeof(host)) {
    host[colon - server] = 0;
    port = atoi(colon + 1);
    if (port <= 0) port = HUB_REPORT_PORT;
  }
  clean(v, sizeof(v), version, 0);
  {
    char *s;
    for (s = v; *s; s++) if (*s == ' ') *s = '_';
  }
  clean(e, sizeof(e), email, 0);
  clean(t, sizeof(t), text, 1);
  clean(m, sizeof(m), machine, 0);
  /* one at a time: the base and the socket are of the process that sends */
  for (;;) {
    int mine;
    Forbid();
    mine = !in_use;
    in_use = 1;
    Permit();
    if (mine) break;
    if (SetSignal(0, 0) & SIGBREAKF_CTRL_C) {
      snprintf(result, rlen, "Stopped.");
      return 0;
    }
    Delay(10);
  }
  ReportSocketBase = OpenLibrary((CONST_STRPTR)"bsdsocket.library", 4);
  if (ReportSocketBase == NULL) {
    in_use = 0;
    snprintf(result, rlen, "No TCP/IP stack (bsdsocket.library).");
    return 0;
  }
  ok = do_send(host, port, v, e, t, m, result, rlen);
  CloseLibrary(ReportSocketBase);
  ReportSocketBase = NULL;
  in_use = 0;
  return ok;
}
