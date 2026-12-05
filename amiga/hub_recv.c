/* hub_recv - the receiver of WARP HUB for WARP HUB Game Loader (hub_recv.h).
 *
 * One process, its own bsdsocket.library base (a socket base belongs to one
 * process, as hub_report.c). It listens on TCP and UDP 6833 and waits in
 * WaitSelect for them and for Ctrl-C (the window closes). One PC at a time;
 * every command is answered "OK ..." or "ERR <why>". */

#define SocketBase RecvSocketBase

#include <exec/types.h>
#include <exec/tasks.h>
#include <dos/dos.h>
#include <dos/dostags.h>
#include <workbench/workbench.h>
#include <proto/exec.h>
#include <proto/dos.h>
#include <proto/icon.h>
#include <proto/utility.h>
#include <proto/bsdsocket.h>
#include <sys/socket.h>
#include <sys/errno.h>
#include <netinet/in.h>
#include <netinet/tcp.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hub_mem.h"
#include "hub_util.h"
#include "hub_recv.h"

struct Library *RecvSocketBase = NULL;

static HubRecv *rv;
static struct Task *window_task;
static ULONG window_mask;
static struct Process *recv_task;
static volatile int recv_alive;

#define MAX_BAD 3
#define BLOCK 65536

static void tell(void)
{
  Signal(window_task, window_mask);
}

/* --- reading lines and data from the PC --------------------------------------- */

static LONG fd = -1;
static char inbuf[4096];
static int inlen;

static int fill(void)
{
  LONG n = recv(fd, inbuf + inlen, sizeof(inbuf) - inlen, 0);
  if (n <= 0) return 0;
  inlen += n;
  return 1;
}

/* one line without "\n" into out; 0 when the PC is gone */
static int get_line(char *out, int outlen)
{
  for (;;) {
    char *nl = memchr(inbuf, '\n', inlen);
    if (nl != NULL) {
      int n = (int)(nl - inbuf);
      int k = n < outlen - 1 ? n : outlen - 1;
      memcpy(out, inbuf, k);
      out[k] = 0;
      if (k > 0 && out[k - 1] == '\r') out[k - 1] = 0;
      memmove(inbuf, nl + 1, inlen - n - 1);
      inlen -= n + 1;
      return 1;
    }
    if (inlen == (int)sizeof(inbuf)) return 0;     /* a line too long */
    if (!fill()) return 0;
  }
}

/* up to len bytes of data into buf (what is left in the line buffer first) */
static LONG get_data(char *buf, LONG len)
{
  if (inlen > 0) {
    LONG n = inlen < len ? inlen : len;
    memcpy(buf, inbuf, n);
    memmove(inbuf, inbuf + n, inlen - n);
    inlen -= n;
    return n;
  }
  return recv(fd, buf, len, 0);
}

static void say(const char *text)
{
  char line[400];
  int n = snprintf(line, sizeof(line), "%s\n", text);
  if (n > (int)sizeof(line) - 1) n = sizeof(line) - 1;
  send(fd, line, n, 0);
}

/* size bytes from the PC into the file name (NULL: read and dropped) */
static int receive_file(const char *name, ULONG size, char *buf)
{
  BPTR fh = 0;
  ULONG got = 0;
  int ok = 1;
  if (name != NULL) {
    hub_make_dirs_for(name);
    fh = Open((CONST_STRPTR)name, MODE_NEWFILE);
    if (fh == 0) ok = 0;
  }
  while (got < size) {
    LONG want = size - got > BLOCK ? BLOCK : (LONG)(size - got);
    LONG n = get_data(buf, want);
    if (n <= 0) {
      if (fh != 0) Close(fh);
      if (name != NULL) DeleteFile((CONST_STRPTR)name);
      rv->err = RECV_E_BROKEN;
      return -1;                              /* the PC is gone */
    }
    if (fh != 0 && Write(fh, buf, n) != n) ok = 0;
    got += n;
    rv->done += n;
    if ((rv->done & 0x3FFFF) < (ULONG)n) tell();   /* about every 256 KB */
  }
  if (fh != 0 && !Close(fh)) ok = 0;
  if (!ok) rv->err = RECV_E_WRITE;
  return ok;
}

