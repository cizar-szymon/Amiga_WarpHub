/* hub_mygames - the player's own games and programs (group "My Games"):
 * PROGDIR:WarpHub-mygames.txt next to the program, a player's file (an update
 * of WARP HUB does not touch it). Text in the Amiga's own characters:
 *
 *   GAME <name>
 *   KIND game|software
 *   RUN <the file to start>
 *   TILE <a picture>          (optional)
 *
 * one GAME line starts an entry, the lines after it belong to it. */
#ifndef HUB_MYGAMES_H
#define HUB_MYGAMES_H

#define HUB_MY_MAX 64

typedef struct HubMine {
  char name[64];
  int soft;                  /* 1 a program, 0 a game */
  char run[256];
  char tile[256];            /* "" = WarpHub.png beside the program, else the default tile */
} HubMine;

typedef struct HubMyGames {
  HubMine e[HUB_MY_MAX];
  int n;
} HubMyGames;

/* 0 when the file is not there (an empty list) */
int hub_mine_load(HubMyGames *m, const char *file);
/* 1 when written */
int hub_mine_save(const HubMyGames *m, const char *file);
/* removes entry i */
void hub_mine_remove(HubMyGames *m, int i);

#endif
