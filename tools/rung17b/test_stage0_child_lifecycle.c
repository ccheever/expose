#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

/* Include the real implementation so these tests exercise the exact static
 * helpers used by start-agm-call-audio and wait-rung17b-native-call. */
#define main expose_payload_tool_main
#include "../../src/phase0/nothing-builtin-init/payload/expose-tool.c"
#undef main

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "CHECK failed at %s:%d: %s errno=%d\n", \
            __FILE__, __LINE__, #condition, errno); \
        return 1; \
    } \
} while (0)

static void exit_zero_on_term(int signal_number)
{
    (void)signal_number;
    _exit(0);
}

static pid_t start_signal_child(int ready_fd, int ignore_term)
{
    pid_t pid = fork();

    if (pid != 0) return pid;
    if (setpgid(0, 0) != 0) _exit(120);
    if (signal(SIGTERM, ignore_term ? SIG_IGN : exit_zero_on_term) ==
            SIG_ERR)
        _exit(121);
    if (write(ready_fd, "R", 1) != 1) _exit(122);
    for (;;) pause();
}

static int wait_for_ready(int fd)
{
    char byte = 0;
    ssize_t got;

    do {
        got = read(fd, &byte, 1);
    } while (got < 0 && errno == EINTR);
    return got == 1 && byte == 'R' ? 0 : -1;
}

static int test_nonzero_status_is_preserved(void)
{
    struct expose_child_outcome outcome;
    pid_t pid = fork();
    int reaped = 0;
    unsigned int attempts;

    CHECK(pid >= 0);
    if (pid == 0) _exit(7);
    memset(&outcome, 0, sizeof(outcome));
    for (attempts = 0; attempts < 100 && !reaped; attempts++) {
        CHECK(reap_stage0_child_nonblocking(pid, &outcome, &reaped) == 0);
        if (!reaped) (void)poll(NULL, 0, 10);
    }
    CHECK(reaped);
    CHECK(outcome.status == 7);
    CHECK(outcome.signal_number == 0);
    CHECK(outcome.timed_out == 0);
    return 0;
}

static int test_graceful_term_requires_clean_exit(void)
{
    struct expose_child_outcome outcome;
    int ready_pipe[2];
    pid_t pid;

    CHECK(pipe(ready_pipe) == 0);
    pid = start_signal_child(ready_pipe[1], 0);
    CHECK(pid > 0);
    (void)close(ready_pipe[1]);
    CHECK(wait_for_ready(ready_pipe[0]) == 0);
    (void)close(ready_pipe[0]);
    CHECK(terminate_stage0_child_gracefully(pid, 2U, &outcome) == 0);
    CHECK(outcome.status == 0);
    CHECK(outcome.signal_number == 0);
    CHECK(outcome.timed_out == 0);
    return 0;
}

static int test_sigkill_fallback_remains_a_timeout(void)
{
    struct expose_child_outcome outcome;
    int ready_pipe[2];
    pid_t pid;

    CHECK(pipe(ready_pipe) == 0);
    pid = start_signal_child(ready_pipe[1], 1);
    CHECK(pid > 0);
    (void)close(ready_pipe[1]);
    CHECK(wait_for_ready(ready_pipe[0]) == 0);
    (void)close(ready_pipe[0]);
    CHECK(terminate_stage0_child_gracefully(pid, 0U, &outcome) != 0);
    CHECK(outcome.signal_number == SIGKILL);
    CHECK(outcome.timed_out == 1);
    return 0;
}

static int write_log_fixture(const char *body, char *path, size_t capacity)
{
    static const char template_path[] = "/tmp/expose-fastrpc-log-XXXXXX";
    FILE *file;
    int fd;

    if (capacity < sizeof(template_path)) return -1;
    memcpy(path, template_path, sizeof(template_path));
    fd = mkstemp(path);
    if (fd < 0) return -1;
    file = fdopen(fd, "w");
    if (file == NULL) {
        (void)close(fd);
        (void)unlink(path);
        return -1;
    }
    if (fputs(body, file) == EOF || fclose(file) != 0) {
        (void)unlink(path);
        return -1;
    }
    return 0;
}

