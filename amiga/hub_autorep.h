/* hub_autorep - the errors of WARP HUB to the author by themselves (0.35), only
 * when the player agreed (AUTOREPORT YES in WarpHub.prefs).
 *
 * The window puts an error into the queue (files <cache>/report-1.txt ...), the
 * network process sends the queue; what could not be sent waits for the next
 * time. The same error (WARP HUB, game, version, text) goes once:
 * <cache>/reports-sent.txt has the sums of the sent ones. */
#ifndef HUB_AUTOREP_H
#define HUB_AUTOREP_H

#include <exec/types.h>

#define HUB_AUTOREP_QUEUE 8            /* errors that wait at most */

/* "DOS3, 1234 MB free" of the disk of a drawer ("" when it is not there) */
void hub_autorep_disk(const char *dir, char *out, int outlen);

/* Puts an error into the queue. same: what makes it the same error (game,
 * version, error text). 1 = it waits now (or did already), 0 = sent before,
 * the queue is full or the disk cannot be written. */
int hub_autorep_add(const char *cache, const char *same, const char *text, const char *machine);

/* 1 when something waits */
int hub_autorep_waiting(const char *cache);

/* Sends the queue. Returns how many went, last = the number of the last one
 * (or why it failed). Ctrl-C stops it, the rest waits. */
int hub_autorep_send(const char *cache, const char *server, const char *version,
                     const char *email, char *last, int lastlen);

#endif
