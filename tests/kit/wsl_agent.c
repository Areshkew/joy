// wsl_agent: runs programs in WSL for a test runner on Windows (wsl_windows.joy), so that
// the runner starts wsl.exe once and not once per program. It is in C and gcc builds it
// (wsl_agent.sh): a fault of the joyc under test then cannot change what the tests see.
//
// Standard input has requests, standard output has replies, all numbers little-endian:
//   request: u32 REQUEST, u32 bytes that follow, u32 id, u32 number of words, s64 timeout in ms
//            (0: none), then the words, the directory and the input, each u32 length, bytes, 0
//   reply:   u32 REPLY, u32 id, u32 kind, u32 bytes that follow, and these
// The kinds: HELLO at the start; OUT and ERR with a part of the output; END with a struct end.
// The end of standard input ends the agent and all that it started.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { REQUEST = 0x51594F4A, REPLY = 0x52594F4A };
enum { HELLO, OUT, ERR, END };
enum { PART = 65536, FULL = 1 << 20 };  // bytes of one read; replies that may wait before programs do

struct end { int64_t code, timed_out, wall_ns, cpu_ns, peak, out_bytes, err_bytes; };
struct run {
  pid_t pid;
  uint32_t id;
  int pidfd, in, fd[2];         // fd: its standard output and error; -1 when closed
  char *request, *input;        // input is in request
  size_t left;                  // of input
  int64_t start, deadline;      // deadline 0: none
  struct end end;
};
struct buffer { char *data; size_t from, to, room; };

static struct run *runs;
static int run_count, run_room;
static struct buffer requests, replies;
static struct { char *path; int batch; } *seen;        // the files of /mnt that commands named, and the first batch
static int seen_count, batch;                           // of each; a batch ends when no program runs
static void (*old_pipe)(int);
static char *loader_words[32];          // qemu, its options and the loader of macOS programs; none: run.sh starts it
static char *loader_env[2];