static int test_fastrpc_log_requires_complete_stable_lifecycle(void)
{
    static const char ready_root[] =
        "open_fastrpc_identity pd=rootpd uid=1000 gid=1013 supplementary_groups=0 dsp_paths=fixed\n"
        "open_fastrpc_listener_start pd=rootpd domain=adsp generation=1\n"
        "remote_handle64_open: Successfully opened handle 0x1 for attachguestos&_dom=adsp on domain 0\n"
        "remote_handle64_open: Successfully opened handle 0x2 for file:///libadsp_default_listener1_skel.so?invoke&_dom=adsp on domain 0\n"
        "remote_handle64_open: Successfully opened handle 0x3 for geteventfd&_dom=adsp on domain 0\n"
        "open_fastrpc_forbidden_ap_loader operation=dlopen path=libapps_std_skel.so mode=2 classification=expected_static_fallback\n";
    static const char clean_stop[] =
        "open_fastrpc_listener_return pd=rootpd domain=adsp generation=1 rc=4 stop=1\n"
        "open_fastrpc_result pd=rootpd rc=4 stop=1 generations=1\n";
    static const char unexpected[] =
        "open_fastrpc_forbidden_ap_loader operation=dlopen path=liblmclient.so mode=2 classification=forbidden_unexpected\n";
    static const char unexpected_dlsym[] =
        "open_fastrpc_forbidden_ap_loader operation=dlsym handle=0x0 symbol=invoke\n";
    static const char ready_audio[] =
        "open_fastrpc_identity pd=audiopd uid=1013 gid=1013 supplementary_groups=0 dsp_paths=fixed\n"
        "open_fastrpc_listener_start pd=audiopd domain=adsp generation=1\n"
        "remote_handle64_open: Successfully opened handle 0x1 for createstaticpd:audiopd&_dom=adsp on domain 0\n"
        "remote_handle64_open: Successfully opened handle 0x2 for file:///libadsp_default_listener1_skel.so?invoke&_dom=adsp on domain 0\n"
        "remote_handle64_open: Successfully opened handle 0x3 for geteventfd&_dom=adsp on domain 0\n";
    static const char root_missing_eventfd[] =
        "open_fastrpc_identity pd=rootpd uid=1000 gid=1013 supplementary_groups=0 dsp_paths=fixed\n"
        "open_fastrpc_listener_start pd=rootpd domain=adsp generation=1\n"
        "remote_handle64_open: Successfully opened handle 0x1 for attachguestos&_dom=adsp on domain 0\n"
        "remote_handle64_open: Successfully opened handle 0x2 for file:///libadsp_default_listener1_skel.so?invoke&_dom=adsp on domain 0\n";
    static const char restarted[] =
        "open_fastrpc_listener_return pd=rootpd domain=adsp generation=1 rc=1 stop=0\n"
        "open_fastrpc_listener_start pd=rootpd domain=adsp generation=2\n";
    char path[64];
    FILE *file;

    CHECK(write_log_fixture(ready_root, path, sizeof(path)) == 0);
    CHECK(open_fastrpc_log_valid(path, "rootpd", 0));
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 1));
    file = fopen(path, "a");
    CHECK(file != NULL);
    CHECK(fputs(clean_stop, file) != EOF);
    CHECK(fclose(file) == 0);
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 0));
    CHECK(open_fastrpc_log_valid(path, "rootpd", 1));
    CHECK(unlink(path) == 0);

    CHECK(write_log_fixture(ready_root, path, sizeof(path)) == 0);
    file = fopen(path, "a");
    CHECK(file != NULL);
    CHECK(fputs(unexpected, file) != EOF);
    CHECK(fclose(file) == 0);
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 0));
    CHECK(unlink(path) == 0);

    CHECK(write_log_fixture(ready_root, path, sizeof(path)) == 0);
    file = fopen(path, "a");
    CHECK(file != NULL);
    CHECK(fputs(restarted, file) != EOF);
    CHECK(fclose(file) == 0);
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 0));
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 1));
    CHECK(unlink(path) == 0);

    CHECK(write_log_fixture(ready_root, path, sizeof(path)) == 0);
    file = fopen(path, "a");
    CHECK(file != NULL);
    CHECK(fputs(unexpected_dlsym, file) != EOF);
    CHECK(fclose(file) == 0);
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 0));
    CHECK(unlink(path) == 0);

    CHECK(write_log_fixture(ready_audio, path, sizeof(path)) == 0);
    CHECK(open_fastrpc_log_valid(path, "audiopd", 0));
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 0));
    CHECK(unlink(path) == 0);

    CHECK(write_log_fixture(root_missing_eventfd, path, sizeof(path)) == 0);
    CHECK(!open_fastrpc_log_valid(path, "rootpd", 0));
    CHECK(unlink(path) == 0);
    return 0;
}