/* a path inside the drawer: relative, no ':', no "." / ".." / empty parts */
static int rel_ok(const char *p)
{
  const char *s = p;
  if (*p == 0 || *p == '/' || strchr(p, ':') != NULL) return 0;
  while (*s) {
    const char *e = strchr(s, '/');
    int n = e != NULL ? (int)(e - s) : (int)strlen(s), i;
    if (n == 0 || (n == 1 && s[0] == '.') || (n == 2 && s[0] == '.' && s[1] == '.')) return 0;
    for (i = 0; i < n; i++) {
      if ((unsigned char)s[i] < 32) return 0;
    }
    s = e != NULL ? e + 1 : s + n;
  }
  return 1;
}

/* a name of a file or drawer: no '/', ':' and no "." / ".." */
static int name_ok(const char *p)
{
  return rel_ok(p) && strchr(p, '/') == NULL;
}

/* the program of a received drawer: the largest file whose icon is a tool;
 * without one a project icon (WHDLoad); "" when none */
static void find_program(const char *drawer, char *out, int outlen)
{
  BPTR lock = Lock((CONST_STRPTR)drawer, ACCESS_READ);
  struct FileInfoBlock *fib;
  LONG best = -1;
  char project[300] = "";
  out[0] = 0;
  if (lock == 0) return;
  fib = (struct FileInfoBlock *)AllocDosObject(DOS_FIB, NULL);
  if (fib != NULL && Examine(lock, fib)) {
    while (ExNext(lock, fib)) {
      char name[300];
      int n = (int)strlen((char *)fib->fib_FileName);
      struct DiskObject *dob;
      if (fib->fib_DirEntryType > 0 || n <= 5 || Stricmp((CONST_STRPTR)fib->fib_FileName + n - 5,
                                                        (CONST_STRPTR)".info") != 0) {
        continue;
      }
      snprintf(name, sizeof(name), "%s", drawer);
      if (!AddPart((STRPTR)name, fib->fib_FileName, sizeof(name))) continue;
      name[strlen(name) - 5] = 0;              /* without ".info" */
      dob = GetDiskObject((STRPTR)name);
      if (dob == NULL) continue;
      if (dob->do_Type == WBTOOL) {
        BPTR f = Lock((CONST_STRPTR)name, ACCESS_READ);
        if (f != 0) {
          struct FileInfoBlock *fi = (struct FileInfoBlock *)AllocDosObject(DOS_FIB, NULL);
          if (fi != NULL && Examine(f, fi) && fi->fib_Size > best) {
            best = fi->fib_Size;
            snprintf(out, outlen, "%s", name);
          }
          if (fi != NULL) FreeDosObject(DOS_FIB, fi);
          UnLock(f);
        }
      } else if (dob->do_Type == WBPROJECT && !project[0]) {
        snprintf(project, sizeof(project), "%s", name);
      }
      FreeDiskObject(dob);
    }
  }
  if (fib != NULL) FreeDosObject(DOS_FIB, fib);
  UnLock(lock);
  if (!out[0] && project[0]) snprintf(out, outlen, "%s", project);
}

/* the tile name from the PC: letters, digits, space, - _ only */
static void tile_name(const char *in, char *out, int outlen)
{
  int n = 0;
  for (; *in && n < outlen - 1 && n < 40; in++) {
    unsigned char c = (unsigned char)*in;
    if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
        c == ' ' || c == '-' || c == '_' || c >= 0xC0) {
      out[n++] = (char)c;
    }
  }
  out[n] = 0;
  if (n == 0) snprintf(out, outlen, "tile");
}

/* --- a browser of the PC: WARP HUB Game Loader (0.29) ------------------------- */

