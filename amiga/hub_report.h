#ifndef HUB_REPORT_H
#define HUB_REPORT_H

/* the game server of the author (the bug reports of the games, GAME_SERVER.md);
 * another one: REPORTSERVER host:port in WarpHub.prefs */
#define HUB_REPORT_SERVER "83.12.152.135:6810"
#define HUB_REPORT_PORT 6810
#define HUB_REPORT_TEXT 1000

/* Sends a message to the game server (as kind "HUB" of version "WarpHub-<v>").
 * 1: sent, result = the number of the report; 0: result = why not. Waits for
 * the answer (up to 20 s a step); Ctrl-C stops it. */
int hub_report_send(const char *server, const char *version, const char *email,
                    const char *text, const char *machine, char *result, int rlen);

#endif