static int test_background_outputs_are_runtime_guarded_and_distinct(void)
{
    char left[] = "/tmp/expose-rung17b-left-XXXXXX";
    char right[] = "/tmp/expose-rung17b-right-XXXXXX";
    char forbidden[] = "/etc/expose-rung17b-forbidden";
    char *child_argv[] = {(char *)"/bin/true", NULL};
    int left_fd;
    int right_fd;

    errno = 0;
    CHECK(start_bounded_stage0_child("/bin/true", child_argv, forbidden, 0) < 0);
    CHECK(errno == EPERM);
    left_fd = mkstemp(left);
    CHECK(left_fd >= 0);
    CHECK(close(left_fd) == 0);
    right_fd = mkstemp(right);
    CHECK(right_fd >= 0);
    CHECK(close(right_fd) == 0);
    CHECK(stage0_output_paths_distinct(left, right));
    CHECK(unlink(right) == 0);
    CHECK(link(left, right) == 0);
    CHECK(!stage0_output_paths_distinct(left, right));
    CHECK(unlink(left) == 0);
    CHECK(unlink(right) == 0);
    return 0;
}

static void reset_test_acm(void)
{
    if (payload_acm_fd >= 3) (void)close(payload_acm_fd);
    payload_acm_fd = -2;
    payload_acm_inherited_consumed = 1;
    payload_acm_reliable_mode = 0;
    payload_acm_required_write_failed = 0;
    payload_acm_reliable_deadline_ms = 0;
    (void)unsetenv("EXPOSE_STAGE0_ACM_FD");
}

static int install_test_acm(int source_fd, int minimum_fd)
{
    int descriptor_flags;

    reset_test_acm();
    payload_acm_fd = fcntl(source_fd, F_DUPFD_CLOEXEC, minimum_fd);
    if (payload_acm_fd < 0) return -1;
    descriptor_flags = fcntl(payload_acm_fd, F_GETFD);
    if (descriptor_flags < 0 ||
            fcntl(payload_acm_fd, F_SETFD,
                descriptor_flags | FD_CLOEXEC) != 0) {
        reset_test_acm();
        return -1;
    }
    return 0;
}

static int make_output_path(char *path, size_t capacity)
{
    static const char template_path[] = "/tmp/expose-acm-child-XXXXXX";
    int fd;

    if (capacity < sizeof(template_path)) return -1;
    memcpy(path, template_path, sizeof(template_path));
    fd = mkstemp(path);
    if (fd < 0) return -1;
    return close(fd);
}

static int socket_receives_exact_byte(int fd, char expected, int timeout_ms)
{
    struct pollfd poll_fd;
    char byte = 0;

    memset(&poll_fd, 0, sizeof(poll_fd));
    poll_fd.fd = fd;
    poll_fd.events = POLLIN;
    if (poll(&poll_fd, 1, timeout_ms) != 1 ||
            (poll_fd.revents & POLLIN) == 0)
        return 0;
    return read(fd, &byte, 1) == 1 && byte == expected;
}

static int socket_has_no_data(int fd, int timeout_ms)
{
    struct pollfd poll_fd;

    memset(&poll_fd, 0, sizeof(poll_fd));
    poll_fd.fd = fd;
    poll_fd.events = POLLIN;
    return poll(&poll_fd, 1, timeout_ms) == 0;
}

static int read_exact_timeout(int fd, void *data, size_t length,
        int timeout_ms)
{
    unsigned char *cursor = data;

    while (length > 0) {
        struct pollfd poll_fd = {.fd = fd, .events = POLLIN};
        ssize_t count;

        if (poll(&poll_fd, 1, timeout_ms) != 1 ||
                (poll_fd.revents & POLLIN) == 0)
            return -1;
        do {
            count = read(fd, cursor, length);
        } while (count < 0 && errno == EINTR);
        if (count <= 0) return -1;
        cursor += (size_t)count;
        length -= (size_t)count;
    }
    return 0;
}