static int send_all(const char *data, LONG len)
{
  while (len > 0) {
    LONG n = send(fd, (APTR)data, len, 0);
    if (n <= 0) return 0;
    data += n;
    len -= n;
  }
  return 1;
}

static void http_reply(int status, const char *type, const char *body)
{
  char head[300];
  int n = snprintf(head, sizeof(head),
                   "HTTP/1.0 %d %s\r\nContent-Type: %s\r\nContent-Length: %lu\r\n"
                   "Cache-Control: no-store\r\nConnection: close\r\n\r\n",
                   status, status == 200 ? "OK" : "Not Found", type, (unsigned long)strlen(body));
  if (send_all(head, n)) send_all(body, (LONG)strlen(body));
}

static const char *const page_text[3][5] = {
  {"WARP HUB Game Loader for the PC",
   "Download the program for your system:",
   "Nothing to download yet. On the Amiga: WARP HUB - My Games - Add - \"Program for the PC...\".",
   "Linux: unpack it (tar xzf) and start ./WarpHubGameLoader.",
   "Windows: on the first start SmartScreen may say \"unknown publisher\": More info - Run anyway."},
  {"WARP HUB Game Loader na PC",
   "Pobierz program dla swojego systemu:",
   "Na razie nie ma nic do pobrania. Na Amidze: WARP HUB - W&#322;asne - Dodaj - \"Program na PC...\".",
   "Linux: rozpakuj (tar xzf) i uruchom ./WarpHubGameLoader.",
   "Windows: przy pierwszym starcie SmartScreen mo&#380;e napisa&#263; \"nieznany wydawca\": "
   "Wi&#281;cej informacji - Uruchom mimo to."},
  {"WARP HUB Game Loader f&#252;r den PC",
   "Lade das Programm f&#252;r dein System:",
   "Noch nichts zum Laden. Auf der Amiga: WARP HUB - Eigene - Hinzuf&#252;gen - \"Programm f&#252;r den PC...\".",
   "Linux: entpacken (tar xzf) und ./WarpHubGameLoader starten.",
   "Windows: beim ersten Start meldet SmartScreen evtl. \"unbekannter Herausgeber\": "
   "Weitere Informationen - Trotzdem ausf&#252;hren."},
};

static void http_page(void)
{
  static char page[2048];
  const char *const *t = page_text[rv->lang >= 0 && rv->lang < 3 ? rv->lang : 0];
  int n, i, any = 0;
  n = snprintf(page, sizeof(page),
               "<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>%s</title>"
               "<style>body{font-family:sans-serif;background:#0e121e;color:#eee;margin:40px}"
               "a{color:#ffa31a;font-size:1.3em}li{margin:12px 0}p{color:#bbb}</style></head>"
               "<body><h1>%s</h1>", t[0], t[0]);
  for (i = 0; i < 2; i++) {
    if (rv->pc_name[i][0]) any = 1;
  }
  if (!any) {
    n += snprintf(page + n, sizeof(page) - n, "<p>%s</p>", t[2]);
  } else {
    n += snprintf(page + n, sizeof(page) - n, "<p>%s</p><ul>", t[1]);
    for (i = 0; i < 2 && n < (int)sizeof(page); i++) {
      if (rv->pc_name[i][0]) {
        n += snprintf(page + n, sizeof(page) - n, "<li><a href=\"/%s/%s\">%s</a> (%s)</li>",
                      rv->code, rv->pc_name[i], i == 0 ? "Windows" : "Linux", rv->pc_name[i]);
      }
    }
    if (n < (int)sizeof(page)) n += snprintf(page + n, sizeof(page) - n, "</ul><p>%s</p><p>%s</p>", t[4], t[3]);
  }
  if (n < (int)sizeof(page)) snprintf(page + n, sizeof(page) - n, "</body></html>");
  http_reply(200, "text/html; charset=utf-8", page);
}

