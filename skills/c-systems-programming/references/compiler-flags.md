# C / C++ compiler and sanitizer flags

Use the project's existing build flags. These are common, safe defaults
for development and CI. GCC and Clang share most of them.

## Warnings (development + CI)

```
-Wall -Wextra -Wpedantic
-Wshadow -Wconversion -Wsign-conversion
-Wcast-qual -Wpointer-arith
-Werror            # in CI, once the codebase is clean
```

## Sanitizers (development + tests, not production)

```
# memory errors: use-after-free, buffer overflow, leaks
-fsanitize=address -fno-omit-frame-pointer -g

# undefined behaviour: overflow, bad shifts, misaligned access
-fsanitize=undefined -g

# data races (do not combine with ASan)
-fsanitize=thread -g
```

Helpful runtime options:

```
ASAN_OPTIONS=detect_leaks=1:abort_on_error=1
UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1
```

## Hardening (release builds)

```
-D_FORTIFY_SOURCE=2 -O2
-fstack-protector-strong
-fPIE -pie
-Wl,-z,relro,-z,now
```

## Static analysis

```
clang-tidy <file> --
cppcheck --enable=warning,portability <dir>
scan-build make        # Clang static analyzer
```

References:
- GCC options: https://gcc.gnu.org/onlinedocs/gcc/Option-Summary.html
- Clang sanitizers: https://clang.llvm.org/docs/index.html