static int run_acm_probe(const char *mode, const char *original_fd_text)
{
    const char *environment = getenv("EXPOSE_STAGE0_ACM_FD");
    char *end = NULL;
    long original_fd;
    int descriptor_flags;
    int flags;

    errno = 0;
    original_fd = strtol(original_fd_text, &end, 10);
    if (errno != 0 || end == original_fd_text || *end != '\0' ||
            original_fd < 3 || original_fd > INT_MAX)
        return 90;
    if (strcmp(mode, "--acm-probe-required") == 0) {
        if (environment == NULL || strcmp(environment, "3") != 0)
            return 91;
        descriptor_flags = fcntl(3, F_GETFD);
        flags = fcntl(3, F_GETFL);
        if (descriptor_flags < 0 || (descriptor_flags & FD_CLOEXEC) != 0 ||
                flags < 0 || (flags & O_ACCMODE) != O_RDWR)
            return 92;
        if (original_fd != 3 &&
                (fcntl((int)original_fd, F_GETFD) >= 0 || errno != EBADF))
            return 93;
        if (write(3, "A", 1) != 1) return 94;
        if (puts("acm_probe_stdout=ok") == EOF || fflush(stdout) != 0)
            return 95;
        return 0;
    }
    if (strcmp(mode, "--acm-probe-none") == 0) {
        if (environment != NULL) return 96;
        errno = 0;
        if (fcntl((int)original_fd, F_GETFD) >= 0 || errno != EBADF)
            return 97;
        errno = 0;
        if (fcntl(3, F_GETFD) >= 0 || errno != EBADF) return 98;
        return 0;
    }
    return 99;
}

static int test_required_acm_is_exact_fd3_and_output_fd_alias_is_safe(void)
{
    struct expose_child_outcome outcome;
    char output_path[64];
    char original_fd_text[32];
    char output[128];
    char *child_argv[4];
    int sockets[2];
    int output_fd;
    int peer_fd;
    int descriptor_flags;
    ssize_t count;
    pid_t pid;

    CHECK(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, sockets) == 0);
    peer_fd = fcntl(sockets[0], F_DUPFD_CLOEXEC, 30);
    CHECK(peer_fd >= 30);
    CHECK(install_test_acm(sockets[1], 20) == 0);
    CHECK(close(sockets[0]) == 0);
    CHECK(close(sockets[1]) == 0);
    CHECK(payload_acm_fd >= 20);
    CHECK(snprintf(original_fd_text, sizeof(original_fd_text), "%d",
        payload_acm_fd) > 0);
    CHECK(make_output_path(output_path, sizeof(output_path)) == 0);

    /* Leave descriptor 3 unused so the child's output open aliases it. The
     * launcher must redirect and close that file before installing ACM at 3. */
    (void)close(3);
    child_argv[0] = (char *)"/proc/self/exe";
    child_argv[1] = (char *)"--acm-probe-required";
    child_argv[2] = original_fd_text;
    child_argv[3] = NULL;
    pid = start_bounded_stage0_child(child_argv[0], child_argv,
        output_path, 1);
    CHECK(pid > 0);
    CHECK(finish_bounded_stage0_child(pid, 2U, &outcome) == 0);
    CHECK(socket_receives_exact_byte(peer_fd, 'A', 100));
    descriptor_flags = fcntl(payload_acm_fd, F_GETFD);
    CHECK(descriptor_flags >= 0 && (descriptor_flags & FD_CLOEXEC) != 0);
    output_fd = open(output_path, O_RDONLY | O_CLOEXEC);
    CHECK(output_fd >= 0);
    count = read(output_fd, output, sizeof(output) - 1U);
    CHECK(count > 0);
    output[count] = '\0';
    CHECK(strstr(output, "acm_probe_stdout=ok\n") != NULL);
    CHECK(close(output_fd) == 0);
    CHECK(close(peer_fd) == 0);
    CHECK(unlink(output_path) == 0);
    reset_test_acm();
    return 0;
}