/* pc_file[i] to the browser, in blocks; Ctrl-C (the window closes) stops */
static void http_file(int i, char *buf)
{
  char head[400];
  BPTR fh = Open((CONST_STRPTR)rv->pc_file[i], MODE_OLDFILE);
  struct FileInfoBlock *fib;
  ULONG size = 0;
  int n;
  if (fh == 0) {
    http_reply(404, "text/plain", "not here\n");
    return;
  }
  fib = (struct FileInfoBlock *)AllocDosObject(DOS_FIB, NULL);
  if (fib != NULL && ExamineFH(fh, fib)) size = (ULONG)fib->fib_Size;
  if (fib != NULL) FreeDosObject(DOS_FIB, fib);
  n = snprintf(head, sizeof(head),
               "HTTP/1.0 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: %lu\r\n"
               "Content-Disposition: attachment; filename=\"%s\"\r\nConnection: close\r\n\r\n",
               (unsigned long)size, rv->pc_name[i]);
  rv->serve_index = i;
  rv->serve_total = size;
  rv->serve_done = 0;
  rv->serving = 1;
  tell();
  if (send_all(head, n)) {
    for (;;) {
      LONG k = Read(fh, buf, BLOCK);
      if (k <= 0) break;
      if (!send_all(buf, k)) break;
      rv->serve_done += k;
      if ((rv->serve_done & 0x3FFFF) < (ULONG)k) tell();
      if (SetSignal(0, 0) & SIGBREAKF_CTRL_C) break;
    }
  }
  Close(fh);
  rv->serving = 0;
  if (rv->serve_done == size) rv->served_new++;
  tell();
}

/* "GET /<code>/[name] HTTP/1.x": the page or a file; a wrong code of 4
 * digits counts as a wrong code (favicon.ico and the like do not) */
static void http_session(char *line, char *buf)
{
  char hdr[400], *p = line + 4, *e, *slash;
  int i, codelen = (int)strlen(rv->code);
  while (get_line(hdr, sizeof(hdr)) && hdr[0]) {
  }                                             /* the headers: not needed */
  e = strchr(p, ' ');
  if (e != NULL) *e = 0;
  if (*p == '/') p++;
  if (strncmp(p, rv->code, codelen) != 0 || (p[codelen] != 0 && p[codelen] != '/')) {
    if (p[0] >= '0' && p[0] <= '9' && p[1] >= '0' && p[1] <= '9' && p[2] >= '0' && p[2] <= '9' &&
        p[3] >= '0' && p[3] <= '9') {
      if (++rv->bad_count >= MAX_BAD) rv->state = RECV_BLOCKED;
      tell();
    }
    http_reply(404, "text/plain", "WARP HUB: http://<address>:6833/<code>/\n");
    return;
  }
  slash = p[codelen] == '/' ? p + codelen + 1 : p + codelen;
  if (*slash == 0) {
    http_page();
    return;
  }
  for (i = 0; i < 2; i++) {
    if (rv->pc_name[i][0] && strcmp(slash, rv->pc_name[i]) == 0) {
      http_file(i, buf);
      return;
    }
  }
  http_reply(404, "text/plain", "not here\n");
}

/* --- one PC ------------------------------------------------------------------- */

