/* hub_autorep - the errors of WARP HUB to the author (hub_autorep.h). */
#include <exec/types.h>
#include <dos/dos.h>
#include <proto/exec.h>
#include <proto/dos.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hub_mem.h"
#include "hub_util.h"
#include "hub_report.h"
#include "hub_autorep.h"

#define SENT_MAX 100                   /* remembered sums, 9 letters each */
#define ENTRY_MAX 2048

void hub_autorep_disk(const char *dir, char *out, int outlen)
{
  BPTR lock = Lock((CONST_STRPTR)dir, ACCESS_READ);
  struct InfoData *id;
  out[0] = 0;
  if (lock == 0) return;
  id = (struct InfoData *)AllocVec(sizeof(*id), MEMF_ANY | MEMF_CLEAR);   /* long aligned */
  if (id != NULL && Info(lock, id)) {
    ULONG t = (ULONG)id->id_DiskType, bpb = (ULONG)id->id_BytesPerBlock;
    ULONG left = (ULONG)(id->id_NumBlocks - id->id_NumBlocksUsed);
    char name[8];
    int i, n = 0;
    for (i = 24; i >= 0; i -= 8) {
      UBYTE c = (UBYTE)(t >> i);
      if (c > 32 && c < 127) name[n++] = (char)c;
      else if (c < 10) name[n++] = (char)('0' + c);
    }
    name[n] = 0;
    if (bpb == 0) bpb = 512;
    left = bpb >= 1024 ? (left >> 10) * (bpb >> 10) : (left >> 10) / (1024 / bpb);
    snprintf(out, outlen, "%s, %lu MB free%s", name, (unsigned long)left,
             id->id_DiskState == ID_WRITE_PROTECTED ? ", write protected" : "");
  }
  if (id != NULL) FreeVec(id);
  UnLock(lock);
}

static void slot_name(const char *cache, int n, char *out, int outlen)
{
  snprintf(out, outlen, "%s/report-%d.txt", cache, n);
}

static void sent_name(const char *cache, char *out, int outlen)
{
  snprintf(out, outlen, "%s/reports-sent.txt", cache);
}

static int was_sent(const char *cache, const char *sum)
{
  char name[160], *t;
  int yes;
  sent_name(cache, name, sizeof(name));
  t = hub_read_file(name, 65536, NULL);
  if (t == NULL) return 0;
  yes = strstr(t, sum) != NULL;
  hub_free(t);
  return yes;
}

static void mark_sent(const char *cache, const char *sum)
{
  char name[160], out[(SENT_MAX + 1) * 9 + 1], *t;
  int n = 0;
  sent_name(cache, name, sizeof(name));
  t = hub_read_file(name, 65536, NULL);
  out[0] = 0;
  if (t != NULL) {
    int len = (int)strlen(t), keep = (SENT_MAX - 1) * 9;
    const char *from = len > keep ? t + len - keep : t;
    n = snprintf(out, sizeof(out), "%s", from);
    hub_free(t);
  }
  n += snprintf(out + n, sizeof(out) - n, "%s\n", sum);
  hub_write_file(name, out, (ULONG)n);
}

int hub_autorep_add(const char *cache, const char *same, const char *text, const char *machine)
{
  char sum[12], name[160], entry[ENTRY_MAX], *t;
  int i, slot = 0, n;
  snprintf(sum, sizeof(sum), "%08lx", (unsigned long)hub_fnv(same, (ULONG)strlen(same)));
  if (was_sent(cache, sum)) return 0;
  for (i = 1; i <= HUB_AUTOREP_QUEUE; i++) {
    slot_name(cache, i, name, sizeof(name));
    t = hub_read_file(name, ENTRY_MAX, NULL);
    if (t == NULL) {
      if (slot == 0) slot = i;
      continue;
    }
    n = strncmp(t, sum, 8) == 0;
    hub_free(t);
    if (n) return 1;                   /* waits already */
  }
  if (slot == 0) return 0;
  n = snprintf(entry, sizeof(entry), "%s\n%.200s\n%.*s", sum, machine, HUB_REPORT_TEXT, text);
  slot_name(cache, slot, name, sizeof(name));
  hub_make_dirs_for(name);
  return hub_write_file(name, entry, (ULONG)n);
}

int hub_autorep_waiting(const char *cache)
{
  char name[160];
  int i;
  for (i = 1; i <= HUB_AUTOREP_QUEUE; i++) {
    BPTR lock;
    slot_name(cache, i, name, sizeof(name));
    lock = Lock((CONST_STRPTR)name, ACCESS_READ);
    if (lock != 0) {
      UnLock(lock);
      return 1;
    }
  }
  return 0;
}

int hub_autorep_send(const char *cache, const char *server, const char *version,
                     const char *email, char *last, int lastlen)
{
  char name[160], sum[12];
  int i, sent = 0;
  last[0] = 0;
  for (i = 1; i <= HUB_AUTOREP_QUEUE; i++) {
    char *t, *machine, *text;
    slot_name(cache, i, name, sizeof(name));
    t = hub_read_file(name, ENTRY_MAX, NULL);
    if (t == NULL) continue;
    machine = strchr(t, '\n');
    text = machine != NULL ? strchr(machine + 1, '\n') : NULL;
    if (text == NULL || machine - t != 8) {
      DeleteFile((CONST_STRPTR)name);  /* not ours or cut off */
      hub_free(t);
      continue;
    }
    *machine++ = 0;
    *text++ = 0;
    strcpy(sum, t);
    if (!hub_report_send(server, version, email, text, machine, last, lastlen)) {
      hub_free(t);
      break;                           /* no server now: all wait */
    }
    mark_sent(cache, sum);
    DeleteFile((CONST_STRPTR)name);
    hub_free(t);
    sent++;
  }
  return sent;
}