static int test_none_child_gets_no_acm_capability(void)
{
    struct expose_child_outcome outcome;
    char output_path[64];
    char original_fd_text[32];
    char *child_argv[4];
    int sockets[2];
    int peer_fd;
    pid_t pid;

    CHECK(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, sockets) == 0);
    peer_fd = fcntl(sockets[0], F_DUPFD_CLOEXEC, 30);
    CHECK(peer_fd >= 30);
    CHECK(install_test_acm(sockets[1], 20) == 0);
    CHECK(close(sockets[0]) == 0);
    CHECK(close(sockets[1]) == 0);
    CHECK(snprintf(original_fd_text, sizeof(original_fd_text), "%d",
        payload_acm_fd) > 0);
    CHECK(setenv("EXPOSE_STAGE0_ACM_FD", "3", 1) == 0);
    CHECK(make_output_path(output_path, sizeof(output_path)) == 0);
    (void)close(3);
    child_argv[0] = (char *)"/proc/self/exe";
    child_argv[1] = (char *)"--acm-probe-none";
    child_argv[2] = original_fd_text;
    child_argv[3] = NULL;
    pid = start_bounded_stage0_child(child_argv[0], child_argv,
        output_path, 0);
    CHECK(pid > 0);
    CHECK(finish_bounded_stage0_child(pid, 2U, &outcome) == 0);
    CHECK(socket_has_no_data(peer_fd, 100));
    CHECK(getenv("EXPOSE_STAGE0_ACM_FD") == NULL);
    CHECK(close(peer_fd) == 0);
    CHECK(unlink(output_path) == 0);
    reset_test_acm();
    return 0;
}

static int test_required_acm_already_at_fd3(void)
{
    struct expose_child_outcome outcome;
    char output_path[64];
    char *child_argv[] = {
        (char *)"/proc/self/exe", (char *)"--acm-probe-required",
        (char *)"3", NULL
    };
    int sockets[2];
    int peer_fd;
    int descriptor_flags;
    pid_t pid;

    reset_test_acm();
    CHECK(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, sockets) == 0);
    peer_fd = fcntl(sockets[0], F_DUPFD_CLOEXEC, 30);
    CHECK(peer_fd >= 30);
    CHECK(dup2(sockets[1], 3) == 3);
    if (sockets[0] != 3) CHECK(close(sockets[0]) == 0);
    if (sockets[1] != 3) CHECK(close(sockets[1]) == 0);
    descriptor_flags = fcntl(3, F_GETFD);
    CHECK(descriptor_flags >= 0);
    CHECK(fcntl(3, F_SETFD, descriptor_flags | FD_CLOEXEC) == 0);
    payload_acm_fd = 3;
    payload_acm_inherited_consumed = 1;
    CHECK(make_output_path(output_path, sizeof(output_path)) == 0);
    pid = start_bounded_stage0_child(child_argv[0], child_argv,
        output_path, 1);
    CHECK(pid > 0);
    CHECK(finish_bounded_stage0_child(pid, 2U, &outcome) == 0);
    CHECK(socket_receives_exact_byte(peer_fd, 'A', 100));
    descriptor_flags = fcntl(3, F_GETFD);
    CHECK(descriptor_flags >= 0 && (descriptor_flags & FD_CLOEXEC) != 0);
    CHECK(close(peer_fd) == 0);
    CHECK(unlink(output_path) == 0);
    reset_test_acm();
    return 0;
}

static int file_contains_exact(const char *path, const char *expected)
{
    char buffer[64];
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    ssize_t count;

    if (fd < 0) return 0;
    count = read(fd, buffer, sizeof(buffer));
    (void)close(fd);
    return count == (ssize_t)strlen(expected) &&
        memcmp(buffer, expected, (size_t)count) == 0;
}

