/* hub_card - which Warp card is in this Amiga (cswarp.library, only read).
 * WARP HUB dims the tiles of games that cannot run on it. */
#ifndef HUB_CARD_H
#define HUB_CARD_H

#include <exec/types.h>

typedef struct HubCard {
  int warp;          /* 1: a Warp card answered (cswarp.library) */
  int arm;           /* 1: it has the ARM with much memory (Warp 1260X, 7060),
                        0: it has not, -1: not known (nothing is dimmed for it) */
  int type;          /* warpBoardType (WarpBoardType.h), 0 = not reported */
  char name[32];     /* boardName, "" without a card */
  int present;       /* 1: the card is in the expansion list, also when the library does not answer */
  ULONG firmware;    /* the software of the card, 0x3076 = 3.076: the older one of the card's firmware
                        and cswarp.library (they come in one pack); 0 = not known */
} HubCard;

/* Asks cswarp.library once (without a card or the library: warp = 0). */
void hub_card_read(HubCard *c);

/* "3.076" -> 0x3076, 0 when it is not such a number (one digit, a point, three digits) */
ULONG hub_fw_parse(const char *s);
/* 0x3076 -> "3.076", 0 -> "?" */
void hub_fw_text(ULONG fw, char *out, int outlen);
/* 1: the game needs newer software of the card than this Amiga has (need: FIRMWARE of the catalog,
 * 0 = nothing). An Amiga without a Warp card is never stopped. */
int hub_fw_old(const HubCard *c, ULONG need);

#endif
