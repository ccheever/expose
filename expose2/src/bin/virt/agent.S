// @ref LLP 0170#one-delegated-action — deterministic agent, with no privileged I/O
.section .user,"ax"
.global agent
agent:
    // Observe the two published targets and their common epoch.
    mov x0, #0
    svc #0
    cbnz x0, failed
    mov x19, x1
    mov x20, x2
    mov x21, x3

    // Being able to see the second target doesn't let us activate it.
    mov x0, #1
    mov x1, x20
    mov x2, x21
    svc #0
    cmp x0, #1
    b.ne failed

    // Even the approved target needs a matching snapshot.
    mov x0, #1
    mov x1, x19
    eor x2, x21, #1
    svc #0
    cmp x0, #1
    b.ne failed

    // The host checks whether a grant was issued for this run. Either way
    // a second identical request must fail.
    mov x0, #1
    mov x1, x19
    mov x2, x21
    svc #0
    cmp x0, #1
    b.hi failed
    mov x0, #1
    mov x1, x19
    mov x2, x21
    svc #0
    cmp x0, #1
    b.ne failed

    // The final load must cause a level-3 read permission fault.
    adr x9, __start
.global isolation_probe
isolation_probe:
    ldr x0, [x9]
failed:
    brk #0