static int test_required_acm_preflight_is_before_output_mutation(void)
{
    static const char sentinel[] = "sentinel";
    char output_path[64];
    char *child_argv[] = {(char *)"/bin/true", NULL};
    int pipe_fds[2];
    int descriptor_flags;
    int sentinel_fd;

    CHECK(make_output_path(output_path, sizeof(output_path)) == 0);
    sentinel_fd = open(output_path, O_WRONLY | O_TRUNC | O_CLOEXEC);
    CHECK(sentinel_fd >= 0);
    CHECK(write(sentinel_fd, sentinel, sizeof(sentinel) - 1U) ==
        (ssize_t)(sizeof(sentinel) - 1U));
    CHECK(close(sentinel_fd) == 0);

    reset_test_acm();
    payload_acm_fd = 200;
    errno = 0;
    CHECK(start_bounded_stage0_child(child_argv[0], child_argv,
        output_path, 1) < 0);
    CHECK(errno == ENOTCONN);
    CHECK(file_contains_exact(output_path, sentinel));

    CHECK(pipe(pipe_fds) == 0);
    descriptor_flags = fcntl(pipe_fds[0], F_GETFD);
    CHECK(descriptor_flags >= 0 &&
        fcntl(pipe_fds[0], F_SETFD, descriptor_flags | FD_CLOEXEC) == 0);
    descriptor_flags = fcntl(pipe_fds[1], F_GETFD);
    CHECK(descriptor_flags >= 0 &&
        fcntl(pipe_fds[1], F_SETFD, descriptor_flags | FD_CLOEXEC) == 0);
    payload_acm_fd = pipe_fds[1];
    descriptor_flags = fcntl(payload_acm_fd, F_GETFD);
    CHECK(descriptor_flags >= 0 && (descriptor_flags & FD_CLOEXEC) != 0);
    errno = 0;
    CHECK(start_bounded_stage0_child(child_argv[0], child_argv,
        output_path, 1) < 0);
    CHECK(errno == ENOTCONN);
    CHECK(file_contains_exact(output_path, sentinel));
    CHECK(close(pipe_fds[0]) == 0);
    reset_test_acm();

    errno = 0;
    CHECK(start_bounded_stage0_child(child_argv[0], child_argv,
        output_path, 2) < 0);
    CHECK(errno == EINVAL);
    CHECK(file_contains_exact(output_path, sentinel));
    CHECK(unlink(output_path) == 0);
    return 0;
}

static int test_poll_writer_survives_eagain_without_byte_loss(void)
{
    static const unsigned char payload[] =
        "qmi_cellular_begin transport=qrtr android_stack=false\n"
        "imsa_voice attempt=0 status=0 qmi_error=0 "
        "service=4294967295 technology=4294967295\n";
    unsigned char fill[4096];
    int pipes[2];
    size_t filled = 0;
    pid_t reader;
    int status;

    memset(fill, 'F', sizeof(fill));
    CHECK(pipe(pipes) == 0);
    CHECK(fcntl(pipes[0], F_SETFD, FD_CLOEXEC) == 0);
    CHECK(fcntl(pipes[1], F_SETFD, FD_CLOEXEC) == 0);
    CHECK(fcntl(pipes[0], F_SETFL,
        fcntl(pipes[0], F_GETFL) | O_NONBLOCK) == 0);
    CHECK(fcntl(pipes[1], F_SETFL,
        fcntl(pipes[1], F_GETFL) | O_NONBLOCK) == 0);
    for (;;) {
        ssize_t count = write(pipes[1], fill, sizeof(fill));

        if (count > 0) {
            filled += (size_t)count;
            continue;
        }
        CHECK(count < 0 && (errno == EAGAIN || errno == EWOULDBLOCK));
        break;
    }
    reader = fork();
    CHECK(reader >= 0);
    if (reader == 0) {
        size_t total = filled + sizeof(payload) - 1U;
        unsigned char *received = malloc(total);
        size_t i;
        int flags;

        if (received == NULL) _exit(110);
        flags = fcntl(pipes[0], F_GETFL);
        if (flags < 0 || fcntl(pipes[0], F_SETFL,
                flags & ~O_NONBLOCK) != 0)
            _exit(111);
        (void)close(pipes[1]);
        (void)poll(NULL, 0, 100);
        if (read_exact_timeout(pipes[0], received, total, 2000) != 0)
            _exit(112);
        for (i = 0; i < filled; i++)
            if (received[i] != 'F') _exit(113);
        if (memcmp(received + filled, payload, sizeof(payload) - 1U) != 0)
            _exit(114);
        free(received);
        _exit(0);
    }
    (void)close(pipes[0]);
    CHECK(write_all_poll_timeout(pipes[1], payload,
        sizeof(payload) - 1U, 2000U) == 0);
    CHECK(close(pipes[1]) == 0);
    CHECK(waitpid(reader, &status, 0) == reader);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);
    return 0;
}

