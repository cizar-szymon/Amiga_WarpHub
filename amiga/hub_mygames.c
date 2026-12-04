/* hub_mygames - the player's own games and programs (hub_mygames.h). */
#include <exec/types.h>
#include <stdio.h>
#include <string.h>

#include "hub_mem.h"
#include "hub_util.h"
#include "hub_mygames.h"

static void copy_field(char *out, int outlen, const char *s, int len)
{
  while (len > 0 && (*s == ' ' || *s == '\t')) {
    s++;
    len--;
  }
  while (len > 0 && (s[len - 1] == ' ' || s[len - 1] == '\t' || s[len - 1] == '\r')) len--;
  if (len > outlen - 1) len = outlen - 1;
  memcpy(out, s, len);
  out[len] = 0;
}

int hub_mine_load(HubMyGames *m, const char *file)
{
  ULONG len = 0;
  char *text = hub_read_file(file, 256UL * 1024, &len);
  char *p;
  HubMine *cur = NULL;
  memset(m, 0, sizeof(*m));
  if (text == NULL) return 0;
  for (p = text; *p;) {
    char *e = strchr(p, '\n');
    int n = e != NULL ? (int)(e - p) : (int)strlen(p);
    if (n >= 5 && strncmp(p, "GAME ", 5) == 0) {
      cur = NULL;
      if (m->n < HUB_MY_MAX) {
        cur = &m->e[m->n++];
        copy_field(cur->name, sizeof(cur->name), p + 5, n - 5);
      }
    } else if (cur != NULL && n >= 5 && strncmp(p, "KIND ", 5) == 0) {
      char k[16];
      copy_field(k, sizeof(k), p + 5, n - 5);
      cur->soft = strcmp(k, "software") == 0;
    } else if (cur != NULL && n >= 4 && strncmp(p, "RUN ", 4) == 0) {
      copy_field(cur->run, sizeof(cur->run), p + 4, n - 4);
    } else if (cur != NULL && n >= 5 && strncmp(p, "TILE ", 5) == 0) {
      copy_field(cur->tile, sizeof(cur->tile), p + 5, n - 5);
    }
    p += n;
    if (*p == '\n') p++;
  }
  hub_free(text);
  /* an entry without a file to start is of no use */
  {
    int i = 0;
    while (i < m->n) {
      if (m->e[i].run[0] == 0) hub_mine_remove(m, i);
      else i++;
    }
  }
  return 1;
}

int hub_mine_save(const HubMyGames *m, const char *file)
{
  ULONG size = 80 + (ULONG)m->n * (sizeof(HubMine) + 40);
  char *buf = (char *)hub_malloc(size);
  int i, len = 0, ok;
  if (buf == NULL) return 0;
  len += snprintf(buf + len, size - len, "; WARP HUB - my games and programs (group My Games)\n");
  for (i = 0; i < m->n; i++) {
    const HubMine *e = &m->e[i];
    len += snprintf(buf + len, size - len, "GAME %s\nKIND %s\nRUN %s\n", e->name,
                    e->soft ? "software" : "game", e->run);
    if (e->tile[0]) len += snprintf(buf + len, size - len, "TILE %s\n", e->tile);
  }
  ok = hub_write_file(file, buf, (ULONG)len);
  hub_free(buf);
  return ok;
}

void hub_mine_remove(HubMyGames *m, int i)
{
  if (i < 0 || i >= m->n) return;
  memmove(&m->e[i], &m->e[i + 1], (m->n - i - 1) * sizeof(HubMine));
  m->n--;
}