static void session(char *buf)
{
  char line[400], drawer[300] = "", a[400];
  int ok, icon = 0;
  struct timeval tv;
  inlen = 0;
  if (!get_line(line, sizeof(line))) return;
  tv.tv_sec = 60;                               /* then: a PC that stops sending */
  tv.tv_usec = 0;
  setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
  if (strncmp(line, "GET ", 4) == 0) {
    http_session(line, buf);
    return;
  }
  if (strncmp(line, "HELLO 1 ", 8) != 0 || strcmp(line + 8, rv->code) != 0) {
    say("ERR code");
    if (++rv->bad_count >= MAX_BAD) rv->state = RECV_BLOCKED;
    tell();
    return;
  }
  snprintf(a, sizeof(a), "OK WARPHUB %s", rv->version);
  say(a);
  while (get_line(line, sizeof(line))) {
    if (strcmp(line, "QUIT") == 0) break;
    if (strncmp(line, "TILE ", 5) == 0) {
      char *sp = strchr(line + 5, ' '), nm[48];
      ULONG size = strtoul(line + 5, NULL, 10);
      tile_name(sp != NULL ? sp + 1 : "", nm, sizeof(nm));
      snprintf(a, sizeof(a), "PROGDIR:WarpHub-tiles/%s.png", nm);
      if (size > (4UL << 20)) {
        say("ERR size");
        return;
      }
      ok = receive_file(a, size, buf);
      if (ok < 0) return;
      if (!ok) {
        say("ERR write");
        continue;
      }
      snprintf(rv->tile, sizeof(rv->tile), "%s", a);
      rv->tile_new++;
      tell();
      snprintf(line, sizeof(line), "OK %s", a);
      say(line);
    } else if (strncmp(line, "GAME ", 5) == 0) {
      /* GAME <kind> <files> <bytes> <overwrite> <drawer> */
      char kind[16], *name;
      int files = 0, over = 0, k;
      ULONG total = 0;
      const char *base;
      BPTR lock;
      if (sscanf(line + 5, "%15s %d %lu %d", kind, &files, &total, &over) != 4) {
        say("ERR what");
        continue;
      }
      name = line + 5;
      for (k = 0; k < 4 && name != NULL; k++) {
        name = strchr(name, ' ');
        if (name != NULL) name++;
      }
      if (name == NULL || !name_ok(name) || strlen(name) > 60) {
        say("ERR name");
        continue;
      }
      rv->game_soft = strcmp(kind, "software") == 0;
      base = rv->game_soft && rv->appsdir[0] ? rv->appsdir : rv->gamesdir[0] ? rv->gamesdir : rv->appsdir;
      if (!base[0]) {
        rv->err = RECV_E_NODIR;
        tell();
        say("ERR nodir");
        continue;
      }
      snprintf(drawer, sizeof(drawer), "%s", base);
      if (!AddPart((STRPTR)drawer, (CONST_STRPTR)name, sizeof(drawer))) {
        say("ERR name");
        drawer[0] = 0;
        continue;
      }
      lock = Lock((CONST_STRPTR)drawer, ACCESS_READ);
      if (lock != 0) {
        UnLock(lock);
        if (!over) {
          say("ERR exists");
          drawer[0] = 0;
          continue;
        }
      } else {
        lock = CreateDir((CONST_STRPTR)drawer);
        if (lock == 0) {
          rv->err = RECV_E_WRITE;
          tell();
          say("ERR write");
          drawer[0] = 0;
          continue;
        }
        UnLock(lock);
      }
      snprintf(rv->name, sizeof(rv->name), "%s", name);
      rv->total = total;
      rv->done = 0;
      rv->files_total = files;
      rv->files_done = 0;
      rv->err = RECV_E_NONE;
      rv->state = RECV_BUSY;
      icon = 0;
      tell();
      snprintf(a, sizeof(a), "OK %s", drawer);
      say(a);
    } else if (strncmp(line, "ICON ", 5) == 0 || strncmp(line, "FILE ", 5) == 0) {
      int is_icon = line[0] == 'I';
      char *sp = strchr(line + 5, ' ');
      ULONG size = strtoul(line + 5, NULL, 10);
      char path[400];
      const char *rel = sp != NULL ? sp + 1 : "";
      if (!drawer[0] || (!is_icon && !rel_ok(rel))) {
        if (receive_file(NULL, size, buf) < 0) return;
        say("ERR path");
        continue;
      }
      if (is_icon) {
        snprintf(path, sizeof(path), "%s.info", drawer);
      } else {
        snprintf(path, sizeof(path), "%s", drawer);
        if (!AddPart((STRPTR)path, (CONST_STRPTR)rel, sizeof(path))) {
          if (receive_file(NULL, size, buf) < 0) return;
          say("ERR path");
          continue;
        }
        snprintf(rv->file, sizeof(rv->file), "%s", rel);
      }
      ok = receive_file(path, size, buf);
      if (ok < 0) {
        rv->state = RECV_LISTEN;
        tell();
        return;
      }
      if (is_icon) icon = ok;
      else rv->files_done++;
      tell();
      say(ok ? "OK" : "ERR write");
    } else if (strcmp(line, "END") == 0) {
      if (!drawer[0]) {
        say("ERR what");
        continue;
      }
      if (!icon) {
        /* no icon of the drawer from the PC: the default one, so it is seen */
        struct DiskObject *dob = GetDefDiskObject(WBDRAWER);
        if (dob != NULL) {
          PutDiskObject((STRPTR)drawer, dob);
          FreeDiskObject(dob);
        }
      }
      snprintf(rv->game_name, sizeof(rv->game_name), "%s", rv->name);
      snprintf(rv->game_drawer, sizeof(rv->game_drawer), "%s", drawer);
      find_program(drawer, rv->game_prog, sizeof(rv->game_prog));
      snprintf(a, sizeof(a), "%s", drawer);
      rv->game_tile[0] = 0;
      if (AddPart((STRPTR)a, (CONST_STRPTR)"WarpHub.png", sizeof(a))) {
        BPTR l = Lock((CONST_STRPTR)a, ACCESS_READ);
        if (l != 0) {
          UnLock(l);
          snprintf(rv->game_tile, sizeof(rv->game_tile), "%s", a);
        }
      }
      rv->state = RECV_LISTEN;
      rv->game_new++;
      tell();
      snprintf(a, sizeof(a), "OK %s", rv->game_prog[0] ? rv->game_prog : "-");
      say(a);
      drawer[0] = 0;
    } else {
      say("ERR what");
    }
  }
  if (rv->state == RECV_BUSY) {
    rv->state = RECV_LISTEN;                  /* the PC left in the middle */
    rv->err = RECV_E_BROKEN;
    tell();
  }
}

