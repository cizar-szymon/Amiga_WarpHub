/* hub_recv - the receiver of WARP HUB (0.28): a tile or a whole game drawer
 * sent from the PC by WARP HUB Game Loader (tools/game_loader.pyw, protocol in
 * tools/warphub_send.py). Runs only while the window Add / Edit of My Games is
 * open, as a process of its own (its own bsdsocket.library base).
 *
 * Port 6833, home network only: UDP "WARPHUB? 1" -> "WARPHUB 1 <version> <name>";
 * TCP: HELLO 1 <code>, TILE, GAME, ICON, FILE, END, QUIT. */
#ifndef HUB_RECV_H
#define HUB_RECV_H

#include <exec/types.h>

#define HUB_RECV_PORT 6833

enum { RECV_START, RECV_LISTEN, RECV_BUSY, RECV_FAIL, RECV_BLOCKED, RECV_GONE };
enum { RECV_E_NONE, RECV_E_STACK, RECV_E_PORT, RECV_E_NODIR, RECV_E_BROKEN, RECV_E_WRITE };

typedef struct HubRecv {
  /* set by the window before the start */
  char code[8];               /* 4 digits, shown in the window */
  char gamesdir[256];         /* where a game goes */
  char appsdir[256];          /* where a program goes ("" = gamesdir) */
  char version[16];

  /* written by the process */
  volatile int state;         /* RECV_... */
  volatile int err;           /* RECV_E_... */
  volatile int bad_count;     /* wrong codes; MAX_BAD -> RECV_BLOCKED */
  char address[40];           /* e.g. "192.168.1.10" */
  char host[48];
  char name[64];              /* the drawer being received */
  char file[120];
  volatile ULONG done, total;
  volatile int files_done, files_total;

  /* results: the counters change when there is a new one */
  volatile int tile_new;
  char tile[300];             /* where the tile was written */
  volatile int game_new;
  char game_name[64];
  int game_soft;
  char game_drawer[300];
  char game_prog[300];        /* "" when no program was found */
  char game_tile[300];        /* <drawer>/WarpHub.png when it came */

  /* 0.29: WARP HUB Game Loader for the browser of the PC, over HTTP on the same
   * port: http://<address>:6833/<code>/ is a page with the files below (set by
   * the window after the download from the private source, "" = none) */
  int lang;                   /* of the page: 0 en, 1 pl, 2 de */
  char pc_file[2][128];       /* the file on the Amiga (Windows, Linux) */
  char pc_name[2][64];        /* its name for the PC */
  volatile int serving;       /* the PC is downloading pc_name[serve_index] */
  volatile int serve_index;
  volatile ULONG serve_done, serve_total;
  volatile int served_new;    /* counts the downloads that ended (all bytes sent) */
} HubRecv;

/* Starts the process; signal: a signal bit of the window, set at every news.
 * 0 when it did not start. */
int hub_recv_start(HubRecv *r, int signal);
/* Stops it and waits for its end. */
void hub_recv_stop(HubRecv *r);

#endif
