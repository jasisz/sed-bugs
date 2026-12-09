/* rxdiff.c: read "E|B <tab> pattern <tab> string" lines, print regexec's answer with and without registers.
   Each case runs in a child with a 2 s alarm, since some patterns never return.  */
#ifdef HAVE_CONFIG_H
# include <config.h>
#endif
#include <regex.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>
int main (void)
{
  char line[4096];
  while (fgets (line, sizeof line, stdin))
    {
      line[strcspn (line, "\n")] = 0;
      char *pat = strchr (line, '\t'); if (!pat) continue; *pat++ = 0;
      char *str = strchr (pat, '\t'); if (!str) continue; *str++ = 0;
      fflush (stdout);
      pid_t pid = fork ();
      if (pid == 0)
        {
          alarm (2);
          int fl = line[0] == 'E' ? REG_EXTENDED : 0;
          regex_t r; regmatch_t m[4];
          if (regcomp (&r, pat, fl)) { printf ("error\n"); fflush (stdout); _exit (0); }
          if (regexec (&r, str, 4, m, 0)) printf ("no");
          else for (int i = 0; i < 4; i++) printf ("[%d,%d)", (int) m[i].rm_so, (int) m[i].rm_eo);
          regfree (&r);
          regcomp (&r, pat, fl | REG_NOSUB);
          printf (" nosub:%d\n", regexec (&r, str, 0, 0, 0));
          fflush (stdout); _exit (0);
        }
      int st; waitpid (pid, &st, 0);
      if (WIFSIGNALED (st)) printf ("timeout\n");
    }
  return 0;
}