static int64_t now(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static void die(const char *what) {
  fprintf(stderr, "wsl_agent: %s: %s\n", what, strerror(errno));
  exit(126);
}

// Room for n more bytes at the end of b.
static char *room(struct buffer *b, size_t n) {
  if (b->from == b->to) b->from = b->to = 0;
  if (b->to + n > b->room && b->from) {
    memmove(b->data, b->data + b->from, b->to - b->from);
    b->to -= b->from, b->from = 0;
  }
  if (b->to + n > b->room) {
    b->room = (b->to + n) * 2;
    if (!(b->data = realloc(b->data, b->room))) die("memory");
  }
  return b->data + b->to;
}

static void reply(uint32_t id, uint32_t kind, const void *data, uint32_t n) {
  uint32_t head[4] = { REPLY, id, kind, n };
  char *p = room(&replies, sizeof head + n);
  memcpy(p, head, sizeof head);
  if (n) memcpy(p + sizeof head, data, n);
  replies.to += sizeof head + n;
}

static uint32_t number(char **p) {
  uint32_t n;
  memcpy(&n, *p, 4);
  *p += 4;
  return n;
}

static char *text(char **p, uint32_t *length) {
  uint32_t n = number(p);
  char *s = *p;
  *p += n + 1;
  if (length) *length = n;
  return s;
}

// Asks run.sh for the command that starts a macOS program, with the loader built, and copies the
// loader to memory: qemu reads it from there in a third of the time.
static void find_loader(const char *run_sh) {
  static char qemu[1024], path[4096], place[64];
  static int asked;
  if (asked++ || getenv("MACLOADER_GDB")) return;
  setenv("JOY_RUN_SH", run_sh, 1);
  FILE *f = popen("exec bash \"$JOY_RUN_SH\" --where </dev/null", "re");
  unsetenv("JOY_RUN_SH");
  if (!f) return;
  int fine = fgets(qemu, sizeof qemu, f) && fgets(path, sizeof path, f);
  if (pclose(f) || !fine) return;       // run.sh says what is wrong for each program
  qemu[strcspn(qemu, "\n")] = path[strcspn(path, "\n")] = 0;
  int from = open(path, O_RDONLY | O_CLOEXEC), to = memfd_create("loader", MFD_CLOEXEC);
  char part[PART];
  ssize_t n = -1;
  while (from >= 0 && to >= 0 && (n = read(from, part, sizeof part)) > 0)
    if (write(to, part, n) != n) return;
  if (n) return;
  close(from);
  snprintf(place, sizeof place, "/proc/%d/fd/%d", getpid(), to);
  if (asprintf(&loader_env[0], "MACLOADER_QEMU=%s", qemu) < 0 || asprintf(&loader_env[1], "MACLOADER_BIN=%s", place) < 0) return;
  int k = 0;
  for (char *w = strtok(qemu, " "); w && k < 30; w = strtok(0, " ")) loader_words[k++] = w;
  loader_words[k] = place;
}

static int is_run_sh(char **w) {
  static const char name[] = "/tests/macos/run.sh";
  if (!w[0] || strcmp(w[0], "bash") || !w[1] || !w[2]) return 0;
  size_t n = strlen(w[1]);
  return n >= sizeof name - 1 && !strcmp(w[1] + n - (sizeof name - 1), name);
}

// The words after "env A=B ...", when env has no options.
static char **after_env(char **w) {
  if (strcmp(w[0], "env")) return w;
  char **p = w + 1;
  while (*p && **p != '-' && strchr(*p, '=')) p++;
  return *p && **p != '-' ? p : w;
}

// Was this file named by a command of an earlier batch? Then the runner may have built it again.
static int named_before(const char *path) {
  if (strncmp(path, "/mnt/", 5)) return 0;
  for (int i = 0; i < seen_count; i++) if (!strcmp(seen[i].path, path)) return seen[i].batch < batch;
  if (seen_count % 256 == 0 && !(seen = realloc(seen, (seen_count + 256) * sizeof *seen))) die("memory");
  if (!(seen[seen_count].path = strdup(path))) die("memory");
  seen[seen_count++].batch = batch;
  return 0;
}

// Does a mapping of the file have other bytes than a read of it? When Windows puts a new file in the
// place of one that a process still has mapped, a mapping of the new one, and so the program that starts,
// has the bytes of the old one. That may last some ms after the old program has ended.
static int is_old(const char *path) {
  static char part[PART];
  struct stat s;
  int old = 0, f = open(path, O_RDONLY | O_CLOEXEC);
  if (f < 0) return 0;
  if (!fstat(f, &s) && S_ISREG(s.st_mode) && s.st_size) {
    char *m = mmap(0, s.st_size, PROT_READ, MAP_PRIVATE, f, 0);
    off_t at = 0;
    if (m == MAP_FAILED) at = s.st_size;
    for (ssize_t n; m != MAP_FAILED && !old && (n = pread(f, part, sizeof part, at)) > 0; at += n)
      old = at + n > s.st_size || memcmp(m + at, part, n);
    old = old || at != s.st_size;
    if (m != MAP_FAILED) munmap(m, s.st_size);
  }
  close(f);
  return old;
}

// Waits until a program sees the new bytes of the file.
static void wait_new(const char *path) {
  for (int i = 0; is_old(path); i++) {
    if (i == 1000) {
      dprintf(2, "wsl_agent: WSL still gives the old bytes of %s after 5 s\n", path);
      _exit(127);
    }
    usleep(5000);
  }
}

// In the new process: starts the program w. What "env A=B", "prlimit --core=1" and run.sh do is done
// here, with no process for each of them.
static void child(char **w, const char *again, char *directory, int in, int out, int err) {
  pid_t agent = getppid();
  setsid();
  prctl(PR_SET_PDEATHSIG, SIGKILL);
  if (getppid() != agent) _exit(127);
  signal(SIGPIPE, old_pipe);
  dup2(in, 0), dup2(out, 1), dup2(err, 2);
  if (chdir(directory)) {
    dprintf(2, "wsl_agent: cannot go to %s: %s\n", directory, strerror(errno));
    _exit(127);
  }
  for (int i = 0; w[i]; i++) if (again[i]) wait_new(w[i]);
  char **p = after_env(w);
  for (char **e = w + 1; e < p; e++) putenv(*e);
  if (p[1] && p[2] && !strcmp(p[0], "prlimit") && !strcmp(p[1], "--core=1")) {
    struct rlimit one = { 1, 1 };
    setrlimit(RLIMIT_CORE, &one);
    p += 2;
  }
  if (is_run_sh(p) && loader_words[0]) {
    int k = 0, n = 0;
    while (loader_words[k]) k++;
    while (p[n]) n++;
    char **all = calloc(k + n, sizeof *all);
    memcpy(all, loader_words, k * sizeof *all);
    memcpy(all + k, p + 2, (n - 2) * sizeof *all);
    putenv(loader_env[0]), putenv(loader_env[1]);
    struct rlimit none = { 0, 0 };
    setrlimit(RLIMIT_CORE, &none);
    p = all;
  }
  execvp(p[0], p);
  dprintf(2, "wsl_agent: cannot start %s: %s\n", p[0], strerror(errno));
  _exit(127);
}

static void start(char *body) {
  if (run_count == run_room) {
    run_room = run_room * 2 + 16;
    if (!(runs = realloc(runs, run_room * sizeof *runs))) die("memory");
  }
  struct run r = { .request = body, .pidfd = -1 };
  char *p = body;
  int64_t timeout;
  uint32_t n, length;
  r.id = number(&p);
  n = number(&p);
  memcpy(&timeout, p, 8);
  p += 8;
  char **w = calloc(n + 1, sizeof *w);
  if (!w) die("memory");
  char *again = calloc(n + 1, 1);       // which words name a file that may be a new one
  if (!again) die("memory");
  if (!run_count) batch++;
  for (uint32_t i = 0; i < n; i++) w[i] = text(&p, 0), again[i] = named_before(w[i]);
  char *directory = text(&p, 0);
  r.input = text(&p, &length);
  r.left = length;
  char **real = after_env(w);
  if (is_run_sh(real)) find_loader(real[1]);
  int in[2], out[2], err[2];
  if (pipe2(in, O_CLOEXEC) || pipe2(out, O_CLOEXEC) || pipe2(err, O_CLOEXEC)) die("pipe");
  r.start = now();
  if (timeout > 0) r.deadline = r.start + timeout * 1000000;
  r.pid = fork();
  if (!r.pid) child(w, again, directory, in[0], out[1], err[1]);
  if (r.pid < 0) die("fork");
  if ((r.pidfd = syscall(SYS_pidfd_open, r.pid, 0)) < 0) die("pidfd_open");
  free(w), free(again);
  close(in[0]), close(out[1]), close(err[1]);
  r.in = in[1], r.fd[0] = out[0], r.fd[1] = err[0];
  for (int i = 0; i < 3; i++) fcntl(i ? r.fd[i - 1] : r.in, F_SETFL, O_NONBLOCK);
  if (!r.left) close(r.in), r.in = -1;
  runs[run_count++] = r;
}

static void feed(struct run *r) {
  ssize_t n = write(r->in, r->input, r->left);
  if (n < 0 && errno == EAGAIN) return;
  if (n > 0) r->input += n, r->left -= n;
  if (n < 0 || !r->left) close(r->in), r->in = -1;
}

// Sends what stream k of r has now, at most one part. Gives whether there was any.
static int pass_on(struct run *r, int k) {
  static char part[PART];
  if (r->fd[k] < 0) return 0;
  ssize_t n = read(r->fd[k], part, sizeof part);
  if (n < 0 && (errno == EAGAIN || errno == EINTR)) return 0;
  if (n <= 0) {
    close(r->fd[k]);
    r->fd[k] = -1;
    return 0;
  }
  reply(r->id, OUT + k, part, n);
  *(k ? &r->end.err_bytes : &r->end.out_bytes) += n;
  return 1;
}

// The program of run i has ended: sends the rest of its output and the result. Like wsl.exe it does not
// wait for processes that the program left; they end now. And like wsl.exe it gives a signal n as the exit code
// n, or 128 + n when the system may write a core file.
static void finish(int i) {
  struct run *r = &runs[i];
  int status;
  struct rusage u;
  r->end.wall_ns = now() - r->start;
  kill(-r->pid, SIGKILL);       // before wait4: until then no other process has the number
  while (wait4(r->pid, &status, 0, &u) < 0 && errno == EINTR) { }
  for (int k = 0; k < 2; k++)
    for (int parts = 0; parts < 32 && pass_on(r, k); parts++) { }       // a pipe has 1 MB at most
  r->end.code = r->end.timed_out ? 1 : WIFSIGNALED(status) ? status & 0xFF : WEXITSTATUS(status);
  r->end.cpu_ns = (u.ru_utime.tv_sec + u.ru_stime.tv_sec) * 1000000000LL + (u.ru_utime.tv_usec + u.ru_stime.tv_usec) * 1000LL;
  r->end.peak = u.ru_maxrss * 1024LL;
  reply(r->id, END, &r->end, sizeof r->end);
  close(r->pidfd);
  if (r->in >= 0) close(r->in);
  for (int k = 0; k < 2; k++) if (r->fd[k] >= 0) close(r->fd[k]);
  free(r->request);
  runs[i] = runs[--run_count];
}

static void stop(void) {
  for (int i = 0; i < run_count; i++) kill(-runs[i].pid, SIGKILL);
  exit(0);
}

// Reads requests and starts the programs of those that are complete.
static void take_requests(void) {
  char *p = room(&requests, PART);
  ssize_t n = read(0, p, PART);
  if (n < 0 && errno == EINTR) return;
  if (n <= 0) stop();
  requests.to += n;
  while (requests.to - requests.from >= 8) {
    uint32_t head[2];
    memcpy(head, requests.data + requests.from, 8);
    if (head[0] != REQUEST) errno = EPROTO, die("a wrong request");
    if (requests.to - requests.from - 8 < head[1]) break;
    char *body = malloc(head[1]);
    if (!body) die("memory");
    memcpy(body, requests.data + requests.from + 8, head[1]);
    requests.from += 8 + head[1];
    start(body);
  }
}

static void send_replies(void) {
  ssize_t n = write(1, replies.data + replies.from, replies.to - replies.from);
  if (n > 0) replies.from += n;
  else if (n < 0 && errno != EAGAIN && errno != EINTR) stop();
}

// Waits until something can be done, or a program has run too long.
static struct pollfd *wait_all(void) {
  static struct pollfd *list;
  static int have;
  if (have < 2 + run_count * 4) {
    have = 2 + run_count * 8;
    if (!(list = realloc(list, have * sizeof *list))) die("memory");
  }
  int full = replies.to - replies.from > FULL, ms = -1;
  int64_t t = now();
  list[0] = (struct pollfd){ 0, POLLIN, 0 };
  list[1] = (struct pollfd){ replies.from < replies.to ? 1 : -1, POLLOUT, 0 };
  for (int i = 0; i < run_count; i++) {
    struct run *r = &runs[i];
    struct pollfd *p = &list[2 + i * 4];
    p[0] = (struct pollfd){ r->pidfd, POLLIN, 0 };
    p[1] = (struct pollfd){ r->in, POLLOUT, 0 };
    for (int k = 0; k < 2; k++) p[2 + k] = (struct pollfd){ full ? -1 : r->fd[k], POLLIN, 0 };
    if (!r->deadline || r->end.timed_out) continue;
    int64_t left = r->deadline > t ? (r->deadline - t) / 1000000 + 1 : 0;
    if (left > 1000000000) left = 1000000000;
    if (ms < 0 || left < ms) ms = left;
  }
  if (poll(list, 2 + run_count * 4, ms) < 0 && errno != EINTR) die("poll");
  return list;
}

int main(void) {
  // What bash added to the environment that wsl.exe gives a program.
  unsetenv("SHLVL"), unsetenv("PWD"), unsetenv("OLDPWD"), unsetenv("_");
  old_pipe = signal(SIGPIPE, SIG_IGN);
  fcntl(1, F_SETFL, fcntl(1, F_GETFL) | O_NONBLOCK);
  reply(0, HELLO, 0, 0);
  for (;;) {
    struct pollfd *list = wait_all();
    int64_t t = now();
    for (int i = run_count - 1; i >= 0; i--) {  // down: finish puts the last one at i
      struct run *r = &runs[i];
      struct pollfd *p = &list[2 + i * 4];
      if (p[1].revents) feed(r);
      for (int k = 0; k < 2; k++) if (p[2 + k].revents) pass_on(r, k);
      if (r->deadline && !r->end.timed_out && t >= r->deadline) {
        r->end.timed_out = 1;
        kill(-r->pid, SIGKILL), kill(r->pid, SIGKILL);
      }
      if (p[0].revents) finish(i);
    }
    if (replies.from < replies.to) send_replies();
    if (list[0].revents) take_requests();
  }
}