/* --- the process -------------------------------------------------------------- */

/* the address of this Amiga in the home network: a UDP socket "connected" to
 * an outside address (nothing is sent) tells which address it would use */
static void my_address(void)
{
  struct sockaddr_in sa;
  socklen_t len = sizeof(sa);
  LONG s = socket(AF_INET, SOCK_DGRAM, 0);
  rv->address[0] = 0;
  if (s >= 0) {
    memset(&sa, 0, sizeof(sa));
    sa.sin_family = AF_INET;
    sa.sin_port = htons(53);
    sa.sin_addr.s_addr = htonl(0x08080808UL);
    if (connect(s, (struct sockaddr *)&sa, sizeof(sa)) == 0 &&
        getsockname(s, (struct sockaddr *)&sa, &len) == 0 && sa.sin_addr.s_addr != 0) {
      snprintf(rv->address, sizeof(rv->address), "%s", (char *)Inet_NtoA(sa.sin_addr.s_addr));
    }
    CloseSocket(s);
  }
  if (!rv->address[0]) {
    ULONG id = (ULONG)gethostid();
    if (id != 0) snprintf(rv->address, sizeof(rv->address), "%s", (char *)Inet_NtoA(id));
  }
  if (gethostname(rv->host, sizeof(rv->host) - 1) != 0 || !rv->host[0]) {
    snprintf(rv->host, sizeof(rv->host), "Amiga");
  }
}

