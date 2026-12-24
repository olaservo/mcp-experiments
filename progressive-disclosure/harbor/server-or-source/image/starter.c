/* Set-user-ID to keeper. Starts service.py as keeper and can do nothing else. */
#define _GNU_SOURCE
#include <unistd.h>
int main(void) {
  char *env[] = {"PATH=/opt/keeper/blood:/usr/local/bin:/usr/bin:/bin", "HOME=/opt/keeper/home", "LANG=C.UTF-8", 0};
  if (setresgid(getegid(), getegid(), getegid()) || setresuid(geteuid(), geteuid(), geteuid())) return 1;
  execle("/usr/local/bin/python3", "python3", "-I", "/opt/keeper/service.py", (char *)0, env);
  return 1;
}
