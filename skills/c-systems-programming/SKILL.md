---
name: c-systems-programming
description: Use when writing or reviewing C code, especially allocation ownership, buffer lengths, cleanup on partial failure, POSIX resource handling, or C compiler and portability constraints.
---

# C systems programming

Apply when working in C. First learn the project's C standard (for
example C11 or C17), compiler, and build system; match them.

## Memory and ownership

- Identify the owner of each allocation, file descriptor, lock, and
  mapping. Check partial initialization and unwind acquired resources
  in reverse order. On `realloc` failure the original allocation is
  still owned by the caller. Assign through a temporary pointer.
- Carry the readable length and writable capacity explicitly across API
  boundaries. Check multiplication and addition before allocating,
  indexing, or reserving space for a terminator.
- Track which existing aliases become invalid after a resize or free.
  Clearing the owner's pointer leaves other aliases unchanged.

## Undefined behaviour

- Check signed conversions, pointer arithmetic, alignment, and object
  lifetime at the boundary where data enters the module. Preserve the
  required C standard and use the target compiler's diagnostics.

## POSIX boundaries

- Confirm the exact syscall contract before retrying. A successful
  `read` or `write` can transfer fewer bytes than requested. Advance by the
  actual count and handle an interruption according to the operation.
- Read `errno` only after a return value reports failure. Save it before
  cleanup if that cleanup can change it.
- Check whether a descriptor can escape through `exec`. When the design
  requires close-on-exec and another thread can fork, prefer creating
  the descriptor with the close-on-exec flag.

## Build and check with real tools

- Use the project's build and test flags first. See
  [compiler checks](references/compiler-flags.md) for additional diagnostics.
- Use `sanitizers` or `valgrind` for memory diagnostics,
  `memory-model` for synchronization, and `strace-ltrace` when a
  syscall boundary needs runtime evidence.

## Guardrails

- Investigate existing code and headers before adding abstractions.
- Debug native faults with the `gdb-debugging` skill.
- Keep changes minimal and match the project's style.