static void recv_main(void)
{
  LONG tcp = -1, udp = -1;
  int one = 1;
  struct sockaddr_in sa;
  char *buf = NULL;
  RecvSocketBase = OpenLibrary((CONST_STRPTR)"bsdsocket.library", 4);
  if (RecvSocketBase == NULL) {
    rv->err = RECV_E_STACK;
    rv->state = RECV_FAIL;
    goto out;
  }
  buf = (char *)hub_malloc(BLOCK);
  my_address();
  memset(&sa, 0, sizeof(sa));
  sa.sin_family = AF_INET;
  sa.sin_port = htons(HUB_RECV_PORT);
  sa.sin_addr.s_addr = htonl(INADDR_ANY);
  tcp = socket(AF_INET, SOCK_STREAM, 0);
  udp = socket(AF_INET, SOCK_DGRAM, 0);
  if (tcp >= 0) setsockopt(tcp, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
  if (buf == NULL || tcp < 0 || udp < 0 || bind(tcp, (struct sockaddr *)&sa, sizeof(sa)) != 0 ||
      listen(tcp, 4) != 0 || bind(udp, (struct sockaddr *)&sa, sizeof(sa)) != 0) {
    rv->err = RECV_E_PORT;
    rv->state = RECV_FAIL;
    goto out;
  }
  rv->state = RECV_LISTEN;
  recv_alive = 1;
  tell();
  for (;;) {
    fd_set fds;
    ULONG sigs = SIGBREAKF_CTRL_C;
    LONG n;
    FD_ZERO(&fds);
    FD_SET(tcp, &fds);
    FD_SET(udp, &fds);
    n = WaitSelect((tcp > udp ? tcp : udp) + 1, &fds, NULL, NULL, NULL, &sigs);
    if (sigs & SIGBREAKF_CTRL_C) break;
    if (n < 0) {
      if (Errno() == EINTR) break;
      continue;
    }
    if (FD_ISSET(udp, &fds)) {
      char q[64];
      struct sockaddr_in from;
      socklen_t fl = sizeof(from);
      LONG k = recvfrom(udp, q, sizeof(q) - 1, 0, (struct sockaddr *)&from, &fl);
      if (k > 0 && rv->state != RECV_BLOCKED) {
        q[k] = 0;
        if (strncmp(q, "WARPHUB? ", 9) == 0) {
          char a[120];
          int len = snprintf(a, sizeof(a), "WARPHUB 1 %s %s\n", rv->version, rv->host);
          sendto(udp, a, len, 0, (struct sockaddr *)&from, fl);
        }
      }
    }
    if (FD_ISSET(tcp, &fds)) {
      struct sockaddr_in from;
      socklen_t fl = sizeof(from);
      fd = accept(tcp, (struct sockaddr *)&from, &fl);
      if (fd >= 0) {
        if (rv->state == RECV_BLOCKED) {
          CloseSocket(fd);
        } else {
          struct timeval tv;
          tv.tv_sec = 5;                    /* the first line at once (a browser's spare
                                               connection sends nothing: not kept waiting) */
          tv.tv_usec = 0;
          setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
          session(buf);
          CloseSocket(fd);
        }
        fd = -1;
      }
    }
  }
out:
  if (tcp >= 0) CloseSocket(tcp);
  if (udp >= 0) CloseSocket(udp);
  hub_free(buf);
  if (RecvSocketBase != NULL) CloseLibrary(RecvSocketBase);
  RecvSocketBase = NULL;
  Forbid();
  rv->state = rv->state == RECV_FAIL ? RECV_FAIL : RECV_GONE;
  recv_alive = 1;                           /* (when it failed before listening) */
  recv_task = NULL;
  tell();
}

int hub_recv_start(HubRecv *r, int signal)
{
  rv = r;
  r->state = RECV_START;
  r->err = RECV_E_NONE;
  r->bad_count = 0;
  window_task = FindTask(NULL);
  window_mask = 1UL << signal;
  recv_alive = 0;
  recv_task = CreateNewProcTags(NP_Entry, (ULONG)recv_main,
                                NP_Name, (ULONG)"WARP HUB receiver",
                                NP_StackSize, 16384,
                                NP_Priority, 0,
                                TAG_DONE);
  return recv_task != NULL;
}

void hub_recv_stop(HubRecv *r)
{
  (void)r;
  if (recv_task == NULL) return;
  Signal((struct Task *)recv_task, SIGBREAKF_CTRL_C);
  while (recv_task != NULL) Wait(window_mask);
}