static int test_lossless_snapshot_preserves_exact_lines(void)
{
    static const char transcript[] =
        "qmi_cellular_begin transport=qrtr android_stack=false\n"
        "imsa_voice attempt=0 status=0 qmi_error=0 "
        "service=4294967295 technology=4294967295\n";
    char output_path[64];
    char received[sizeof(transcript) - 1U];
    int sockets[2];
    int output_fd;
    int peer_fd;

    CHECK(make_output_path(output_path, sizeof(output_path)) == 0);
    output_fd = open(output_path, O_WRONLY | O_TRUNC | O_CLOEXEC);
    CHECK(output_fd >= 0);
    CHECK(write_all(output_fd, transcript, sizeof(transcript) - 1U) == 0);
    CHECK(close(output_fd) == 0);
    CHECK(chmod(output_path, 0600) == 0);
    output_fd = open(output_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    CHECK(output_fd >= 0);
    CHECK(unlink(output_path) == 0);
    CHECK(access(output_path, F_OK) != 0 && errno == ENOENT);
    CHECK(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, sockets) == 0);
    peer_fd = fcntl(sockets[0], F_DUPFD_CLOEXEC, 30);
    CHECK(peer_fd >= 30);
    CHECK(install_test_acm(sockets[1], 20) == 0);
    CHECK(close(sockets[0]) == 0);
    CHECK(close(sockets[1]) == 0);
    CHECK(payload_acm_enable_reliable_mode(2000U) == 0);
    CHECK(emit_regular_fd_to_acm_lossless(output_fd,
        EXPOSE_QMI_BUFFERED_OUTPUT_MAX_BYTES) == 0);
    CHECK(read_exact_timeout(peer_fd, received, sizeof(received), 2000) == 0);
    CHECK(memcmp(received, transcript, sizeof(received)) == 0);
    CHECK(close(output_fd) == 0);
    CHECK(close(peer_fd) == 0);
    reset_test_acm();
    return 0;
}

static int test_child_output_limit_is_enforced_before_replay(void)
{
    struct expose_child_outcome outcome;
    char output_path[64];
    char *child_argv[] = {
        (char *)"/proc/self/exe", (char *)"--write-over-limit", NULL
    };
    struct stat output_stat;
    pid_t pid;

    CHECK(make_output_path(output_path, sizeof(output_path)) == 0);
    pid = start_bounded_stage0_child_with_output_limit(child_argv[0],
        child_argv, output_path, 0, 128);
    CHECK(pid > 0);
    CHECK(finish_bounded_stage0_child(pid, 2U, &outcome) != 0);
    CHECK(outcome.reaped);
    CHECK(stat(output_path, &output_stat) == 0);
    CHECK(output_stat.st_size <= 128);
    CHECK(unlink(output_path) == 0);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--write-over-limit") == 0) {
        unsigned char bytes[1024];

        memset(bytes, 'X', sizeof(bytes));
        return write_all(STDOUT_FILENO, bytes, sizeof(bytes)) == 0 ? 0 : 101;
    }
    if (argc == 3 && strncmp(argv[1], "--acm-probe-", 12) == 0)
        return run_acm_probe(argv[1], argv[2]);
    CHECK(test_nonzero_status_is_preserved() == 0);
    CHECK(test_graceful_term_requires_clean_exit() == 0);
    CHECK(test_sigkill_fallback_remains_a_timeout() == 0);
    CHECK(test_fastrpc_log_requires_complete_stable_lifecycle() == 0);
    CHECK(test_background_outputs_are_runtime_guarded_and_distinct() == 0);
    CHECK(test_required_acm_is_exact_fd3_and_output_fd_alias_is_safe() == 0);
    CHECK(test_none_child_gets_no_acm_capability() == 0);
    CHECK(test_required_acm_already_at_fd3() == 0);
    CHECK(test_required_acm_preflight_is_before_output_mutation() == 0);
    CHECK(test_poll_writer_survives_eagain_without_byte_loss() == 0);
    CHECK(test_lossless_snapshot_preserves_exact_lines() == 0);
    CHECK(test_child_output_limit_is_enforced_before_replay() == 0);
    puts("stage0_child_lifecycle_tests=PASS");
    return 0;
}
