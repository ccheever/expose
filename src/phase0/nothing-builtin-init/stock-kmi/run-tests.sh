#!/bin/sh
set -eu

script_directory=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
test_binary=$(mktemp "${TMPDIR:-/tmp}/stock-kmi-tests.XXXXXX")
linux_helper_test_binary=$(
    mktemp "${TMPDIR:-/tmp}/stock-kmi-linux-helper-tests.XXXXXX"
)
trap 'rm -f "$test_binary" "$linux_helper_test_binary"' EXIT HUP INT TERM

"${CC:-cc}" \
    -std=c99 \
    -Wall \
    -Wextra \
    -Werror \
    -pedantic \
    -I"$script_directory" \
    "$script_directory/stock_kmi.c" \
    "$script_directory/stock_kmi_sha256.c" \
    "$script_directory/test_stock_kmi.c" \
    -o "$test_binary"

"$test_binary"

"${CC:-cc}" \
    -std=c11 \
    -Wall \
    -Wextra \
    -Werror \
    -pedantic \
    -I"$script_directory" \
    "$script_directory/stock_kmi.c" \
    "$script_directory/stock_kmi_sha256.c" \
    "$script_directory/stock_kmi_linux.c" \
    "$script_directory/test_stock_kmi_linux_helpers.c" \
    -o "$linux_helper_test_binary"

"$linux_helper_test_binary"
